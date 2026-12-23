"""BK357 TESS robots: search one TESS sector for eclipsing binaries that no catalogue lists.

Runs on GitHub Actions (too slow for a web request). Steps for one sector:
  1. read the header of every 2-min light curve (a 6 kB range request) and keep cool dwarfs
  2. download their light curves and look for repeated sharp dips (detached eclipsing binaries)
  3. check each hit against VSX and the main variable-star catalogues (VizieR)
  4. pixel check: is the dip on the target star or on a neighbour? (target pixel file, difference image)
  5. add the survivors to data/tess_discoveries.json as 'robot_candidate' with a figure in static/tess/

A robot candidate is not a discovery: a person must look at it before anything is submitted.
Data: NASA TESS, SPOC light curves from MAST (archive.stsci.edu).

Usage: python -m tess_robots.robot --sector 108 [--max-stars 3000]
"""
import argparse, json, os, re, sys, tempfile, time, urllib.parse
import concurrent.futures as cf
from datetime import datetime, timezone

import numpy as np
import requests
from astropy.io import fits
from astropy.timeseries import BoxLeastSquares
from scipy.ndimage import median_filter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data', 'tess_discoveries.json')
FIGS = os.path.join(ROOT, 'static', 'tess')
SCRIPT = 'https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_{s}_{kind}.sh'
VIZIER = 'https://vizier.cfa.harvard.edu/viz-bin/asu-tsv'
CATS = {'Gaia DR3 EB': 'I/358/veb', 'TESS EB catalogue': 'J/ApJS/258/16/tess-ebs',
        'Kostov 2025 vetted EBs': 'J/ApJS/279/50/table3', 'Kostov 2025 literature EBs': 'J/ApJS/279/50/table4',
        'ASAS-SN': 'II/366/catv2021', 'ATLAS': 'J/AJ/156/241/table4', 'GCVS': 'B/gcvs/gcvs_cat'}
S = requests.Session()
S.headers['User-Agent'] = 'BK357-TESS-robots (CosmosDesk)'
# VizieR (CfA mirror) answers any custom User-Agent with "Too many requests", so it gets a plain session.
V = requests.Session()


def log(*a):
    print(*a, flush=True)


def get(url, tries=3, **kw):
    t = kw.pop('timeout', 90)
    for i in range(tries):
        try:
            r = S.get(url, timeout=t, **kw)
            r.raise_for_status()
            return r
        except Exception as e:
            err = e
            time.sleep(2 + 3 * i)
    raise err


def sector_urls(sector, kind):
    txt = get(SCRIPT.format(s=sector, kind=kind), timeout=180).text
    out = {}
    for u in re.findall(r'(https?://\S+_%s\.fits)' % kind, txt):
        m = re.search(r'-(\d{16})-', u)
        if m:
            out[int(m.group(1))] = u
    return out


# ── 1. Pick cool dwarfs from the light-curve headers ────────────────────────

def header(url):
    r = get(url, headers={'Range': 'bytes=0-5759'}, timeout=60)
    return fits.Header.fromstring(r.content[:5760].decode('ascii', 'ignore'))


def cool_dwarfs(urls, max_stars, teff_max=4500, tmag_max=14.0):
    def one(item):
        tic, u = item
        try:
            h = header(u)
            te, tm, lg = h.get('TEFF'), h.get('TESSMAG'), h.get('LOGG')
            if te and tm and te < teff_max and tm < tmag_max and (lg is None or lg > 3.5):
                return tic, dict(teff=float(te), tmag=float(tm), ra=h.get('RA_OBJ'), dec=h.get('DEC_OBJ'))
        except Exception:
            pass
        return None
    sel = {}
    with cf.ThreadPoolExecutor(16) as ex:
        for n, res in enumerate(ex.map(one, urls.items())):
            if res:
                sel[res[0]] = res[1]
            if n % 2000 == 1999:
                log(f'  headers read: {n + 1}/{len(urls)}, cool dwarfs so far {len(sel)}')
    items = sorted(sel.items(), key=lambda kv: kv[1]['tmag'])[:max_stars]
    return dict(items)


