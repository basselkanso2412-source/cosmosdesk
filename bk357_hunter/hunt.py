"""
BK357 Transit Hunter — independent planet search on raw TESS photometry.

This does NOT read answers from a catalogue. It:
  1. downloads the star's real TESS light curve (SPOC pipeline, 2-min cadence,
     from MAST/STScI — the raw brightness measurements of the star),
  2. cleans and detrends it,
  3. runs a blind Box Least Squares period search (Kovács, Zucker & Mazeh 2002),
  4. vets the signal like professional teams do (odd/even depth test for
     eclipsing binaries, secondary-eclipse check, signal-to-noise),
  5. ONLY THEN compares with the NASA Exoplanet Archive to see whether the
     detection is a known planet, a known TOI, or something new.

Usage:  .venv/Scripts/python hunt.py "HD 209458"  [--max-sectors 3]
Output: results/<target>/result.json, lightcurve.npz, periodogram.png
"""

import argparse
import json
import math
import os
import warnings

import numpy as np
import requests
from astropy.timeseries import BoxLeastSquares

warnings.filterwarnings('ignore')
TAP = 'https://exoplanetarchive.ipac.caltech.edu/TAP/sync'
HERE = os.path.dirname(os.path.abspath(__file__))


def slug(s):
    return ''.join(c if c.isalnum() else '_' for c in s).strip('_')


def download(target, max_sectors):
    import lightkurve as lk
    sr = lk.search_lightcurve(target, mission='TESS', author='SPOC', exptime=120)
    if len(sr) == 0:
        raise SystemExit(f'No 2-min SPOC TESS light curves for {target}')
    sr = sr[:max_sectors]
    lcs = sr.download_all(quality_bitmask='default')
    sectors = [int(lc.meta.get('SECTOR')) for lc in lcs]
    lc = lcs.stitch().remove_nans()
    return lc, sectors


def clean(lc):
    # Upward outliers only (flares/cosmic rays) — never clip downward: that's where transits live
    lc = lc.remove_outliers(sigma_upper=4, sigma_lower=1e9)
    # Detrend stellar variability / systematics with a ~1-day Savitzky–Golay window
    flat = lc.flatten(window_length=721, polyorder=2, break_tolerance=10)
    return flat


def bls_search(t, f, e, pmin, pmax):
    def binned(width_min):
        bw = width_min / 1440
        ib = np.digitize(t, np.arange(t.min(), t.max() + bw, bw))
        cnt = np.bincount(ib)
        keep = cnt > 0
        return (np.bincount(ib, weights=t)[keep] / cnt[keep], np.bincount(ib, weights=f)[keep] / cnt[keep],
                np.sqrt(np.bincount(ib, weights=e ** 2)[keep]) / cnt[keep])

    durations = np.array([0.02, 0.03, 0.04, 0.06, 0.08, 0.1, 0.13, 0.16, 0.2, 0.25])  # red-dwarf transits can last <1 h

    # Stage 1 — coarse grid on 10-min bins: phase-drift criterion over one contiguous ~30-day stretch.
    # (Using the full multi-year baseline here would need millions of trial periods.)
    tb, fb, eb = binned(10)
    b_eff = min(t.max() - t.min(), 30.0)
    df = 0.03 / (3 * b_eff ** 2)
    freqs = np.arange(1 / pmax, 1 / pmin, df)
    periods = np.sort(1 / freqs)
    coarse = BoxLeastSquares(tb, fb, dy=eb).power(periods, durations, objective='snr')

    # Stage 2 — refine within ±3 coarse steps of the 5 strongest distinct peaks, at up to full-baseline
    # resolution but never more than 3000 trial frequencies per peak (multi-year TESS gaps otherwise
    # demand millions), on 4-min bins
    order = np.argsort(coarse.power)[::-1]
    peaks = []
    for j in order:
        if all(abs(coarse.period[j] - p) / p > 0.01 for p in peaks):
            peaks.append(float(coarse.period[j]))
        if len(peaks) == 5:
            break
    baseline = t.max() - t.min()
    df_fine = max(durations.min() / (4 * baseline ** 2), 6 * df / 3000)
    fine = np.unique(np.concatenate([
        1 / np.arange(1 / p - 3 * df, 1 / p + 3 * df, df_fine) for p in peaks]))
    fine = fine[(fine >= pmin) & (fine <= pmax)]
    tf, ff, ef = binned(4)
    bls = BoxLeastSquares(tf, ff, dy=ef)
    res_fine = bls.power(fine, durations, objective='snr')
    i = int(np.argmax(res_fine.power))
    res = coarse  # the periodogram we plot is the full-range coarse one
    res_i = res_fine
    best = dict(period=float(res_i.period[i]), t0=float(res_i.transit_time[i]),
                duration=float(res_i.duration[i]), depth=float(res_i.depth[i]),
                depth_err=float(res_i.depth_err[i]), snr=float(res_i.depth_snr[i]),
                power=float(res_i.power[i]))
    stats = bls.compute_stats(best['period'], best['duration'], best['t0'])
    # SDE: how far the peak stands above the periodogram noise
    p = res.power
    best['sde'] = float((p.max() - np.median(p)) / np.std(p))
    best['depth_odd'] = [float(x) for x in stats['depth_odd']]
    best['depth_even'] = [float(x) for x in stats['depth_even']]
    best['depth_secondary'] = [float(x) for x in stats['depth_phased']]
    best['n_transits'] = int(np.sum(stats['per_transit_count'] > 0))
    return best, res


