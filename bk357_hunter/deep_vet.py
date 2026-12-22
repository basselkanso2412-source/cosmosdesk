"""
BK-08 DEEP VETTING (hunter 1.2) — the tests a signal must pass before it may be called an
Independent Unverified Candidate, e-mailed, or offered as a Zenodo / CTOI draft.

Run on EVERY available 2-min SPOC sector of the star (not only the sectors that were searched):

  1. data hygiene      — every cadence with a non-zero TESS QUALITY flag is dropped, and every cadence
                         within ±3 h of a sector start/end or of a gap > 0.2 d (downlinks) is dropped
  2. SAP agreement     — the transit must also be in the raw SAP flux (own detrending):
                         reject if SAP SNR < 4 or SAP depth / PDCSAP depth < 0.5, the SAP depth first divided
                         by CROWDSAP (PDCSAP has neighbours' light removed, SAP does not)
  3. per-transit       — each transit is measured on its own (local linear baseline); reject if fewer than
                         3 transits are covered, or if dropping the 1 or 2 deepest leaves < 4σ combined
  4. physics / spots   — reject if duration / period > 0.12, if the out-of-transit light curve waves at
                         P or P/2 (starspots / ellipsoidal), if it brightens at phase 0.5, or if the dip is
                         shorter than 0.25 × the central-transit duration T14 this star allows (spikes)
  5. centroid / bkg    — reject if the flux-weighted centroid (MOM_CENTR1/2) moves by > 3σ in transit
                         and the implied dimming source (shift / depth) lies > 0.3 px (~6″) off the target, or
                         if SAP_BKG changes by > 20 % (and > 3σ) in transit
  6. ranking           — 0.25 ≤ S_eff ≤ 2.0 S⊕ and R_p ≤ 2.5 R⊕ → top priority (habitable zone, small)

Every σ used below is the larger of the white-noise error and the scatter of the same measurement made
at ≥ 6 "control" phases with no transit (red-noise floor), so correlated noise cannot fake significance.
"""

import math

import numpy as np

EDGE_PAD_D = 3 / 24
GAP_D = 0.2
CADENCE_D = 2 / 1440
LIMITS = {
    'combined_snr_min': 7.1, 'sap_snr_min': 4.0, 'sap_ratio_min': 0.5, 'leave_out_snr_min': 4.0, 'min_transits': 3,
    'dur_over_p_max': 0.12, 'short_frac_of_t14': 0.25, 'centroid_sigma_max': 3.0,
    'centroid_offset_px_max': 0.3,
    'bkg_jump_frac_max': 0.20, 'bkg_sigma': 3.0, 'wave_sigma': 3.0, 'wave_frac_of_depth': 0.3,
    'brighten_sigma': 3.0, 'brighten_frac_of_depth': 0.1,
    'hz_seff': [0.25, 2.0], 'hz_rp_max': 2.5,
}


# ── data ─────────────────────────────────────────────────────────────────────────

def _col(lc, name):
    try:
        v = lc[name]
    except Exception:
        return None
    v = getattr(v, 'value', v)
    if hasattr(v, 'filled'):
        v = v.filled(np.nan)
    return np.asarray(v, dtype=float)


def edge_keep(t, pad=EDGE_PAD_D, gap=GAP_D):
    """False for cadences within `pad` of the start/end of any continuous stretch (sector edges, downlinks)."""
    keep = np.ones(len(t), bool)
    if len(t) == 0:
        return keep
    o = np.argsort(t)
    ts = t[o]
    br = np.where(np.diff(ts) > gap)[0]
    starts, ends = np.r_[ts[0], ts[br + 1]], np.r_[ts[br], ts[-1]]
    k = np.ones(len(ts), bool)
    for a, b in zip(starts, ends):
        k &= ~((ts < a + pad) & (ts >= a)) & ~((ts > b - pad) & (ts <= b))
    keep[o] = k
    return keep