# ── 2. Eclipse search ───────────────────────────────────────────────────────

def load_lc(url, col='PDCSAP_FLUX'):
    raw = get(url, timeout=180).content
    with tempfile.NamedTemporaryFile(suffix='.fits') as tf:
        tf.write(raw); tf.flush()
        with fits.open(tf.name) as h:
            d = h[1].data
            t, f, q = np.array(d['TIME'], float), np.array(d[col], float), np.array(d['QUALITY'])
            crowd = h[1].header.get('CROWDSAP')
    m = np.isfinite(t) & np.isfinite(f) & (q == 0)
    t, f = t[m], f[m]
    return t, f / np.median(f) if len(f) else f, crowd


def find_eclipses(tic, info, url, sector):
    try:
        t, f, crowd = load_lc(url)
    except Exception:
        return None
    if len(t) < 3000:
        return None
    r = f / median_filter(f, size=361, mode='nearest') - 1          # remove spots / slow trends (12 h window)
    sd = 1.4826 * np.median(np.abs(r))
    low = np.where(r < -max(6 * sd, 0.02))[0]                         # dips deeper than 2% and 6 sigma
    if len(low) < 9:
        return None
    groups = np.split(low, np.where(np.diff(t[low]) > 0.1)[0] + 1)
    ev = [(t[g].mean(), r[g].min()) for g in groups if len(g) >= 3]
    if len(ev) < 3 or -np.median([e[1] for e in ev]) < 0.02:
        return None
    span = t.max() - t.min()
    bls = BoxLeastSquares(t, r)
    periods = np.exp(np.linspace(np.log(0.4), np.log(min(20, span / 2)), 20000))
    res = bls.power(periods, [0.04, 0.08, 0.12, 0.2], objective='snr')
    i = int(np.argmax(res.power))
    P, t0 = float(res.period[i]), float(res.transit_time[i])
    # Two similar eclipses per orbit make the search lock onto half the true period.
    # Fold on 2P: if the odd and even eclipses differ in depth, the true period is 2P.
    def depth_at(phase0, per):
        w = np.abs((((t - t0) / per - phase0) + 0.5) % 1 - 0.5) * per < 0.02
        return (-np.median(r[w]), 1.4826 * np.median(np.abs(r[w] - np.median(r[w]))) / np.sqrt(w.sum())) if w.sum() > 5 else (0, 1)
    (d1, e1), (d2, e2) = depth_at(0, 2 * P), depth_at(0.5, 2 * P)
    if abs(d1 - d2) > max(5 * np.hypot(e1, e2), 0.1 * max(d1, d2)) and 2 * P < span:
        P = 2 * P
        if d2 > d1:
            t0 += P / 2
    ph = ((t - t0) / P + 0.5) % 1 - 0.5
    sec = []
    for c in np.arange(0.25, 0.751, 0.005):
        w = np.abs(((ph - c) + 0.5) % 1 - 0.5) < 0.01
        sec.append(np.median(r[w]) if w.sum() > 5 else 0)
    j = int(np.argmin(sec))
    return dict(tic=tic, sector=sector, P=P, t0=t0, depth=float(-np.median([e[1] for e in ev])),
                n_events=len(ev), secondary=float(-sec[j]), secondary_phase=round(0.25 + 0.005 * j, 3),
                crowdsap=crowd, lc_url=url, **info)


# ── 3. Catalogue check ──────────────────────────────────────────────────────

VIZIER_STATE = {'fails': 0}
CATALOGUE_BUDGET_S = 45 * 60          # the whole catalogue stage stops trying after this; the rest is "unchecked"
CATALOGUE_T0 = [None]