def vet(b):
    flags = []
    (do, deo), (de, dee) = b['depth_odd'], b['depth_even']
    sig = abs(do - de) / math.hypot(deo, dee) if deo > 0 and dee > 0 else 0
    b['odd_even_sigma'] = sig
    if sig > 3:
        flags.append(f'Odd/even depths differ at {sig:.1f}σ — likely an eclipsing binary at twice the period')
    sd, sde = b['depth_secondary']
    b['secondary_sigma'] = sd / sde if sde > 0 else 0
    if sde > 0 and sd / sde > 3 and sd > 0.1 * b['depth']:
        flags.append('Significant secondary eclipse — consistent with a self-luminous companion (binary star)')
    if b['snr'] < 7.1:
        flags.append('SNR below the 7.1σ threshold used by TESS/Kepler pipelines')
    if b['n_transits'] < 2:
        flags.append('Fewer than 2 transits observed — period not confirmed')
    if b['depth'] > 0.05:
        flags.append('Depth >5% — too deep for most planets, check for a stellar companion')
    b['vetting_flags'] = flags
    b['verdict'] = 'PASS — planet-like signal' if not flags else 'NEEDS REVIEW'
    return b


def archive_lookup(target, ra, dec, radius_deg=30 / 3600):
    """Search 30" around the star in confirmed planets + TOIs.
    A plain RA/Dec box is used: the archive's firewall rejects ADQL CONTAINS(POINT…) queries."""
    dra = radius_deg / max(math.cos(math.radians(dec)), 1e-3)
    box = (f"ra between {ra - dra} and {ra + dra} and dec between {dec - radius_deg} and {dec + radius_deg}")
    out = {'confirmed': [], 'toi': [], 'ok': True}
    q1 = ("select pl_name,pl_orbper,pl_trandep,pl_ratror,pl_ratdor,pl_imppar,pl_trandur,pl_rade,st_rad,st_teff "
          f"from pscomppars where {box}")
    q2 = f"select toi,tfopwg_disp,pl_orbper,pl_trandep from toi where {box}"
    for key, q in (('confirmed', q1), ('toi', q2)):
        try:
            r = requests.get(TAP, params={'query': q, 'format': 'json'}, timeout=60)
            r.raise_for_status()
            out[key] = r.json()
        except Exception as e:
            out['ok'] = False
            out[key + '_error'] = f'{type(e).__name__}: {str(e)[:200]}'
    return out