def clean_lc(lc):
    """Quality-flag + edge mask for one sector LightCurve (downloaded with quality_bitmask='none')."""
    t = lc.time.value
    q = _col(lc, 'quality')
    f = _col(lc, 'flux')
    ok = np.isfinite(t) & np.isfinite(f)
    if q is not None:
        ok &= (q == 0)
    idx = np.where(ok)[0]
    idx = idx[edge_keep(t[idx])]
    return lc[idx], {'n_raw': int(len(t)), 'n_kept': int(len(idx))}


def sector_arrays(lc):
    """Per-sector arrays after the hygiene mask; fluxes normalised by their median."""
    lc, n = clean_lc(lc)
    d = {'sector': int(lc.meta.get('SECTOR', -1)), 't': np.asarray(lc.time.value, float), **n,
         'crowdsap': float(lc.meta['CROWDSAP']) if lc.meta.get('CROWDSAP') not in (None, '') else None}
    pdc = _col(lc, 'pdcsap_flux')
    if pdc is None:
        pdc = _col(lc, 'flux')
    sap = _col(lc, 'sap_flux')
    d['pdc'] = pdc / np.nanmedian(pdc)
    d['sap'] = sap / np.nanmedian(sap) if sap is not None and np.isfinite(sap).sum() > 100 else None
    for k, c in (('bkg', 'sap_bkg'), ('cx', 'mom_centr1'), ('cy', 'mom_centr2')):
        d[k] = _col(lc, c)
    return d