def _tsv_rows(txt):
    """Data rows in a VizieR asu-tsv answer: the lines after each table's '----' rule. Rows can start with a
    letter (GCVS 'bet Per', ASAS-SN and ATLAS 'J...'), so a row is not recognised by a leading digit."""
    n, in_rows = 0, False
    for l in txt.splitlines():
        if not l.strip() or l.startswith('#'):
            in_rows = False
        elif set(l.strip()) <= set('-\t '):
            in_rows = True
        elif in_rows:
            n += 1
    return n


def vizier_count(query):
    """Rows VizieR returns for a query, or 'ERR'. A refusal (e.g. 'Too many requests') has no #RESOURCE header
    and must never be read as zero matches. Fails fast: after 3 dead queries in a row, or once the catalogue
    budget is spent, every later query is 'ERR' (= unchecked) instead of hanging the run."""
    if VIZIER_STATE['fails'] >= 3 or (CATALOGUE_T0[0] and time.time() - CATALOGUE_T0[0] > CATALOGUE_BUDGET_S):
        return 'ERR'
    for i in range(3):
        try:
            txt = V.get(f'{VIZIER}?{query}', timeout=(10, 30)).text
            if '#RESOURCE' in txt or '#Table' in txt:
                VIZIER_STATE['fails'] = 0
                return _tsv_rows(txt)
        except Exception:
            pass
        time.sleep(10 * (i + 1))
    VIZIER_STATE['fails'] += 1
    return 'ERR'


def catalogue_check(c):
    ra, de = c['ra'], c['dec']
    res = {}
    try:
        j = get(f'https://vsx.aavso.org/index.php?view=api.list&ra={ra}&dec={de}&radius=0.0083&format=json',
                tries=2, timeout=(10, 30)).json()
        o = (j.get('VSXObjects') or {})
        o = o.get('VSXObject', []) if isinstance(o, dict) else []
        res['VSX'] = len(o)
        if o:
            res['VSX_names'] = [f"{v.get('Name')} ({v.get('VariabilityType')})" for v in o]
    except Exception:
        res['VSX'] = 'ERR'
    pos = f"{ra:.6f}{'+' if de >= 0 else ''}{de:.6f}"
    for name, src in CATS.items():
        res[name] = vizier_count(f'-source={urllib.parse.quote(src)}&-c={urllib.parse.quote(pos)}&-c.rs=15')
    # Exact TIC lookup as well: a high-proper-motion star can sit outside a small cone.
    res['TESS EB catalogue (TIC)'] = vizier_count(f"-source=J/ApJS/258/16/tess-ebs&TIC={c['tic']:010d}")
    # Kostov 2025 ML list holds IDs only (no period, not vetted): recorded, but it does not make a star "known".
    c['kostov_ml_list'] = vizier_count(f'-source=J/ApJS/279/50/table2&-c={urllib.parse.quote(pos)}&-c.rs=10')
    try:
        toi = get(f"https://exofop.ipac.caltech.edu/tess/target.php?id={c['tic']}&json", tries=2, timeout=(10, 30)).json()
        res['TOI'] = len(toi.get('tois') or []) + len(toi.get('ctois') or [])
    except Exception:
        res['TOI'] = 'ERR'
    c['catalogues'] = res
    known = any(isinstance(v, int) and v > 0 for k, v in res.items())
    # A catalogue that failed to answer means "unchecked", never "not listed".
    c['catalogue_verdict'] = 'listed' if known else ('unchecked' if 'ERR' in res.values() else 'not_listed')
    return c


# ── 4. Pixel check ──────────────────────────────────────────────────────────

def gaia_neighbours(ra, de, radius=0.035):
    q = {'service': 'Mast.Catalogs.GaiaDR3.Cone', 'params': {'ra': ra, 'dec': de, 'radius': radius},
         'format': 'json', 'pagesize': 200}
    r = S.post('https://mast.stsci.edu/api/v0/invoke', data={'request': json.dumps(q)}, timeout=90)
    g = [x for x in r.json()['data'] if x.get('phot_g_mean_mag')]
    return sorted(g, key=lambda x: x['phot_g_mean_mag'])[:10]


