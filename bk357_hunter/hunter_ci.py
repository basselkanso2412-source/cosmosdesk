"""
BK-08 DISCOVERY HUNTER — autonomous blind transit search for planets nobody has reported.

Runs on GitHub Actions on a schedule. Each run takes the next unsearched stars from the Gaia DR3
list of the ~3,000 nearest red dwarfs (nearest first), and for each one:

  1. finds its TESS 2-min SPOC light curves on MAST (position propagated to the J2000 TIC epoch)
  2. downloads the calibrated FITS light curves (up to 4 sectors, most recent first) and combines them
  3. drops flagged cadences, removes flares/cosmic rays (upward outliers only), detrends (~1-day window)
  4. Box Least Squares search 0.5–25 d, iterative (masks each signal and searches again, up to 3)
  5. vets each signal: SDE ≥ 9, ≥ 3 transits, odd/even depth test, secondary-eclipse test, depth ≤ 5 %
  6. estimates planet radius (√depth × R★) and stellar flux from the TIC stellar parameters
  7. ONLY THEN cross-matches the NASA Exoplanet Archive (confirmed planets) and the TOI list
  8. (1.2) deep vetting on ALL 2-min SPOC sectors before anything is called a candidate (deep_vet.py):
     quality/edge mask, raw-SAP agreement, per-transit leave-2-out, duration/starspot/spike tests,
     centroid and background veto, habitable-zone ranking

Classes (never "discovery"):
  Confirmed Exoplanet            — matches a confirmed planet (pipeline validation)
  Published Candidate            — matches a TOI
  Independent Unverified Candidate — passes vetting and matches nothing: needs follow-up
  False Positive                 — fails the eclipsing-binary tests
Every Independent Unverified Candidate is also "Requires Follow-up".

Persistent state lives in the repo (data/hunter/), so no star is searched twice and the history
survives deployments. Figures go to static/hunter/.

Usage: python bk357_hunter/hunter_ci.py --n 40 --workers 4
"""

import argparse
import csv
import json
import math
import os
import sys
import time
import traceback
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone

import numpy as np

warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
DATA = os.path.join(ROOT, 'data', 'hunter')
FIGS = os.path.join(ROOT, 'static', 'hunter')
GAIA = os.path.join(HERE, 'gaia_mdwarfs_30pc.csv')
VERSION = 'BK-08 hunter 1.3'
CANDIDATE_CLASSES = ('Independent Unverified Candidate', 'Requires Follow-up')
R_EARTH_PER_SUN = 109.076


def targets():
    rows = list(csv.DictReader(open(GAIA)))
    out = []
    for r in rows:
        ra, dec = float(r['ra']), float(r['dec'])
        dt = 2000.0 - 2016.0      # Gaia DR3 epoch → J2000 epoch of TIC coordinates on MAST
        out.append({'id': 'Gaia DR3 ' + r['source_id'], 'ra': ra, 'dec': dec,
                    'ra2000': ra + float(r['pmra']) / 3.6e6 * dt / math.cos(math.radians(dec)),
                    'dec2000': dec + float(r['pmdec']) / 3.6e6 * dt,
                    'dist_pc': round(1000 / float(r['parallax']), 2), 'G': float(r['phot_g_mean_mag'])})
    out.sort(key=lambda x: x['dist_pc'])
    return out


def retry(fn, tries=4, wait=20):
    for k in range(tries):
        try:
            return fn()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(wait * (k + 1))


def stellar(meta):
    g = lambda k: (float(meta[k]) if meta.get(k) not in (None, '') and np.isfinite(float(meta[k])) else None)
    teff, rad, logg = g('TEFF'), g('RADIUS'), g('LOGG')
    mass = 10 ** (logg - 4.438) * rad ** 2 if (logg and rad) else None
    return {'teff': teff, 'radius_rsun': rad, 'logg': logg, 'mass_msun': round(mass, 3) if mass else None,
            'tmag': g('TESSMAG')}