def _flatten(t, y, in_mask):
    import lightkurve as lk
    ok = np.isfinite(y)
    out = np.full(len(y), np.nan)
    if ok.sum() < 200:
        return out
    wl = 721 if ok.sum() > 1500 else (ok.sum() // 4) * 2 + 1
    lc = lk.LightCurve(time=t[ok], flux=y[ok], flux_err=np.full(ok.sum(), 1e-3))
    out[ok] = lc.flatten(window_length=wl, polyorder=2, break_tolerance=10, mask=in_mask[ok]).flux.value
    # flares / cosmic rays: upward outliers only, never downward (transits live there)
    r = out - np.nanmedian(out)
    s = 1.4826 * np.nanmedian(np.abs(r))
    out[r > 4 * s] = np.nan
    return out


# ── measurements ─────────────────────────────────────────────────────────────────

def per_transit(t, y, P, t0, dur, min_cov=0.5):
    """Each transit measured alone: mean in-transit value vs a straight line fitted to the
    neighbouring out-of-transit data (dur < |dt| < 3 dur, both sides). d > 0 means y DROPS in transit."""
    ok = np.isfinite(y) & np.isfinite(t)
    t, y = t[ok], y[ok]
    n = np.round((t - t0) / P).astype(int)
    dt = t - (t0 + n * P)
    inn = np.abs(dt) < dur / 2
    oot = (np.abs(dt) > dur) & (np.abs(dt) < 3 * dur)
    need = max(3, min_cov * dur / CADENCE_D)
    out = []
    for k in np.unique(n[inn]):
        mi, mo = inn & (n == k), oot & (n == k)
        if mi.sum() < need or (mo & (dt < 0)).sum() < 5 or (mo & (dt > 0)).sum() < 5:
            continue
        A = np.vstack([np.ones(mo.sum()), dt[mo]]).T
        coef = np.linalg.lstsq(A, y[mo], rcond=None)[0]
        res = y[mo] - A @ coef
        s = 1.4826 * np.median(np.abs(res - np.median(res)))
        if not s > 0:
            continue
        out.append({'epoch': int(k), 'tmid_btjd': round(float(t0 + k * P), 5),
                    'd': float(np.mean(coef[0] + coef[1] * dt[mi] - y[mi])),
                    'e': float(s * math.sqrt(1 / mi.sum() + 1 / mo.sum())),
                    'n_in': int(mi.sum()), 'base': float(coef[0])})
    return out


def combine(tr):
    if not tr:
        return 0.0, float('inf')
    w = np.array([1 / x['e'] ** 2 for x in tr])
    d = np.array([x['d'] for x in tr])
    return float(np.sum(w * d) / np.sum(w)), float(1 / math.sqrt(np.sum(w)))


def control_phases(P, dur, n=12):
    """Phase offsets far from the transit and from phase 0.5, for red-noise estimates."""
    lim = 4 * dur / P
    ph = np.linspace(0.05, 0.95, 37)
    ph = ph[(np.minimum(ph, 1 - ph) > lim) & (np.abs(ph - 0.5) > lim)]
    if len(ph) > n:
        ph = ph[np.linspace(0, len(ph) - 1, n).astype(int)]
    return ph


def shift(t, y, P, t0, dur):
    """Combined in-transit change of y with a red-noise-aware σ. Returns (D, σ, per-transit, β)."""
    tr = per_transit(t, y, P, t0, dur)
    D, s = combine(tr)
    ctrl = [combine(per_transit(t, y, P, t0 + p * P, dur))[0] for p in control_phases(P, dur)]
    ctrl = [c for c in ctrl if np.isfinite(c)]
    beta = 1.0
    if len(ctrl) >= 6 and np.isfinite(s) and s > 0:
        s_emp = 1.4826 * np.median(np.abs(np.array(ctrl) - np.median(ctrl)))
        beta = max(1.0, s_emp / s)
    return D, s * beta, tr, beta


def sinusoid(t, y, P, t0, dur, nbins=50):
    """Semi-amplitudes (and σ) of harmonics at P and P/2 fitted to the phase-binned out-of-transit flux."""
    ok = np.isfinite(y)
    ph = ((t[ok] - t0) / P) % 1
    dist = np.minimum(ph, 1 - ph) * P
    m = dist > dur
    ph, yy = ph[m], y[ok][m]
    edges = np.linspace(0, 1, nbins + 1)
    idx = np.digitize(ph, edges) - 1
    xs, ys = [], []
    for i in range(nbins):
        s = idx == i
        if s.sum() >= 20:
            xs.append(ph[s].mean()); ys.append(np.median(yy[s]))
    if len(xs) < 15:
        return None
    x, yb = 2 * np.pi * np.array(xs), np.array(ys)
    A = np.vstack([np.ones_like(x), np.cos(x), np.sin(x), np.cos(2 * x), np.sin(2 * x)]).T
    coef, rss = np.linalg.lstsq(A, yb, rcond=None)[:2]
    resid = yb - A @ coef
    var = np.sum(resid ** 2) / (len(x) - 5)
    cov = var * np.linalg.inv(A.T @ A)
    a1, a2 = math.hypot(coef[1], coef[2]), math.hypot(coef[3], coef[4])
    e1 = math.sqrt((cov[1, 1] + cov[2, 2]) / 2)
    e2 = math.sqrt((cov[3, 3] + cov[4, 4]) / 2)
    return {'amp_P_ppm': round(a1 * 1e6, 1), 'amp_P_sigma': round(a1 / e1, 2) if e1 > 0 else None,
            'amp_P2_ppm': round(a2 * 1e6, 1), 'amp_P2_sigma': round(a2 / e2, 2) if e2 > 0 else None}


def t14_central(P, depth, star):
    """Longest transit duration this star allows (central transit, circular orbit)."""
    if not (star.get('mass_msun') and star.get('radius_rsun')):
        return None
    a_au = (star['mass_msun'] * (P / 365.25) ** 2) ** (1 / 3)
    x = star['radius_rsun'] * 0.00465047 * (1 + math.sqrt(max(depth, 0))) / a_au
    return P / math.pi * math.asin(min(1.0, x))


def refine(t, f, P, t0, dur, search_baseline):
    """Re-fit the ephemeris on all sectors: the searched sectors' period is extrapolated over years."""
    from astropy.timeseries import BoxLeastSquares
    ok = np.isfinite(f)
    t, f = t[ok], f[ok]
    B = t.max() - t.min()
    f_c = 1 / P
    rng = 3 * dur / (P * max(search_baseline, 1.0))
    step = dur / (4 * P * B)
    nstep = int(min(4000, max(50, 2 * rng / step)))
    freqs = np.linspace(f_c - rng, f_c + rng, nstep)
    durs = np.unique(np.clip(dur * np.array([0.6, 0.8, 1.0, 1.25, 1.6]), 0.01, 0.25 * P))
    bw = 4 / 1440
    ib = np.digitize(t, np.arange(t.min(), t.max() + bw, bw))
    cnt = np.bincount(ib); k = cnt > 0
    tb, fb = np.bincount(ib, weights=t)[k] / cnt[k], np.bincount(ib, weights=f)[k] / cnt[k]
    r = BoxLeastSquares(tb, fb).power(1 / freqs, durs, objective='snr')
    i = int(np.argmax(r.power))
    tc = float(r.transit_time[i])
    Pn = float(r.period[i])
    tmid = tc + Pn * np.round(((t.min() + t.max()) / 2 - tc) / Pn)   # epoch near the middle of the data
    return Pn, float(tmid), float(r.duration[i])


def fit_ephemeris(t, f, P, t0, dur, D, sD, tr, beta):
    """Linear ephemeris (P, T_ref) with 1σ errors from a profile-χ² grid of a trapezoid transit model on all
    sectors. Point errors = robust out-of-transit scatter × red-noise β. T_ref is placed at the weighted mean
    epoch so P and T_ref are nearly uncorrelated: T_n = T_ref + n P, σ_n² = σ_Tref² + n² σ_P²."""
    ok = np.isfinite(f)
    t, f = t[ok], f[ok]
    dt = t - t0 - np.round((t - t0) / P) * P
    sel = np.abs(dt) < 2.5 * dur
    s = 1.4826 * np.median(np.abs(f[sel & (np.abs(dt) > dur)] - np.median(f[sel & (np.abs(dt) > dur)]))) * beta
    t, y = t[sel], 1 - f[sel]
    E = np.array([x['epoch'] for x in tr], float)
    w = 1 / np.array([x['e'] for x in tr]) ** 2
    e_ref = float(np.round(np.sum(w * E) / np.sum(w)))
    t_ref = t0 + e_ref * P
    k = math.sqrt(max(D, 1e-6))
    tau = min(max(dur * k, 2 / 1440), dur / 2)
    q1 = max(D / sD / math.sqrt(len(tr)), 0.5)                 # per-transit SNR
    s1 = max(dur / q1 * math.sqrt(tau / (2 * dur)), 1 / 1440)   # Carter et al. 2008 timing error, one transit
    st = s1 / math.sqrt(len(tr))
    spread = float(np.sum((E - e_ref) ** 2))
    sp = s1 / math.sqrt(spread) if spread > 0 else P * 1e-3

    def chi2(Pg, Tg):
        out = np.empty((len(Pg), len(Tg)))
        for i, p in enumerate(Pg):
            for j, tc in enumerate(Tg):
                d = t - tc - np.round((t - tc) / p) * p
                m = np.clip((dur / 2 - np.abs(d)) / tau, 0, 1)
                mm = np.dot(m, m)
                a = np.dot(y, m) / mm if mm > 0 else 0
                out[i, j] = np.sum((y - a * m) ** 2) / s ** 2
        return out

    for _ in range(3):
        Pg = P + np.linspace(-6, 6, 31) * sp
        Tg = t_ref + np.linspace(-6, 6, 31) * st
        C = chi2(Pg, Tg)
        i, j = np.unravel_index(np.argmin(C), C.shape)
        P, t_ref = float(Pg[i]), float(Tg[j])
        if 3 <= i <= 27 and 3 <= j <= 27:
            break
        sp, st = sp * 2, st * 2                                  # minimum near the grid edge: widen, recentre
    prof_p, prof_t = C.min(axis=1) - C.min(), C.min(axis=0) - C.min()
    hw = lambda g, pr: max((g[pr <= 1].max() - g[pr <= 1].min()) / 2, (g[1] - g[0]) / 2)
    return {'period': round(P, 7), 'period_err': float(f'{hw(Pg, prof_p):.2g}'),
            't_ref_btjd': round(t_ref, 5), 't_ref_err_min': round(hw(Tg, prof_t) * 1440, 2), 'epoch_ref': int(e_ref),
            'method': 'profile chi² of a trapezoid on all sectors (errors include red-noise β)'}


# ── the gate ─────────────────────────────────────────────────────────────────────

def run(sectors, sig, star, search_baseline):
    """sectors: list of sector_arrays() dicts (all available sectors). Mutates nothing; returns a report.
    report['fail'] → reasons to reject; report['incomplete'] → tests that could not be done."""
    L = LIMITS
    rep = {'limits': L, 'fail': [], 'incomplete': [], 'sectors': sorted(s['sector'] for s in sectors)}
    rep['cadences_raw'] = int(sum(s['n_raw'] for s in sectors))
    rep['cadences_kept'] = int(sum(s['n_kept'] for s in sectors))
    cat = lambda k: np.concatenate([s[k] if s[k] is not None else np.full(len(s['t']), np.nan) for s in sectors])
    t = cat('t')
    P, t0, dur = sig['period'], sig['t0'], sig['duration']

    def in_mask(tt, P, t0, dur):
        return np.abs(((tt - t0) / P + 0.5) % 1 - 0.5) * P < dur

    # flatten PDCSAP per sector, refine the ephemeris on all of it, then flatten again with the transits masked
    pdc_raw = cat('pdc')
    pdc = np.concatenate([_flatten(s['t'], s['pdc'], in_mask(s['t'], P, t0, dur)) for s in sectors])
    try:
        P, t0, dur = refine(t, pdc, P, t0, dur, search_baseline)
    except Exception as ex:
        rep['incomplete'].append(f'ephemeris refinement failed ({type(ex).__name__})')
    rep['ephemeris'] = {'period': round(P, 6), 't0_btjd': round(t0, 5), 'duration_h': round(dur * 24, 3),
                        'period_searched': round(sig['period'], 6)}
    pdc = np.concatenate([_flatten(s['t'], s['pdc'], in_mask(s['t'], P, t0, dur)) for s in sectors])

    # 3. per-transit consistency on PDCSAP
    D, sD, tr, beta = shift(t, pdc, P, t0, dur)
    for x in tr:
        x['e'] *= beta
    rep['pdc_depth_ppm'] = round(D * 1e6, 1)
    rep['pdc_snr'] = round(D / sD, 2) if sD > 0 else None
    rep['red_noise_beta'] = round(beta, 2)
    rep['n_transits_measured'] = len(tr)
    rep['transits'] = [{'epoch': x['epoch'], 'tmid_btjd': x['tmid_btjd'], 'depth_ppm': round(x['d'] * 1e6, 1),
                        'err_ppm': round(x['e'] * 1e6, 1), 'n_in': x['n_in']} for x in tr]
    if rep['pdc_snr'] is None or rep['pdc_snr'] < L['combined_snr_min']:
        rep['fail'].append(f'all-sector PDCSAP significance {rep["pdc_snr"]}σ is below the {L["combined_snr_min"]}σ '
                           'TESS/Kepler pipeline threshold')
    if len(tr) < L['min_transits']:
        rep['fail'].append(f'only {len(tr)} transit(s) covered by clean data in {len(sectors)} sector(s): '
                           f'need ≥ {L["min_transits"]}')
    else:
        srt = sorted(tr, key=lambda x: x['d'], reverse=True)
        for k in (1, 2):
            d_k, s_k = combine(srt[k:])
            snr_k = d_k / s_k if s_k > 0 else 0
            rep[f'snr_without_{k}_deepest'] = round(snr_k, 2)
            if snr_k < L['leave_out_snr_min']:
                rep['fail'].append(f'dropping the {k} deepest transit(s) leaves {snr_k:.1f}σ combined '
                                   f'(< {L["leave_out_snr_min"]:g}σ): the signal rests on 1–2 events')
                break

    # ephemeris with honest errors, for planning ground-based follow-up
    if len(tr) >= 2 and D > 0:
        try:
            rep['ephemeris'].update(fit_ephemeris(t, pdc, P, t0, dur, D, sD, tr, beta))
        except Exception as ex:
            rep['incomplete'].append(f'ephemeris uncertainty fit failed ({type(ex).__name__})')
    else:
        rep['incomplete'].append('too few transits to fit the ephemeris uncertainty')

    # 2. raw SAP agreement
    sap = None
    if all(s['sap'] is not None for s in sectors):
        sap = np.concatenate([_flatten(s['t'], s['sap'], in_mask(s['t'], P, t0, dur)) for s in sectors])
        Ds, sDs, _, _ = shift(t, sap, P, t0, dur)
        snr_s = Ds / sDs if sDs > 0 else 0
        # SAP still contains the light of neighbours in the aperture; PDCSAP has it removed (CROWDSAP).
        # Compare like with like: undilute the SAP depth by CROWDSAP. (Validated: LTT 1445 A b, CROWDSAP
        # 0.42, has raw SAP/PDCSAP 0.41 and would otherwise be rejected.)
        crowd = [s['crowdsap'] for s in sectors if s['crowdsap']]
        c = float(np.median(crowd)) if crowd else 1.0
        ratio_raw = Ds / D if D > 0 else 0
        ratio = ratio_raw / c if c > 0 else ratio_raw
        rep.update({'sap_depth_ppm': round(Ds * 1e6, 1), 'sap_snr': round(snr_s, 2), 'sap_pdc_ratio': round(ratio, 3),
                    'sap_pdc_ratio_uncorrected': round(ratio_raw, 3), 'crowdsap_median': round(c, 4) if crowd else None})
        if snr_s < L['sap_snr_min']:
            rep['fail'].append(f'not seen in the raw SAP flux: SAP SNR {snr_s:.1f} (< {L["sap_snr_min"]:g})')
        if ratio < L['sap_ratio_min']:
            rep['fail'].append(f'SAP depth (corrected for crowding, CROWDSAP {c:.2f}) is {ratio:.2f} × the PDCSAP depth '
                               f'(< {L["sap_ratio_min"]:g}): '
                               'the dip may be made by the PDC systematics correction')
    else:
        rep['incomplete'].append('SAP_FLUX missing in at least one sector')

    # 4. physics and starspots
    rep['dur_over_period'] = round(dur / P, 4)
    if dur / P > L['dur_over_p_max']:
        rep['fail'].append(f'duration/period = {dur / P:.3f} (> {L["dur_over_p_max"]}): too long for a transit')
    t14 = t14_central(P, max(D, 0), star)
    if t14:
        rep['t14_central_h'] = round(t14 * 24, 2)
        if dur < L['short_frac_of_t14'] * t14:
            rep['fail'].append(f'dip lasts {dur * 24:.2f} h, under {L["short_frac_of_t14"]} × the {t14 * 24:.2f} h a '
                               'central transit of this star takes: a spike, not a transit')
    else:
        rep['incomplete'].append('no stellar mass/radius: cannot test the minimum transit duration')
    w = sinusoid(t, pdc_raw, P, t0, dur)
    if w:
        rep['out_of_transit_waves'] = w
        for lab, a, sg in (('P', w['amp_P_ppm'], w['amp_P_sigma']), ('P/2', w['amp_P2_ppm'], w['amp_P2_sigma'])):
            if sg and sg > L['wave_sigma'] and a * 1e-6 > L['wave_frac_of_depth'] * max(D, 0):
                rep['fail'].append(f'out-of-transit light varies sinusoidally at {lab}: ±{a:.0f} ppm ({sg:.1f}σ) '
                                   f'vs {D * 1e6:.0f} ppm depth (starspots / ellipsoidal variation)')
    else:
        rep['incomplete'].append('too little phase coverage for the out-of-transit sinusoid test')
    Db, sDb, trb, _ = shift(t, pdc, P, t0 + P / 2, dur)
    if trb:
        b = -Db
        rep['phase_half_brightening_ppm'] = round(b * 1e6, 1)
        rep['phase_half_sigma'] = round(b / sDb, 2) if sDb > 0 else None
        if sDb > 0 and b / sDb > L['brighten_sigma'] and b > L['brighten_frac_of_depth'] * max(D, 0):
            rep['fail'].append(f'brightens by {b * 1e6:.0f} ppm ({b / sDb:.1f}σ) at phase 0.5: '
                               'reflection / ellipsoidal light of a stellar companion')
    else:
        rep['incomplete'].append('phase 0.5 not covered')

    # 5. centroid and background. A significant shift alone is not enough: on a bright star with many
    #    transits even the target's own dip moves the light centre measurably whenever neighbours add
    #    light (GJ 1132 b: 0.18 mpix at 3.3σ). As in Kepler DV, turn the shift into the position of the
    #    dimming source (shift / depth) and veto only a significant shift whose source lies off the target.
    cen = {}
    for k, name in (('cx', 'MOM_CENTR1 (column)'), ('cy', 'MOM_CENTR2 (row)')):
        y = cat(k)
        if np.isfinite(y).sum() < 0.5 * len(y):
            rep['incomplete'].append(f'{name} missing')
            continue
        Dc, sDc, trc, _ = shift(t, y, P, t0, dur)
        if not trc:
            rep['incomplete'].append(f'{name}: no transit measurable')
            continue
        z = abs(Dc) / sDc if sDc > 0 else 0
        rep[f'centroid_{k}_shift_mpix'] = round(-Dc * 1e3, 3)
        rep[f'centroid_{k}_sigma'] = round(z, 2)
        cen[k] = (name, Dc, z)
    if cen and D > 0:
        off = float(np.sqrt(sum((Dc / D) ** 2 for _, Dc, _ in cen.values())))     # pixels
        rep['centroid_source_offset_px'] = round(off, 3)
        rep['centroid_source_offset_arcsec'] = round(off * 21.0, 1)
        for name, Dc, z in cen.values():
            if z > L['centroid_sigma_max'] and off > L['centroid_offset_px_max']:
                rep['fail'].append(f'{name} moves {-Dc * 1e3:.2f} mpix in transit ({z:.1f}σ > {L["centroid_sigma_max"]:g}σ), '
                                   f'placing the dimming source {off:.2f} px ({off * 21:.0f}″) from the target: '
                                   'the dip is probably on a neighbouring star')
    y = cat('bkg')
    if np.isfinite(y).sum() >= 0.5 * len(y):
        Db_, sDb_, trk, _ = shift(t, y, P, t0, dur)
        if trk:
            base = abs(float(np.median([x['base'] for x in trk])))
            frac = abs(Db_) / base if base > 0 else float('inf')
            zb = abs(Db_) / sDb_ if sDb_ > 0 else 0
            rep.update({'bkg_change_frac': round(frac, 4), 'bkg_change_sigma': round(zb, 2)})
            if frac > L['bkg_jump_frac_max'] and zb > L['bkg_sigma']:
                rep['fail'].append(f'SAP background changes {frac * 100:.0f} % ({zb:.1f}σ) during transits: '
                                   'scattered light / background event, not the star')
        else:
            rep['incomplete'].append('SAP_BKG: no transit measurable')
    else:
        rep['incomplete'].append('SAP_BKG missing')

    rep['passed'] = not rep['fail'] and not rep['incomplete']
    rel = lambda k: np.concatenate([s[k] - np.nanmedian(s[k]) if s[k] is not None and np.isfinite(s[k]).any()
                                    else np.full(len(s['t']), np.nan) for s in sectors])
    rep['_flat'] = {'t': t, 'pdc': pdc, 'sap': sap, 'cx': rel('cx'), 'cy': rel('cy')}   # figure only; not saved
    return rep


def hz_priority(radius_earth, insolation_earth):
    L = LIMITS
    return bool(radius_earth is not None and insolation_earth is not None
                and L['hz_seff'][0] <= insolation_earth <= L['hz_seff'][1] and radius_earth <= L['hz_rp_max'])


def figure(fl, rep, path, title):
    """Evidence figure for the deep vetting: per-transit depths, PDCSAP vs SAP fold, centroid fold."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    tr = rep.get('transits') or []
    e = rep['ephemeris']
    P, t0, dur = e['period'], e['t0_btjd'], e['duration_h'] / 24
    fig, ax = plt.subplots(3, 1, figsize=(10, 9), dpi=100)
    fig.patch.set_facecolor('#030712')
    for a in ax:
        a.set_facecolor('#030712'); a.tick_params(colors='#9ba8c8')
        for s in a.spines.values(): s.set_color('#1e2d55')
    if tr:
        ax[0].errorbar([x['tmid_btjd'] for x in tr], [x['depth_ppm'] for x in tr], [x['err_ppm'] for x in tr],
                       fmt='o', ms=3, color='#00d4ff', ecolor='#5a6888')
        ax[0].axhline(rep['pdc_depth_ppm'], color='#4ade80', lw=1)
        ax[0].axhline(0, color='#5a6888', lw=0.6, ls='--')
    ax[0].set_title(f'Every transit measured separately ({len(tr)}) · green = combined depth', color='#e8edf5', fontsize=10)
    ax[0].set_xlabel('BTJD', color='#9ba8c8'); ax[0].set_ylabel('depth ppm', color='#9ba8c8')
    t = fl['t']
    ph = ((t - t0) / P + 0.5) % 1 - 0.5
    win = max(3 * dur / P, 0.02)
    m = np.abs(ph) < win
    for k, col, lab in (('pdc', '#00d4ff', 'PDCSAP'), ('sap', '#fbbf24', 'SAP (raw, own detrending)')):
        if fl[k] is not None:
            _binned(ax[1], ph[m] * P * 24, (fl[k][m] - 1) * 1e6, col, lab)
    ax[1].legend(facecolor='#030712', labelcolor='#e8edf5', fontsize=8)
    ax[1].set_ylabel('ppm', color='#9ba8c8')
    ax[1].set_title(f'PDCSAP vs raw SAP, all sectors folded · SAP/PDCSAP depth ratio {rep.get("sap_pdc_ratio")}',
                    color='#e8edf5', fontsize=10)
    for k, col, lab in (('cx', '#f472b6', 'column'), ('cy', '#a78bfa', 'row')):
        if np.isfinite(fl[k]).sum():
            _binned(ax[2], ph[m] * P * 24, fl[k][m] * 1e3, col, f'centroid {lab} ({rep.get("centroid_" + k + "_sigma")}σ)')
    ax[2].legend(facecolor='#030712', labelcolor='#e8edf5', fontsize=8)
    ax[2].set_xlabel('Hours from mid-transit', color='#9ba8c8'); ax[2].set_ylabel('mpix', color='#9ba8c8')
    ax[2].set_title('Flux-weighted centroid in and out of transit', color='#e8edf5', fontsize=10)
    for a in ax[1:]:
        a.axvspan(-dur * 12, dur * 12, color='#4ade80', alpha=0.08)
    fig.suptitle(title, color='#e8edf5'); fig.tight_layout()
    fig.savefig(path, facecolor=fig.get_facecolor()); plt.close(fig)


def _binned(ax, x, y, col, lab, nb=40):
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < nb:
        return
    edges = np.linspace(x.min(), x.max(), nb + 1)
    idx = np.digitize(x, edges)
    bx = [x[idx == i].mean() for i in range(1, nb + 1) if np.sum(idx == i) > 3]
    by = [np.median(y[idx == i]) for i in range(1, nb + 1) if np.sum(idx == i) > 3]
    ax.plot(bx, by, 'o-', ms=3, color=col, label=lab)