def pixel_check(c, tp_url, fig_path):
    """Fold every pixel on the eclipse period and measure the in-eclipse flux drop per pixel."""
    from astropy.wcs import WCS
    raw = get(tp_url, timeout=300).content
    with tempfile.NamedTemporaryFile(suffix='.fits') as tf:
        tf.write(raw); tf.flush()
        with fits.open(tf.name) as h:
            d = h[1].data
            t, F, q = np.array(d['TIME'], float), d['FLUX'].astype(float), d['QUALITY']
            ap = (h[2].data & 2) > 0
            w = WCS(h[2].header)
    ok = np.isfinite(t) & (q == 0) & np.all(np.isfinite(F.reshape(len(F), -1)), axis=1)
    t, F = t[ok], F[ok]
    dt = np.abs((((t - c['t0']) / c['P'] + 0.5) % 1 - 0.5) * c['P'])     # days from mid-eclipse
    inn = dt < 0.025
    out = (dt > 0.1) & (dt < min(0.4, 0.2 * c['P']))
    if inn.sum() < 5 or out.sum() < 20:
        c['pixel'] = {'verdict': 'unchecked', 'why': 'too few in-eclipse frames'}
        return c
    D = np.median(F[out], 0) - np.median(F[inn], 0)                 # flux lost in eclipse, per pixel
    O = np.median(F, 0)
    g = gaia_neighbours(c['ra'], c['dec'])
    stars = []
    for s in g:
        x, y = w.all_world2pix([[s['ra'], s['dec']]], 0)[0]
        xi, yi = int(round(x)), int(round(y))
        if 0 <= yi < D.shape[0] and 0 <= xi < D.shape[1]:
            sep = 3600 * np.hypot((s['ra'] - c['ra']) * np.cos(np.radians(c['dec'])), s['dec'] - c['dec'])
            stars.append(dict(G=round(s['phot_g_mean_mag'], 2), sep=round(float(sep), 1), x=x, y=y,
                              dip=float(D[yi, xi]), gaia=str(s.get('source_id') or s.get('designation', ''))))
    # The TIC position is for epoch 2000; a nearby star can have moved several arcsec since, so take the
    # closest Gaia star within 10 arcsec as the target and measure neighbours from it.
    near = sorted((s for s in stars if s['sep'] < 10), key=lambda s: s['sep'])
    tgt = near[:1]
    if tgt:
        t0s = tgt[0]
        for s in stars:
            s['dt'] = np.hypot(s['x'] - t0s['x'], s['y'] - t0s['y'])
            s['is_target'] = s is t0s
    others = [s for s in stars if tgt and s['dt'] >= 1.0]            # at least one TESS pixel away
    if not tgt:
        verdict = 'unchecked'
    elif not others or tgt[0]['dip'] > 1.5 * max(s['dip'] for s in others):
        verdict = 'on_target'
    else:
        verdict = 'off_target'
    c['pixel'] = {'verdict': verdict, 'target_dip': round(tgt[0]['dip'], 1) if tgt else None,
                  'max_neighbour_dip': round(max((s['dip'] for s in others), default=0), 1)}
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.6))
    for a, img, ttl in ((ax[0], O, 'Brightness'), (ax[1], D, 'Where the eclipse is')):
        im = a.imshow(img, origin='lower', cmap='viridis'); plt.colorbar(im, ax=a, fraction=0.046)
        a.contour(ap, levels=[0.5], colors='w', linewidths=1)
        for s in stars:
            col = 'red' if s.get('is_target') else 'orange'
            a.plot(s['x'], s['y'], 'x', color=col, ms=9, mew=2)
            if a is ax[1]:
                a.annotate(f"G{s['G']:.1f}", (s['x'], s['y']), color=col, fontsize=7)
        a.set_title(ttl)
    fig.suptitle(f"TIC {c['tic']} pixel check, Sector {c['sector']} (red x = target)  ·  NASA TESS / MAST", fontsize=9)
    fig.tight_layout(); fig.savefig(fig_path, dpi=90); plt.close(fig)
    return c


