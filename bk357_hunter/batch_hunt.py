"""
BK357 batch hunt — run the blind transit search over a list of stars.

For each star:
  • download its real TESS 2-min light curves (SPOC, via MAST)
  • detrend, then search iteratively: find the strongest periodic dip, vet it,
    mask its transits, and search again (up to 3 signals) — so a smaller planet
    hiding behind a known one can still surface
  • verify every signal against the NASA Exoplanet Archive (confirmed + TOIs)

A signal is promoted to "BK357 candidate" only if it:
  - is not a known planet / TOI (or an alias of one),
  - has SDE ≥ 9 (periodogram peak stands far above the noise; Hippke & Heller 2019 use 9),
  - has ≥ 3 transits, passes odd/even and secondary-eclipse tests,
  - has depth ≤ 5 % (deeper is almost always a stellar companion).
Even then it is only a CANDIDATE needing human review and follow-up.

Resumable: stars already processed are skipped.
Usage: .venv/Scripts/python batch_hunt.py targets.csv --workers 6 --limit 500
"""

import argparse
import csv
import json
import os
import sys
import time
import traceback
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))


def process_star(row, outdir, max_sectors=2, pmin=0.5, pmax=15.0):
    import lightkurve as lk
    from hunt import bls_search, vet, archive_lookup, match

    from astropy.coordinates import SkyCoord
    import astropy.units as u

    sid = str(row['ID'])
    tic = sid.split()[-1]            # file key (Gaia source_id or TIC number)
    path = os.path.join(outdir, f'TIC{tic}.json')
    if os.path.exists(path):
        old = json.load(open(path))
        # re-run stars that failed on network problems or couldn't be verified
        if old.get('status') != 'error' and old.get('archive_ok', True):
            return old

    def retry(fn, tries=4):
        for k in range(tries):
            try:
                return fn()
            except Exception:
                if k == tries - 1:
                    raise
                time.sleep(30 * (k + 1))     # MAST rate limits / outages: back off and try again
    rec = {'tic': tic, 'star_id': sid, 'ra': float(row['ra']), 'dec': float(row['dec']), 'teff': row.get('Teff'),
           'rstar': row.get('rad'), 'dist_pc': float(row['d']) if row.get('d') else None,
           'tmag': row.get('Tmag'), 'signals': []}
    t_start = time.time()
    try:
        if sid.startswith('Gaia'):
            # Position propagated to the TESS epoch (nearby red dwarfs move fast)
            c = SkyCoord(float(row['ra_tess']) * u.deg, float(row['dec_tess']) * u.deg)
            sr = retry(lambda: lk.search_lightcurve(c, radius=12 * u.arcsec, mission='TESS', author='SPOC',
                                                    exptime=120))
            if len(sr):
                # keep only the target closest to the star (not a neighbour)
                closest = sr.table[np.argmin(sr.table['distance'])]['target_name']
                sr = sr[sr.table['target_name'] == closest]
                rec['tic_id'] = str(closest)
        else:
            sr = lk.search_lightcurve(f'TIC {tic}', mission='TESS', author='SPOC', exptime=120)
        if len(sr) == 0:
            rec['status'] = 'no 2-min data'
            json.dump(rec, open(path, 'w')); return rec
        lcs = retry(lambda: sr[:max_sectors].download_all(quality_bitmask='default'))
        lc = lcs.stitch().remove_nans().remove_outliers(sigma_upper=4, sigma_lower=1e9)
        flat = lc.flatten(window_length=721, polyorder=2, break_tolerance=10)
        t, f, e = flat.time.value, flat.flux.value, flat.flux_err.value
        ok = np.isfinite(f) & np.isfinite(e) & (e > 0)
        t, f, e = t[ok], f[ok], e[ok]
        rec['sectors'] = [int(x.meta.get('SECTOR')) for x in lcs]
        rec['n_points'] = int(len(t))
        rec['noise_ppm'] = float(1.4826 * np.median(np.abs(f - np.median(f))) * 1e6)
        if len(t) < 2000:
            rec['status'] = 'too few points'
            json.dump(rec, open(path, 'w')); return rec

        for k in range(3):
            arch = archive_lookup(tic, rec['ra'], rec['dec'])
            if arch.get('ok'):
                break
            time.sleep(20 * (k + 1))
        rec['archive_ok'] = arch.get('ok', False)
        rec['known'] = [p['pl_name'] for p in arch['confirmed']] + ['TOI-' + str(p['toi']) for p in arch['toi']]
        mask = np.ones(len(t), bool)
        for k in range(3):
            tt, ff, ee = t[mask], f[mask], e[mask]
            pm = min(pmax, (tt.max() - tt.min()) / 2)
            if pm <= pmin * 2:
                break
            best, _ = bls_search(tt, ff, ee, pmin, pm)
            best = vet(best)
            best['match'] = match(best, arch)
            if not best['match']['status'].startswith(('KNOWN', 'VERIFICATION')) and best['sde'] < 9:
                best['match'] = {'status': 'NO SIGNIFICANT SIGNAL (SDE < 9)'}
            best['iteration'] = k + 1
            known = best['match']['status'].startswith('KNOWN')
            best['bk357_candidate'] = bool(
                not known and rec['archive_ok'] and best['sde'] >= 9 and best['n_transits'] >= 3
                and not best['vetting_flags'] and 0 < best['depth'] <= 0.05)
            rec['signals'].append(best)
            if best['sde'] < 7:          # nothing significant left
                break
            # mask this signal's transits (±1 duration) and search again
            ph = ((t - best['t0'] + 0.5 * best['period']) % best['period']) - 0.5 * best['period']
            mask &= np.abs(ph) > best['duration']
        rec['status'] = 'done'
        if any(s['bk357_candidate'] for s in rec['signals']):
            np.savez_compressed(os.path.join(outdir, f'TIC{tic}_lc.npz'), t=t, f=f, e=e)
    except Exception as ex:
        rec['status'] = 'error'
        rec['error'] = f'{type(ex).__name__}: {str(ex)[:300]}'
        rec['trace'] = traceback.format_exc()[-800:]
    rec['seconds'] = round(time.time() - t_start, 1)
    json.dump(rec, open(path, 'w'), default=float)
    return rec


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('targets')
    ap.add_argument('--out', default=os.path.join(HERE, 'results', 'batch_mdwarfs'))
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--limit', type=int, default=500)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = list(csv.DictReader(open(a.targets)))[:a.limit]
    print(f'BK357 batch hunt: {len(rows)} stars, {a.workers} robots in parallel', flush=True)
    n = 0
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(process_star, r, a.out) for r in rows]
        for fu in as_completed(futs):
            n += 1
            try:
                r = fu.result()
            except Exception as e:
                print(f'[{n}/{len(rows)}] worker crash {e}', flush=True); continue
            sig = r.get('signals') or []
            top = sig[0] if sig else None
            flag = ' ★ BK357 CANDIDATE' if any(s.get('bk357_candidate') for s in sig) else ''
            desc = (f"P={top['period']:.4f}d SDE={top['sde']:.1f} {top['match']['status'][:24]}" if top else '')
            print(f"[{n}/{len(rows)}] TIC {r['tic']} {r.get('status')} {desc}{flag}", flush=True)
    summarise(a.out)


def summarise(outdir):
    recs = [json.load(open(os.path.join(outdir, fn))) for fn in os.listdir(outdir) if fn.endswith('.json')
            and fn.startswith('TIC')]
    done = [r for r in recs if r.get('status') == 'done']
    known_rec, cands = [], []
    for r in done:
        for s in r['signals']:
            if s['match']['status'].startswith('KNOWN'):
                known_rec.append((r['tic'], s['match'].get('name'), s['period'], s['sde']))
            if s.get('bk357_candidate'):
                cands.append((r['tic'], s['period'], s['depth'] * 1e6, s['duration'] * 24, s['sde'], s['n_transits']))
    summary = {
        'stars_total': len(recs),
        'stars_searched': len(done),
        'no_data': sum(r.get('status') == 'no 2-min data' for r in recs),
        'errors': sum(r.get('status') == 'error' for r in recs),
        'known_recovered': known_rec,
        'candidates': cands,
    }
    json.dump(summary, open(os.path.join(outdir, 'SUMMARY.json'), 'w'), indent=1, default=float)
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in summary.items()}))


if __name__ == '__main__':
    main()