def match(best, arch):
    """Is our blind period a known planet (or an alias of one)?"""
    if not arch.get('ok'):
        # Never call something "new" just because the lookup failed
        return {'status': 'VERIFICATION FAILED — archive unreachable; cannot claim novelty'}
    for p in arch['confirmed']:
        P = p.get('pl_orbper')
        if not P:
            continue
        for mult in (1, 2, 0.5, 3, 1 / 3):
            if abs(best['period'] - P * mult) / (P * mult) < 0.002:
                return {'status': 'KNOWN PLANET', 'name': p['pl_name'], 'catalog_period': P,
                        'alias': mult, 'period_error_ppm': (best['period'] - P * mult) / (P * mult) * 1e6}
    for p in arch['toi']:
        P = p.get('pl_orbper')
        if P and abs(best['period'] - P) / P < 0.002:
            return {'status': 'KNOWN TOI', 'name': 'TOI-' + str(p['toi']), 'catalog_period': P,
                    'disposition': p.get('tfopwg_disp')}
    return {'status': 'NOT IN CATALOGUES — candidate for follow-up (requires independent vetting before any claim)'}


def plot_periodogram(res, best, path, target):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 3.2), dpi=130)
    fig.patch.set_facecolor('#030712'); ax.set_facecolor('#030712')
    ax.plot(res.period, res.power, color='#00d4ff', lw=0.7)
    ax.axvline(best['period'], color='#4ade80', lw=1, ls='--')
    ax.set_xscale('log'); ax.set_xlabel('Trial period (days)', color='#9ba8c8')
    ax.set_ylabel('BLS SNR', color='#9ba8c8')
    ax.set_title(f'BK357 blind period search — {target}: peak at {best["period"]:.5f} d (SDE {best["sde"]:.0f})',
                 color='#e8edf5', fontsize=10)
    ax.tick_params(colors='#9ba8c8')
    for s in ax.spines.values(): s.set_color('#1e2d55')
    fig.tight_layout(); fig.savefig(path, facecolor=fig.get_facecolor()); plt.close(fig)


def main():
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('target')
    ap.add_argument('--max-sectors', type=int, default=3)
    ap.add_argument('--pmin', type=float, default=0.5)
    ap.add_argument('--pmax', type=float, default=15.0)
    a = ap.parse_args()

    outdir = os.path.join(HERE, 'results', slug(a.target))
    os.makedirs(outdir, exist_ok=True)

    print(f'[BK-07 PHOTOMETRIST] downloading TESS light curves for {a.target} …')
    lc, sectors = download(a.target, a.max_sectors)
    ra, dec = float(lc.meta['RA_OBJ']), float(lc.meta['DEC_OBJ'])
    tic = lc.meta.get('OBJECT') or lc.meta.get('TICID')
    print(f'  {len(lc)} raw measurements, sectors {sectors}, {tic}')

    flat = clean(lc)
    t = flat.time.value; f = flat.flux.value; e = flat.flux_err.value
    # Robust per-point scatter (MAD), so the transits themselves don't inflate it
    noise_ppm = float(1.4826 * np.median(np.abs(f - np.median(f))) * 1e6)
    print(f'  cleaned: {len(t)} points, scatter {noise_ppm:.0f} ppm per 2-min exposure')

    print('[BK-08 HUNTER] blind Box Least Squares search …')
    best, res = bls_search(t, f, e, a.pmin, min(a.pmax, (t.max() - t.min()) / 2))
    best = vet(best)
    print(f'  best: P = {best["period"]:.5f} d, depth = {best["depth"]*1e6:.0f} ppm, '
          f'dur = {best["duration"]*24:.2f} h, SNR = {best["snr"]:.1f}, SDE = {best["sde"]:.1f}')
    print(f'  vetting: {best["verdict"]} {best["vetting_flags"]}')

    print('[BK-09 VERIFIER] comparing with NASA Exoplanet Archive (only now) …')
    arch = archive_lookup(a.target, ra, dec)
    m = match(best, arch)
    print('  ', m)

    plot_periodogram(res, best, os.path.join(outdir, 'periodogram.png'), a.target)
    np.savez_compressed(os.path.join(outdir, 'lightcurve.npz'), t=t, f=f, e=e,
                        t_raw=lc.time.value, f_raw=lc.normalize().flux.value)
    result = dict(target=a.target, tic=str(tic), ra=ra, dec=dec, sectors=sectors,
                  n_points=int(len(t)), noise_ppm=noise_ppm, bls=best, match=m, archive=arch)
    with open(os.path.join(outdir, 'result.json'), 'w') as fh:
        json.dump(result, fh, indent=1, default=float)
    print(f'saved → {outdir}')


if __name__ == '__main__':
    main()