# ── 5. Light-curve figure ───────────────────────────────────────────────────

def lc_figure(c, path):
    t, f, _ = load_lc(c['lc_url'])
    ph = ((t - c['t0']) / c['P'] + 0.25) % 1 - 0.25
    fig, ax = plt.subplots(1, 2, figsize=(12, 3.8), gridspec_kw={'width_ratios': [1.6, 1]})
    ax[0].plot(t, f, ',k'); ax[0].set_xlabel('Time (BTJD)'); ax[0].set_ylabel('Relative brightness')
    ax[0].set_title(f"TIC {c['tic']} · TESS Sector {c['sector']} · T = {c['tmag']:.1f} · Teff ≈ {c['teff']:.0f} K", fontsize=9)
    ax[1].plot(ph, f, ',k'); ax[1].set_xlabel(f"Phase (P = {c['P']:.5f} d)")
    ax[1].set_title(f"Eclipse {c['depth'] * 100:.0f}% deep · secondary {c['secondary'] * 100:.0f}% at phase {c['secondary_phase']}", fontsize=9)
    fig.text(0.99, 0.01, 'Data: NASA TESS (SPOC) via MAST · BK357 CosmosDesk robots', ha='right', fontsize=7, color='0.4')
    fig.tight_layout(); fig.savefig(path, dpi=90); plt.close(fig)


# ── Main ────────────────────────────────────────────────────────────────────