def planet_numbers(sig, st):
    out = {}
    if st['radius_rsun'] and sig['depth'] > 0:
        out['radius_earth'] = round(math.sqrt(sig['depth']) * st['radius_rsun'] * R_EARTH_PER_SUN, 2)
    if st['mass_msun'] and st['teff'] and st['radius_rsun']:
        a_au = (st['mass_msun'] * (sig['period'] / 365.25) ** 2) ** (1 / 3)
        lum = st['radius_rsun'] ** 2 * (st['teff'] / 5772) ** 4
        out['a_au'] = round(a_au, 5)
        out['insolation_earth'] = round(lum / a_au ** 2, 3)
    return out


def figure(t_raw, f_raw, t, f, sig, path, title):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    P, t0, dur = sig['period'], sig['t0'], sig['duration']
    fig, ax = plt.subplots(3, 1, figsize=(10, 9), dpi=100)
    fig.patch.set_facecolor('#030712')
    for a in ax:
        a.set_facecolor('#030712'); a.tick_params(colors='#9ba8c8')
        for s in a.spines.values(): s.set_color('#1e2d55')
    ax[0].plot(t_raw, f_raw, ',', color='#5a6888'); ax[0].set_title('Raw PDCSAP flux (normalised)', color='#e8edf5', fontsize=10)
    ax[1].plot(t, f, ',', color='#9ba8c8')
    tt = t0 + P * np.arange(np.ceil((t.min() - t0) / P), np.floor((t.max() - t0) / P) + 1)
    for x in tt: ax[1].axvline(x, color='#4ade80', lw=0.5, alpha=0.5)
    ax[1].set_title('Detrended flux · green = predicted transits', color='#e8edf5', fontsize=10)
    ph = ((t - t0 + 0.5 * P) % P - 0.5 * P) * 24
    win = max(3 * dur * 24, 2)
    m = np.abs(ph) < win
    ax[2].plot(ph[m], (f[m] - 1) * 1e6, '.', ms=2, color='#5a6888')
    edges = np.linspace(-win, win, 41)
    idx = np.digitize(ph[m], edges)
    bx = [ph[m][idx == i].mean() for i in range(1, len(edges)) if np.any(idx == i)]
    by = [((f[m] - 1) * 1e6)[idx == i].mean() for i in range(1, len(edges)) if np.any(idx == i)]
    ax[2].plot(bx, by, 'o-', color='#00d4ff', ms=4)
    ax[2].set_xlabel('Hours from mid-transit', color='#9ba8c8'); ax[2].set_ylabel('ppm', color='#9ba8c8')
    ax[2].set_title(f'Phase-folded: P = {P:.5f} d, depth {sig["depth"] * 1e6:.0f} ppm, SDE {sig["sde"]:.1f}',
                    color='#e8edf5', fontsize=10)
    fig.suptitle(title, color='#e8edf5'); fig.tight_layout()
    fig.savefig(path, facecolor=fig.get_facecolor()); plt.close(fig)


GAIA_TAP = 'https://gea.esac.esa.int/tap-server/tap/sync'


