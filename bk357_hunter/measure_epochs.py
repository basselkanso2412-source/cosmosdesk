"""
Measure VSX fields (epoch of primary minimum, eclipse duration) for BK357 Discoveries.

For each find: download its TESS 2-min SPOC light curves, fold on the catalogued period,
locate the primary minimum (lowest 10-min bin, refined with a parabola), convert to BJD(TDB)
(TESS BTJD + 2457000), and measure the eclipse duration as the fraction of the period where the
folded flux is below 1 − 0.1 × depth. Prints results; --write adds them to data/tess_discoveries.json.
"""
import argparse, json, os, sys, warnings
import numpy as np

warnings.filterwarnings('ignore')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data', 'tess_discoveries.json')


def measure(f, max_sectors=3):
    import lightkurve as lk
    sr = lk.search_lightcurve(f'TIC {f["tic"]}', mission='TESS', author='SPOC', exptime=120)
    if len(sr) == 0:
        return {'error': 'no 2-min SPOC data'}
    sr = sr[-max_sectors:]                       # the most recent sectors (closest to "now" for the epoch)
    lc = sr.download_all(quality_bitmask='default').stitch().remove_nans()
    t, y = lc.time.value, lc.flux.value
    y = y / np.nanmedian(y)
    P = f['period_d']
    # fold, bin at ~0.2 % of the period, find primary minimum
    nb = 500
    ph = (t / P) % 1
    idx = (ph * nb).astype(int)
    prof = np.array([np.nanmedian(y[idx == i]) if np.any(idx == i) else np.nan for i in range(nb)])
    i0 = int(np.nanargmin(prof))
    # parabola through the three bins around the minimum (wrapping)
    a, b, c = prof[(i0 - 1) % nb], prof[i0], prof[(i0 + 1) % nb]
    den = a - 2 * b + c
    off = 0.5 * (a - c) / den if den and np.isfinite(den) else 0.0
    ph0 = ((i0 + 0.5 + off) / nb) % 1
    # epoch = an actual minimum inside the data (the one nearest the data's midpoint)
    n = np.round((np.median(t) / P) - ph0)
    epoch_btjd = (n + ph0) * P
    depth = 1 - np.nanmin(prof)
    below = np.isfinite(prof) & (prof < 1 - 0.1 * depth)
    # contiguous run of 'below' bins around the primary minimum
    w, j = 1, 1
    while below[(i0 + j) % nb] and j < nb // 2: w += 1; j += 1
    j = 1
    while below[(i0 - j) % nb] and j < nb // 2: w += 1; j += 1
    sectors = [int(x) for x in sr.table['sequence_number']] if 'sequence_number' in sr.table.colnames else None
    return {'epoch_bjd': round(float(epoch_btjd) + 2457000.0, 5), 'eclipse_duration_pct': round(100 * w / nb, 1),
            'measured_depth_pct': round(100 * depth, 1), 'epoch_sectors': sectors, 'n_points': int(len(t))}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    db = json.load(open(DATA, encoding='utf-8'))
    for f in db['finds']:
        try:
            m = measure(f)
        except Exception as e:
            m = {'error': f'{type(e).__name__}: {e}'}
        print(f['name'], 'P', f['period_d'], 'catalogued depth', f.get('depth_pct'), '→', m, flush=True)
        if a.write and 'epoch_bjd' in m and 'epoch_bjd' not in f:
            f['epoch_bjd'] = m['epoch_bjd']
            f['eclipse_duration_pct'] = m['eclipse_duration_pct']
            f['epoch_note'] = (f"Primary-minimum epoch and eclipse duration measured by BK357 from TESS 2-min data "
                               f"(sectors {m['epoch_sectors']}); BJD(TDB) = BTJD + 2457000.")
    if a.write:
        json.dump(db, open(DATA, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
        print('written', DATA)


if __name__ == '__main__':
    main()