def run(sector, max_stars):
    db = json.load(open(DATA))
    known = {f['tic'] for f in db['finds']}
    log(f'Sector {sector}: listing light curves')
    lc_urls = sector_urls(sector, 'lc')
    stars = cool_dwarfs(lc_urls, max_stars)
    log(f'  {len(lc_urls)} light curves, {len(stars)} cool dwarfs selected')
    hits = []
    with cf.ThreadPoolExecutor(8) as ex:
        futs = [ex.submit(find_eclipses, tic, info, lc_urls[tic], sector) for tic, info in stars.items()]
        for n, fu in enumerate(cf.as_completed(futs)):
            r = fu.result()
            if r:
                hits.append(r)
            if n % 250 == 249:
                log(f'  light curves searched: {n + 1}/{len(futs)}, eclipse hits {len(hits)}')
    hits = [h for h in hits if h['tic'] not in known]
    log(f'  {len(hits)} new eclipse hits; checking catalogues')
    CATALOGUE_T0[0] = time.time()
    for h in hits:                                     # one at a time: VizieR rate-limits parallel queries
        catalogue_check(h)
        log(f"  TIC {h['tic']}: P={h['P']:.4f} d depth {h['depth'] * 100:.0f}% catalogues: {h['catalogue_verdict']}")
    unchecked = [h['tic'] for h in hits if h['catalogue_verdict'] == 'unchecked']
    fresh = [h for h in hits if h['catalogue_verdict'] == 'not_listed']
    log(f'  {len(fresh)} not in any catalogue checked; pixel checks')
    tp_urls = sector_urls(sector, 'tp') if fresh else {}
    os.makedirs(FIGS, exist_ok=True)
    added = 0
    for c in fresh:
        if c['tic'] not in tp_urls:
            continue
        pix = os.path.join(FIGS, f"TIC{c['tic']}_S{sector}_pixel_check.png")
        try:
            pixel_check(c, tp_urls[c['tic']], pix)
        except Exception as e:
            log(f"  pixel check failed for TIC {c['tic']}: {type(e).__name__}")
            continue
        log(f"  TIC {c['tic']}: P={c['P']:.4f} d depth {c['depth'] * 100:.0f}% pixel={c['pixel']['verdict']}")
        if c['pixel']['verdict'] != 'on_target':
            continue
        lcf = os.path.join(FIGS, f"TIC{c['tic']}_S{sector}_eclipses.png")
        lc_figure(c, lcf)
        db['finds'].append({
            'tic': c['tic'], 'name': f"TIC {c['tic']}", 'other_ids': [],
            'kind': 'Eclipsing binary candidate',
            'ra': round(c['ra'], 5), 'dec': round(c['dec'], 5), 'tmag': round(c['tmag'], 2), 'distance_pc': None,
            'period_d': round(c['P'], 5), 'depth_pct': round(c['depth'] * 100, 1),
            # time of a primary minimum, needed for a VSX submission (TESS BTJD = BJD_TDB − 2457000)
            'epoch_bjd': round(c['t0'] + 2457000.0, 5),
            'secondary_pct': round(c['secondary'] * 100, 1), 'secondary_phase': c['secondary_phase'],
            'sectors': [sector],
            'summary': (f"Repeated {c['depth'] * 100:.0f}%-deep eclipses every {c['P']:.3f} days in TESS Sector {sector}. "
                        'Found automatically; not yet looked at by a person.'),
            'pixel_check': (f"Robot pixel check: dip on the target pixel ({c['pixel']['target_dip']} e/s) "
                            f"vs at most {c['pixel']['max_neighbour_dip']} e/s on neighbours."),
            'catalogues': ('Robot check: not in VSX, ' + ', '.join(CATS) + ' or the TOI list. SIMBAD not checked.'
                           + (' Its position is in the Kostov et al. 2025 ML target list (ID only).' if c.get('kostov_ml_list') else '')),
            'catalogue_detail': c['catalogues'],
            'status': 'robot_candidate', 'status_note': 'Needs a human check (other sectors, SIMBAD, period).',
            'found_by': 'BK357 CosmosDesk robots',
            'found_utc': datetime.now(timezone.utc).strftime('%Y-%m-%d'),
            'images': [f'/static/tess/{os.path.basename(lcf)}', f'/static/tess/{os.path.basename(pix)}'],
        })
        added += 1
    db.setdefault('runs', []).append({
        'sector': sector, 'utc': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M'),
        'light_curves': len(lc_urls), 'stars_searched': len(stars), 'eclipse_hits': len(hits),
        'not_in_catalogues': len(fresh), 'added': added,
        # Hits whose catalogue check could not finish: kept so a person can check them by hand.
        'unchecked': [{'tic': h['tic'], 'period_d': round(h['P'], 5), 'depth_pct': round(h['depth'] * 100, 1)}
                      for h in hits if h['tic'] in unchecked]})
    db['runs'] = db['runs'][-24:]
    db['updated_utc'] = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    json.dump(db, open(DATA, 'w'), indent=2, ensure_ascii=False)
    log(f'Done: {added} robot candidates added; {len(unchecked)} hits left unchecked (catalogues did not answer)')
    return added


def latest_sector():
    """Newest sector whose 2-min light-curve download script exists on MAST."""
    s = 100
    while True:
        r = S.head(SCRIPT.format(s=s + 1, kind='lc'), timeout=30)
        if r.status_code != 200:
            return s
        s += 1


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sector', type=int, default=0, help='TESS sector (0 = newest on MAST)')
    ap.add_argument('--max-stars', type=int, default=3000)
    a = ap.parse_args()
    sector = a.sector
    if not sector:
        sector = latest_sector()
        done = {r['sector'] for r in json.load(open(DATA)).get('runs', [])}
        if sector in done:
            log(f'Sector {sector} (newest on MAST) was already searched; nothing new to do.')
            sys.exit(0)
    run(sector, a.max_stars)