def gaia_field(gaia_id, ra, dec, radius_arcmin=2.5):
    """Gaia DR3 stars within 2.5′ (the radius TESS follow-up uses for nearby-eclipsing-binary checks).
    Returns the target's photometry and every neighbour, with positions at epoch 2016.0."""
    import requests
    q = ('SELECT source_id, ra, dec, pmra, pmdec, phot_g_mean_mag, bp_rp FROM gaiadr3.gaia_source WHERE '
         f"1 = CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {ra}, {dec}, {radius_arcmin / 60}))")
    r = retry(lambda: requests.get(GAIA_TAP, params={'REQUEST': 'doQuery', 'LANG': 'ADQL', 'FORMAT': 'json',
                                                       'QUERY': q}, timeout=90), tries=3, wait=10)
    r.raise_for_status()
    js = r.json()
    cols = [c['name'] for c in js['metadata']]
    rows = [dict(zip(cols, x)) for x in js['data']]
    sid = gaia_id.split()[-1]
    tgt = next((x for x in rows if str(x['source_id']) == sid), None)
    if not tgt:
        raise ValueError('target not found in Gaia DR3 cone')
    nb = []
    for x in rows:
        if str(x['source_id']) == sid or x['phot_g_mean_mag'] is None:
            continue
        nb.append({'gaia': str(x['source_id']), 'ra': x['ra'], 'dec': x['dec'], 'pmra': x['pmra'], 'pmdec': x['pmdec'],
                   'G': round(x['phot_g_mean_mag'], 3), 'bp_rp': round(x['bp_rp'], 3) if x['bp_rp'] is not None else None})
    return {'source': 'Gaia DR3 (ESA archive TAP)', 'radius_arcmin': radius_arcmin, 'epoch': 2016.0,
            'target': {'gaia': sid, 'ra': tgt['ra'], 'dec': tgt['dec'], 'pmra': tgt['pmra'], 'pmdec': tgt['pmdec'],
                       'G': round(tgt['phot_g_mean_mag'], 3), 'bp_rp': round(tgt['bp_rp'], 3) if tgt['bp_rp'] is not None else None},
            'neighbours': nb}


TESS_ORBIT_D = 13.7


def physics_flags(sig, star, t, f):
    """Tests a planet transit must pass. Each failure is a reason, stated in words."""
    reasons = []
    P, dur = sig['period'], sig['duration']
    # 1. duration: a planet cannot take longer to cross the star than geometry allows (Kepler III, b = 0)
    if star.get('mass_msun') and star.get('radius_rsun'):
        a_au = (star['mass_msun'] * (P / 365.25) ** 2) ** (1 / 3)
        k = math.sqrt(max(sig['depth'], 0))
        x = star['radius_rsun'] * 0.00465047 * (1 + k) / a_au
        t_max = P / math.pi * math.asin(min(1.0, x))
        sig['t14_max_h'] = round(t_max * 24, 2)
        if dur > 1.5 * t_max:
            reasons.append(f'dip lasts {dur * 24:.1f} h but a planet can cross this star in at most {t_max * 24:.1f} h')
    else:
        sig['t14_max_h'] = None
    # 2. shape: outside the dip a transit light curve is flat; spots / ellipsoidal variation make it wave
    ph = ((t - sig['t0']) / P + 0.5) % 1 - 0.5
    out = np.abs(ph * P) > 1.5 * dur
    edges = np.linspace(-0.5, 0.5, 41)
    idx = np.digitize(ph[out], edges)
    means = [np.mean(f[out][idx == i]) for i in range(1, len(edges)) if np.sum(idx == i) > 20]
    if len(means) >= 10:
        wave = (np.max(means) - np.min(means)) / 2
        sig['out_of_transit_amp_ppm'] = round(float(wave * 1e6), 1)
        if wave > 0.3 * sig['depth']:
            reasons.append(f'brightness waves by ±{wave * 1e6:.0f} ppm outside the dip at the same period '
                           '(rotating starspots or ellipsoidal variation, not a transit)')
    # 3. TESS orbit systematics
    for m in (0.5, 1, 2):
        if abs(P / (TESS_ORBIT_D * m) - 1) < 0.04:
            reasons.append(f'period is within 4% of {TESS_ORBIT_D * m:g} d, a multiple of the TESS orbit (instrument systematics)')
    return reasons


def classify(sig, archive_ok, star):
    st = sig['match']['status']
    if st.startswith('KNOWN PLANET'):
        return 'Confirmed Exoplanet'
    if st.startswith('KNOWN TOI'):
        return 'Published Candidate'
    if sig['sde'] < 7:
        return None                                   # not significant: noise, not reported
    flags = ' '.join(sig['vetting_flags']).lower()
    if (sig.get('fp_reasons') or 'binary' in flags or 'secondary eclipse' in flags or sig['depth'] > 0.05):
        return 'False Positive'
    if not (archive_ok and sig['sde'] >= 9 and sig['n_transits'] >= 3 and not sig['vetting_flags']):
        return None
    if not (star.get('mass_msun') and star.get('radius_rsun')):
        return 'Requires Follow-up'                   # cannot test the transit duration without stellar parameters
    return 'Independent Unverified Candidate'


def analyse(tg, max_sectors=4, pmin=0.5, pmax=25.0):
    import lightkurve as lk
    import astropy.units as u
    from astropy.coordinates import SkyCoord
    from hunt import bls_search, vet, archive_lookup, match
    import deep_vet as dv

    rec = {'id': tg['id'], 'ra': tg['ra'], 'dec': tg['dec'], 'dist_pc': tg['dist_pc'], 'signals': [],
           'analysed_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'version': VERSION}
    t_start = time.time()
    try:
        c = SkyCoord(tg['ra2000'] * u.deg, tg['dec2000'] * u.deg)
        sr = retry(lambda: lk.search_lightcurve(c, radius=12 * u.arcsec, mission='TESS', author='SPOC', exptime=120))
        if len(sr) == 0:
            rec['status'] = 'no 2-min TESS data'
            return rec
        closest = sr.table[np.argmin(sr.table['distance'])]['target_name']
        sr = sr[sr.table['target_name'] == closest]
        rec['tic'] = int(closest)
        sr_all = sr
        rec['sectors_available'] = len(sr_all)
        sr = sr[-max_sectors:]
        # quality_bitmask='none' + our own mask: drop EVERY non-zero QUALITY flag and ±3 h around sector
        # edges and downlink gaps (> 0.2 d), where scattered light and thermal settling fake dips
        lcs = retry(lambda: sr.download_all(quality_bitmask='none'))
        rec['sectors'] = sorted(int(x.meta.get('SECTOR')) for x in lcs)
        rec['obs_ids'] = [str(x) for x in sr.table['obsid']] if 'obsid' in sr.table.colnames else []
        rec['star'] = stellar(lcs[0].meta)
        cleaned = [dv.clean_lc(x)[0] for x in lcs]
        cleaned = [x for x in cleaned if len(x) > 500]
        if not cleaned:
            rec['status'] = 'too few good points'
            return rec
        lc = lk.LightCurveCollection(cleaned).stitch().remove_nans().remove_outliers(sigma_upper=4, sigma_lower=1e9)
        t_raw, f_raw = lc.time.value, lc.normalize().flux.value
        rec['date_range_btjd'] = [round(float(t_raw.min()), 3), round(float(t_raw.max()), 3)]
        flat = lc.flatten(window_length=721, polyorder=2, break_tolerance=10)
        t, f, e = flat.time.value, flat.flux.value, flat.flux_err.value
        ok = np.isfinite(f) & np.isfinite(e) & (e > 0)
        t, f, e = t[ok], f[ok], e[ok]
        rec['n_points'] = int(len(t))
        rec['noise_ppm'] = round(float(1.4826 * np.median(np.abs(f - np.median(f))) * 1e6), 1)
        if len(t) < 2000:
            rec['status'] = 'too few good points'
            return rec

        arch = archive_lookup(str(rec['tic']), tg['ra'], tg['dec'])
        for k in range(2):
            if arch.get('ok'):
                break
            time.sleep(15)
            arch = archive_lookup(str(rec['tic']), tg['ra'], tg['dec'])
        rec['archive_ok'] = bool(arch.get('ok'))
        rec['known'] = [p['pl_name'] for p in arch['confirmed']] + ['TOI-' + str(p['toi']) for p in arch['toi']]

        mask = np.ones(len(t), bool)
        for it in range(3):
            tt, ff, ee = t[mask], f[mask], e[mask]
            pm = min(pmax, (tt.max() - tt.min()) / 3)
            if pm <= pmin * 2:
                break
            sig, _ = bls_search(tt, ff, ee, pmin, pm)
            sig = vet(sig)
            sig['match'] = match(sig, arch)
            sig['iteration'] = it + 1
            sig.update(planet_numbers(sig, rec['star']))
            sig['fp_reasons'] = physics_flags(sig, rec['star'], t, f)
            rec['signals'].append(sig)
            if sig['sde'] < 7:
                break
            ph = ((t - sig['t0'] + 0.5 * sig['period']) % sig['period']) - 0.5 * sig['period']
            mask &= np.abs(ph) > sig['duration']
        # 4. repeat test: variability keeps coming back at the same period once masked. But a real transit
        #    does too when the first search got the period slightly wrong: the mask drifts off later
        #    transits and the next search re-finds the same dips (this fired on GJ 357 b, L 98-59 c and d).
        #    So it is a soft flag: it does not reject a signal by itself; deep vetting on all sectors
        #    (out-of-transit waves at P and P/2, per-transit consistency, leave-2-out) decides.
        sg = rec['signals']
        for i, x in enumerate(sg):
            for y in sg[i + 1:]:
                r = y['period'] / x['period']
                if any(abs(r / m - 1) < 0.01 for m in (1, 2, 0.5, 3, 1 / 3)):
                    for z in (x, y):
                        why = f'the same period (or a multiple) recurs after masking ({x["period"]:.4f} / {y["period"]:.4f} d): periodic variability'
                        z.setdefault('soft_flags', [])
                        if why not in z['soft_flags']:
                            z['soft_flags'].append(why)
        all_sectors = None
        search_baseline = float(t.max() - t.min())
        for sig in sg:
            sig['class'] = classify(sig, rec['archive_ok'], rec['star'])
            sig['hz_priority'] = dv.hz_priority(sig.get('radius_earth'), sig.get('insolation_earth'))
            # 5. deep vetting on every available sector. Candidates must pass it; known planets and TOIs
            #    get it too, as a running check that it does not reject real planets.
            if sig['class'] and sig['class'] != 'False Positive':
                try:
                    if all_sectors is None:
                        rest = sr_all[:-max_sectors] if len(sr_all) > max_sectors else None
                        more = list(retry(lambda: rest.download_all(quality_bitmask='none')) or []) if rest is not None else []
                        all_sectors = [s for s in (dv.sector_arrays(x) for x in list(lcs) + more) if len(s['t']) > 500]
                    rep = dv.run(all_sectors, sig, rec['star'], search_baseline)
                    flat = rep.pop('_flat')
                    vfig = f'TIC{rec["tic"]}_s{sig["iteration"]}_vet.png'
                    try:
                        dv.figure(flat, rep, os.path.join(FIGS, vfig),
                                  f'TIC {rec["tic"]} · deep vetting on {len(all_sectors)} sectors · signal {sig["iteration"]}')
                        rep['figure'] = f'/static/hunter/{vfig}'
                    except Exception as ex:
                        rep['figure_error'] = f'{type(ex).__name__}: {str(ex)[:120]}'
                    if len(rep['transits']) > 200:
                        rep['transits_note'] = f'{len(rep["transits"])} transits measured; first 200 listed'
                        rep['transits'] = rep['transits'][:200]
                except Exception as ex:
                    rep = {'passed': False, 'fail': [], 'incomplete': [f'deep vetting crashed: {type(ex).__name__}: {str(ex)[:200]}']}
                sig['deep_vetting'] = rep
                if rep.get('passed'):
                    try:
                        if 'field' not in rec:
                            rec['field'] = gaia_field(tg['id'], tg['ra'], tg['dec'])
                        sig['field'] = rec['field']
                    except Exception as ex:
                        sig['field'] = {'error': f'{type(ex).__name__}: {str(ex)[:150]}'}
                if sig['class'] in CANDIDATE_CLASSES:
                    if rep['fail']:
                        sig['fp_reasons'] = sig.get('fp_reasons', []) + rep['fail']
                        sig['class'] = 'False Positive'
                    elif not rep['passed']:
                        sig['class'] = 'Requires Follow-up'
            if sig['class'] == 'False Positive':             # rejected on other grounds: show the soft flag too
                sig['fp_reasons'] = sig.get('fp_reasons', []) + [w for w in sig.get('soft_flags', [])
                                                                 if w not in sig.get('fp_reasons', [])]
            if sig['class'] in CANDIDATE_CLASSES:
                sig['requires_followup'] = True
            if sig['class']:
                fig = f'TIC{rec["tic"]}_s{sig["iteration"]}.png'
                figure(t_raw, f_raw, t, f, sig, os.path.join(FIGS, fig),
                       f'TIC {rec["tic"]} · {sig["class"]} · signal {sig["iteration"]}')
                sig['figure'] = f'/static/hunter/{fig}'
        rec['status'] = 'searched'
    except Exception as ex:
        rec['status'] = 'error'
        rec['error'] = f'{type(ex).__name__}: {str(ex)[:300]}'
        rec['trace'] = traceback.format_exc()[-600:]
    rec['seconds'] = round(time.time() - t_start, 1)
    return rec


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=40)
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--only', help='comma-separated Gaia DR3 ids (testing)')
    ap.add_argument('--revet', action='store_true',
                    help='re-analyse every star that currently holds a candidate made by an older version')
    ap.add_argument('--dry-run', action='store_true', help='print results, write nothing (validation)')
    a = ap.parse_args()
    os.makedirs(DATA, exist_ok=True); os.makedirs(FIGS, exist_ok=True)
    proc_path = os.path.join(DATA, 'processed.json')
    sig_path = os.path.join(DATA, 'signals.json')
    run_path = os.path.join(DATA, 'runs.json')
    processed = json.load(open(proc_path)) if os.path.exists(proc_path) else {}
    signals = json.load(open(sig_path)) if os.path.exists(sig_path) else []
    runs = json.load(open(run_path)) if os.path.exists(run_path) else []

    all_t = targets()
    if a.only or a.revet:
        want = {'Gaia DR3 ' + x.strip() for x in a.only.split(',')} if a.only else set()
        if a.revet:
            want |= {s['gaia_id'] for s in signals if s['class'] in CANDIDATE_CLASSES and s.get('version') != VERSION}
        todo = [t for t in all_t if t['id'] in want]
    else:
        # skip done stars; retry errors (network) but not more than 3 times
        todo = [t for t in all_t if t['id'] not in processed
                or (processed[t['id']].get('status') == 'error' and processed[t['id']].get('attempts', 1) < 3)][:a.n]
    started = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    print(f'{VERSION}: {len(todo)} stars this run · {len(processed)} already searched of {len(all_t)}', flush=True)

    results = []
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(analyse, tg) for tg in todo]
        for i, fu in enumerate(as_completed(futs), 1):
            r = fu.result()
            results.append(r)
            tops = [f"{s['class']} P={s['period']:.4f}d SDE={s['sde']:.1f}"
                    + (f" deep={'PASS' if s['deep_vetting'].get('passed') else 'FAIL'}" if s.get('deep_vetting') else '')
                    + (' HZ-PRIORITY' if s.get('hz_priority') else '') for s in r['signals'] if s.get('class')]
            print(f"[{i}/{len(todo)}] {r['id']} TIC {r.get('tic', '?')} {r['status']} {r.get('sectors', '')} "
                  f"{r.get('error', '')} {tops}", flush=True)
            if a.dry_run:
                for s in r['signals']:
                    print(f"    signal {s['iteration']}: P={s['period']:.4f} SDE={s['sde']:.2f} SNR={s['snr']:.1f} "
                          f"depth={s['depth'] * 1e6:.0f}ppm dur={s['duration'] * 24:.2f}h n={s['n_transits']} "
                          f"class={s.get('class')} flags={s['vetting_flags']} fp={s.get('fp_reasons')} soft={s.get('soft_flags')}", flush=True)
                    if s.get('deep_vetting'):
                        d = {k: v for k, v in s['deep_vetting'].items() if k not in ('transits', 'limits')}
                        print('   ', json.dumps(d, default=float, ensure_ascii=False), flush=True)
    if a.dry_run:
        return

    for r in results:
        prev = processed.get(r['id'], {})
        if r['status'] == 'searched':          # a fresh analysis replaces everything older for this star
            signals = [x for x in signals if x['gaia_id'] != r['id']]
        processed[r['id']] = {k: r.get(k) for k in ('tic', 'status', 'sectors', 'n_points', 'noise_ppm', 'dist_pc',
                                                     'analysed_utc', 'error', 'known', 'archive_ok')}
        processed[r['id']]['attempts'] = prev.get('attempts', 0) + 1
        for s in r['signals']:
            if not s.get('class'):
                continue
            signals = [x for x in signals if not (x['tic'] == r.get('tic') and abs(x['period'] - s['period']) / s['period'] < 1e-3)]
            signals.append({
                'tic': r.get('tic'), 'gaia_id': r['id'], 'ra': r['ra'], 'dec': r['dec'], 'dist_pc': r['dist_pc'],
                'star': r.get('star'), 'sectors': r.get('sectors'), 'obs_ids': r.get('obs_ids'),
                'date_range_btjd': r.get('date_range_btjd'), 'n_points': r.get('n_points'), 'noise_ppm': r.get('noise_ppm'),
                'class': s['class'], 'requires_followup': s.get('requires_followup', False),
                'period': s['period'], 't0_btjd': s['t0'], 'epoch_bjd': round(s['t0'] + 2457000, 5),
                'duration_h': round(s['duration'] * 24, 3), 'depth_ppm': round(s['depth'] * 1e6, 1),
                'depth_err_ppm': round(s['depth_err'] * 1e6, 1), 'snr': round(s['snr'], 1), 'sde': round(s['sde'], 2),
                'n_transits': s['n_transits'], 'odd_even_sigma': round(s.get('odd_even_sigma', 0), 2),
                'secondary_sigma': round(s.get('secondary_sigma', 0), 2), 'vetting_flags': s['vetting_flags'],
                'radius_earth': s.get('radius_earth'), 'insolation_earth': s.get('insolation_earth'), 'a_au': s.get('a_au'),
                'match': s['match'], 'figure': s.get('figure'),
                'fp_reasons': s.get('fp_reasons', []), 't14_max_h': s.get('t14_max_h'),
                'out_of_transit_amp_ppm': s.get('out_of_transit_amp_ppm'),
                'hz_priority': s.get('hz_priority', False), 'deep_vetting': s.get('deep_vetting'),
                'field': s.get('field'),
                'sectors_available': r.get('sectors_available'),
                'checks_not_done': ['difference-image centroid (only flux-weighted centroids tested)', 'SIMBAD',
                                    'ground-based follow-up'],
                'analysed_utc': r['analysed_utc'], 'version': r['version'],
            })
    runs.append({'started_utc': started, 'finished_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                 'stars': len(results), 'searched': sum(r['status'] == 'searched' for r in results),
                 'no_data': sum(r['status'].startswith('no ') for r in results),
                 'errors': sum(r['status'] == 'error' for r in results), 'version': VERSION,
                 'commit': os.getenv('GITHUB_SHA', 'local')[:7]})
    runs = runs[-200:]
    json.dump(processed, open(proc_path, 'w'), indent=0)
    json.dump(signals, open(sig_path, 'w'), indent=1, default=float)
    json.dump(runs, open(run_path, 'w'), indent=1)
    counts = {}
    for s in signals:
        counts[s['class']] = counts.get(s['class'], 0) + 1
    hz_top = sum(1 for s in signals if s.get('hz_priority') and s['class'] in CANDIDATE_CLASSES)
    summary = {'updated_utc': runs[-1]['finished_utc'], 'version': VERSION, 'targets_total': len(all_t),
               'stars_processed': len(processed),
               'stars_searched': sum(1 for p in processed.values() if p['status'] == 'searched'),
               'stars_no_data': sum(1 for p in processed.values() if (p['status'] or '').startswith('no ')),
               'stars_error': sum(1 for p in processed.values() if p['status'] == 'error'),
               'signals_by_class': counts, 'hz_priority_candidates': hz_top, 'last_run': runs[-1]}
    json.dump(summary, open(os.path.join(DATA, 'summary.json'), 'w'), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
