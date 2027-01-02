"""
BK357 Sky Scanner — live triage of the transient sky.

Sources (all real, queried live):
  • ZTF alert stream via the ALeRCE broker (api.alerce.online). The Zwicky Transient Facility
    images the northern sky every ~2 nights with the 48-inch Samuel Oschin telescope at Palomar.
    ALeRCE runs machine-learning classifiers on every alert (Förster et al. 2021, AJ 161, 242;
    Carrasco-Davis et al. 2021; Sánchez-Sáez et al. 2021).
  • AAVSO VSX (Variable Star Index, Watson et al. 2006), via the CDS VizieR mirror at CfA
    (catalogue B/vsx). Used to reject "new" sources that are known variable stars.
  • TNS — the IAU Transient Name Server (wis-tns.org), the official registry of new transients.
    TNS requires automated clients to identify with a registered user or bot marker, so this
    module only queries TNS when TNS_ID / TNS_NAME (and TNS_TYPE) are configured.

The "BK357 score" is a transparent ranking heuristic, not a probability of anything. Every
classification shown is a machine classification until confirmed by spectroscopy.
"""

import csv
import io
import json
import math
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import requests

ALERCE = 'https://api.alerce.online/ztf/v1'
STAMP = 'https://avro.alerce.online/get_stamp'
VSX_CONE = 'https://vizier.cfa.harvard.edu/viz-bin/asu-tsv'
TNS_SEARCH = 'https://www.wis-tns.org/search'
UA = 'CosmosDesk-BK357/1.0 (sky scanner)'
CACHE_TTL = 30 * 60

# A full scan makes ~80 calls to ALeRCE and VizieR and takes 25-35 s, too slow for a page load.
# GitHub Actions (.github/workflows/sky-snapshot.yml) runs the same scan every hour and saves it on the
# `sky-data` branch. The web endpoint serves that saved scan, labelled with the time it was made,
# and only scans live itself when the saved one is missing or older than SNAPSHOT_MAX_AGE.
SNAPSHOT_URL = os.getenv('SKY_SNAPSHOT_URL', 'https://raw.githubusercontent.com/basselkanso2412-source/'
                                             'cosmosdesk/sky-data/sky_scan.json')
SNAPSHOT_MAX_AGE = 3 * 3600          # hourly job: allows two missed runs before falling back to a live scan
SNAPSHOT_RECHECK = 5 * 60            # look for a newer saved scan this often

# What the robots look for. Rarity reflects how few are found per year and how much each one teaches.
HUNTS = [
    dict(key='young_sn', label='Newborn supernova candidates', classifier='stamp_classifier', cls='SN',
         prob=0.6, days=7, min_ndet=2, limit=14, rarity=1,
         why='A star that exploded within the last week. Early spectra reveal the progenitor star.'),
    dict(key='tde', label='Star torn apart by a black hole (TDE)', classifier='lc_classifier_BHRF_forced_phot_transient',
         cls='TDE', prob=0.5, days=60, min_ndet=3, limit=6, rarity=3,
         why='Tidal disruption events: a supermassive black hole shreds a passing star. Only ~tens are found per year.'),
    dict(key='slsn', label='Superluminous supernova', classifier='lc_classifier_BHRF_forced_phot_transient',
         cls='SLSN', prob=0.5, days=90, min_ndet=3, limit=6, rarity=3,
         why='10–100× brighter than normal supernovae; possibly powered by magnetars or pair-instability.'),
    dict(key='nova', label='Nova / cataclysmic variable', classifier='lc_classifier_BHRF_forced_phot_stochastic',
         cls='CV/Nova', prob=0.6, days=30, min_ndet=3, limit=6, rarity=1,
         why='A white dwarf erupting as it steals gas from a companion. Bright ones are observable with small telescopes.'),
    dict(key='microlens', label='Gravitational microlensing', classifier='lc_classifier_BHRF_forced_phot_stochastic',
         cls='Microlensing', prob=0.5, days=60, min_ndet=3, limit=4, rarity=2,
         why='Einstein\'s gravity bending light: an unseen foreground object magnifies a background star. '
             'Can reveal free-floating planets and isolated black holes.'),
]


def _mjd_now():
    return time.time() / 86400 + 40587


def _get(url, params=None, timeout=20, **kw):
    r = requests.get(url, params=params, timeout=timeout, headers={'User-Agent': UA, **kw.pop('headers', {})}, **kw)
    r.raise_for_status()
    return r


# ── ALeRCE / ZTF ────────────────────────────────────────────────────────────

def alerce_hunt(h, now):
    params = [('classifier', h['classifier']), ('class', h['cls']), ('probability', h['prob']),
              ('firstmjd', now - h['days']), ('firstmjd', now + 1),
              ('ndet', h['min_ndet']), ('ndet', 100000),
              ('order_by', 'probability'), ('order_mode', 'DESC'), ('page_size', h['limit'])]
    for attempt in range(2):                      # ALeRCE can be slow under load: one retry
        try:
            items = _get(ALERCE + '/objects/', params=params, timeout=45).json().get('items', [])
            break
        except requests.RequestException:
            if attempt:
                raise
            time.sleep(3)
    return [dict(oid=it['oid'], hunt=h['key'], cls=it['class'], classifier=it['classifier'],
                 prob=round(it['probability'], 3), ndet=it['ndet'], firstmjd=it['firstmjd'],
                 lastmjd=it['lastmjd'], ra=it['meanra'], dec=it['meandec']) for it in items]


def alerce_details(obj):
    """Brightness history + the stamp IDs of the first and latest detections."""
    dets = _get(f"{ALERCE}/objects/{obj['oid']}/detections").json()
    dets = [d for d in dets if d.get('magpsf') is not None]
    dets.sort(key=lambda d: d['mjd'])
    if not dets:
        return obj
    peak = min(dets, key=lambda d: d['magpsf'])
    last = dets[-1]
    band = {1: 'g', 2: 'r', 3: 'i'}
    obj['peak_mag'], obj['peak_band'] = round(peak['magpsf'], 2), band.get(peak['fid'], '?')
    obj['last_mag'], obj['last_band'] = round(last['magpsf'], 2), band.get(last['fid'], '?')
    # Rising or fading? compare the last two detections in the same band
    same = [d for d in dets if d['fid'] == last['fid']]
    if len(same) >= 2 and same[-1]['mjd'] - same[-2]['mjd'] > 0.5:
        rate = (same[-1]['magpsf'] - same[-2]['magpsf']) / (same[-1]['mjd'] - same[-2]['mjd'])
        obj['trend_mag_per_day'] = round(rate, 3)      # negative = brightening
    obj['lightcurve'] = [[round(d['mjd'], 4), round(d['magpsf'], 3), round(d.get('sigmapsf') or 0, 3),
                          band.get(d['fid'], '?')] for d in dets[-60:]]
    with_stamp = [d for d in dets if d.get('has_stamp')]
    if with_stamp:
        c = with_stamp[-1]['candid']
        obj['stamps'] = {t: f'{STAMP}?oid={obj["oid"]}&candid={c}&type={t}&format=png'
                         for t in ('science', 'template', 'difference')}
        obj['stamp_mjd'] = round(with_stamp[-1]['mjd'], 4)
    return obj


# ── VSX vetting ─────────────────────────────────────────────────────────────

def vsx_match(obj, radius_arcsec=5):
    try:
        txt = _get(VSX_CONE, params={'-source': 'B/vsx/vsx', '-c': f"{obj['ra']} {obj['dec']}",
                                     '-c.rs': radius_arcsec, '-out': 'Name,Type,max,min,Period',
                                     '-out.add': '_r', '-sort': '_r'}).text
    except Exception as e:
        obj['vsx'] = {'checked': False, 'error': type(e).__name__}
        return obj
    rows = [ln.split('\t') for ln in txt.splitlines()
            if ln and not ln.startswith('#') and not ln.startswith('-') and '\t' in ln]
    data = [r for r in rows[2:] if len(r) >= 6] if len(rows) > 2 else []   # skip header + units lines
    if data:
        r = [x.strip() for x in data[0]]
        obj['vsx'] = {'checked': True, 'match': True, 'sep_arcsec': float(r[0]), 'name': r[1], 'type': r[2],
                      'max': r[3], 'min': r[4], 'period_d': r[5] or None}
    else:
        obj['vsx'] = {'checked': True, 'match': False}
    return obj


# ── TNS ─────────────────────────────────────────────────────────────────────

def tns_marker():
    tid, name = os.getenv('TNS_ID'), os.getenv('TNS_NAME')
    if not (tid and name):
        return None
    return 'tns_marker' + json.dumps({'tns_id': int(tid), 'type': os.getenv('TNS_TYPE', 'bot'), 'name': name})


def tns_recent(days=120):
    marker = tns_marker()
    if not marker:
        return None
    r = requests.get(TNS_SEARCH, params={'discovered_period_value': days, 'discovered_period_units': 'days',
                                         'format': 'csv', 'num_page': 1000},
                     headers={'User-Agent': marker}, timeout=30)
    r.raise_for_status()
    rows = list(csv.DictReader(io.StringIO(r.text)))
    out = []
    for x in rows:
        try:
            ra, dec = _sexa(x['RA'], 15), _sexa(x['DEC'], 1)
        except Exception:
            continue
        out.append({'name': x.get('Name'), 'type': x.get('Obj. Type') or None, 'redshift': x.get('Redshift') or None,
                    'host': x.get('Host Name') or None, 'disc_date': x.get('Discovery Date (UT)'),
                    'disc_mag': x.get('Discovery Mag/Flux'), 'reporters': x.get('Reporting Group/s'),
                    'ra': ra, 'dec': dec})
    return out


def _sexa(s, scale):
    s = s.strip()
    if re.fullmatch(r'[-+]?\d+(\.\d+)?', s):
        return float(s)
    sign = -1 if s.startswith('-') else 1
    p = [abs(float(v)) for v in s.replace('+', '').replace('-', '').split(':')]
    return sign * (p[0] + p[1] / 60 + p[2] / 3600) * scale


def _sep_arcsec(a, b):
    d1, d2 = math.radians(a['dec']), math.radians(b['dec'])
    dra = math.radians(a['ra'] - b['ra'])
    c = math.sin(d1) * math.sin(d2) + math.cos(d1) * math.cos(d2) * math.cos(dra)
    return math.degrees(math.acos(max(-1, min(1, c)))) * 3600


# ── Asteroid filter ─────────────────────────────────────────────────────────

def flag_moving(obj, now):
    """ZTF re-images each field every 1-3 nights. A real transient keeps being detected at the same spot;
    an asteroid is detected a few times in one night and then has moved on. ALeRCE's API does not return
    the solar-system match fields, so use the detection history instead."""
    span = obj['lastmjd'] - obj['firstmjd']
    if obj.get('ndet', 0) >= 1 and span < 0.3:
        quiet = now - obj['lastmjd']
        if quiet > 2:
            obj['moving'] = (f"all {obj['ndet']} detections within {span * 24:.1f} h on one night, "
                             f"none in the {quiet:.0f} days since")
        else:
            obj['one_night'] = True


# ── Scoring ─────────────────────────────────────────────────────────────────

def score(obj, hunt, now):
    s, why = hunt['rarity'], [f'class rarity +{hunt["rarity"]}']
    age = now - obj['firstmjd']
    obj['age_days'] = round(age, 2)
    if age <= 3:
        s += 2; why.append('first seen ≤ 3 days ago +2')
    elif age <= 7:
        s += 1; why.append('first seen ≤ 7 days ago +1')
    pk = obj.get('peak_mag')
    if pk is not None and pk <= 16:
        s += 2; why.append('bright (≤ 16 mag: amateur telescopes can follow it) +2')
    elif pk is not None and pk <= 18:
        s += 1; why.append('fairly bright (≤ 18 mag) +1')
    if (obj.get('trend_mag_per_day') or 0) < -0.05:
        s += 1; why.append('still brightening +1')
    if obj.get('vsx', {}).get('match'):
        s -= 3; why.append('coincides with a known VSX variable −3')
    if obj.get('moving'):
        s -= 4; why.append('likely asteroid (all detections on one night, nothing since) −4')
    elif obj.get('one_night'):
        why.append('seen on one night only so far: could still be an asteroid')
    tns = obj.get('tns')
    if tns is not None:
        if tns.get('match') is False:
            s += 1; why.append('not yet in the IAU Transient Name Server +1')
        elif tns.get('type'):
            why.append(f'already classified on TNS as {tns["type"]}')
    if obj.get('tns_class'):
        why.append('TNS classification replaces the machine-learning guess')
    obj['score'] = round(max(s, 0) * (0.5 + obj['prob'] / 2), 2)   # weight by classifier confidence
    obj['score_why'] = why
    return obj


# ── Main scan (cached) ──────────────────────────────────────────────────────

_cache = {'t': 0.0, 'data': None}
_lock = threading.Lock()


def run_scan(budget_s=50):
    t_start = time.time()
    now = _mjd_now()
    hunts = {h['key']: h for h in HUNTS}
    errors = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(alerce_hunt, h, now): h['key'] for h in HUNTS}
        objs, seen = [], set()
        for f, k in futs.items():
            try:
                for o in f.result():
                    if o['oid'] not in seen:
                        seen.add(o['oid']); objs.append(o)
            except Exception as e:
                errors.append(f'ALeRCE {k}: {type(e).__name__}')
        tns_future = ex.submit(tns_recent)
    # Per-object work (detections + VSX) under a hard time budget, so the web function never times out.
    # Objects not finished in time are still listed, flagged as pending, and completed on the next refresh.
    deadline = t_start + budget_s
    ex2 = ThreadPoolExecutor(max_workers=8)          # be polite: these public services queue requests anyway
    futs2 = [ex2.submit(lambda o=o: _safe(vsx_match, _safe(alerce_details, o))) for o in objs]
    done_objs = []
    for o, f in zip(objs, futs2):
        try:
            done_objs.append(f.result(timeout=max(0.1, deadline - time.time())))
        except Exception:
            o['pending'] = True
            o.setdefault('warnings', []).append('details pending (time budget reached)')
            done_objs.append(o)
    ex2.shutdown(wait=False, cancel_futures=True)
    objs = done_objs
    if any(o.get('pending') for o in objs):
        errors.append(f'{sum(1 for o in objs if o.get("pending"))} objects pending details')
    if True:
        try:
            tns = tns_future.result()
        except Exception as e:
            tns = None
            errors.append(f'TNS: {type(e).__name__}')

    for o in objs:
        if tns is not None:
            near = [(t, _sep_arcsec(o, t)) for t in tns]
            near = [(t, d) for t, d in near if d <= 3]
            if near:
                t, d = min(near, key=lambda x: x[1])
                o['tns'] = {'match': True, 'sep_arcsec': round(d, 2), **{k: t[k] for k in
                            ('name', 'type', 'redshift', 'host', 'disc_date', 'disc_mag', 'reporters')}}
            else:
                o['tns'] = {'match': False}
        flag_moving(o, now)
        if (o.get('tns') or {}).get('type'):
            o['tns_class'] = o['tns']['type']
        score(o, hunts[o['hunt']], now)
        o['hunt_label'] = hunts[o['hunt']]['label']
        o['hunt_why'] = hunts[o['hunt']]['why']
        o['alerce_url'] = f'https://alerce.online/object/{o["oid"]}'
        o['tns_search_url'] = (f'https://www.wis-tns.org/search?ra={o["ra"]:.5f}&decl={o["dec"]:.5f}'
                               '&radius=5&coords_unit=arcsec')

    objs.sort(key=lambda o: o['score'], reverse=True)
    made = datetime.now(timezone.utc)
    return {
        'generated_utc': made.strftime('%Y-%m-%d %H:%M UTC'),
        'generated_iso': made.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'scan_seconds': round(time.time() - t_start, 1),
        'mjd': round(now, 4),
        'tns_connected': tns is not None,
        'tns_count': len(tns) if tns is not None else None,
        'hunts': [{k: h[k] for k in ('key', 'label', 'why', 'cls', 'classifier', 'prob', 'days')} for h in HUNTS],
        'objects': objs,
        'errors': errors,
    }


def _safe(fn, o):
    try:
        return fn(o)
    except Exception as e:
        o.setdefault('warnings', []).append(f'{fn.__name__}: {type(e).__name__}')
        return o


def load_snapshot():
    """The scan saved by the hourly GitHub Actions job, or None if missing, unreadable or too old."""
    try:
        d = _get(SNAPSHOT_URL, timeout=6).json()
        made = datetime.fromisoformat(d['generated_iso'].replace('Z', '+00:00'))
    except Exception:
        return None
    if not d.get('objects') or (datetime.now(timezone.utc) - made).total_seconds() > SNAPSHOT_MAX_AGE:
        return None
    d['source'] = 'snapshot'
    return d


def _live_scan():
    data = run_scan()
    data['source'] = 'live'
    return data


def get_sky_scan():
    """Fastest honest answer: a fresh in-memory scan, else the hourly saved scan, else a live scan.
    Every answer carries generated_iso (when the scan was made) and source ('snapshot' or 'live')."""
    if _cache['data'] and time.time() - _cache['t'] < CACHE_TTL:
        return _cache['data']
    with _lock:
        if _cache['data'] and time.time() - _cache['t'] < CACHE_TTL:
            return _cache['data']
        snap = load_snapshot()
        if snap:
            # hold it briefly, then look again for the next hourly scan
            _cache.update(t=time.time() - CACHE_TTL + SNAPSHOT_RECHECK, data=snap)
            return snap
        data = _live_scan()
        prev = _cache['data']
        partial = bool(data['errors'])
        if prev and partial and len(prev['objects']) > len(data['objects']):
            # keep the more complete earlier scan, but retry soon
            _cache['t'] = time.time() - CACHE_TTL + 300
            return prev
        # a partial scan is only trusted for 5 minutes
        _cache.update(t=time.time() - (CACHE_TTL - 300 if partial else 0), data=data)
    return _cache['data']


# ── "What is this?" — click anywhere on the sky window ──────────────────────

GAIA_TAP = 'https://gea.esac.esa.int/tap-server/tap/sync'
SIMBAD_TAP = 'https://simbad.cds.unistra.fr/simbad/sim-tap/sync'


def what_is(ra, dec, radius_arcsec=10):
    """Identify the object nearest a clicked position, from real catalogues."""
    r_deg = radius_arcsec / 3600
    out = {'ra': ra, 'dec': dec, 'radius_arcsec': radius_arcsec, 'sources': {}}

    def gaia():
        q = (f"SELECT TOP 1 source_id, ra, dec, phot_g_mean_mag, bp_rp, parallax, parallax_error, teff_gspphot, "
             f"radial_velocity, DISTANCE(POINT('ICRS',ra,dec), POINT('ICRS',{ra},{dec}))*3600 AS sep "
             f"FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra},{dec},{r_deg})) "
             f"ORDER BY sep ASC")
        t = requests.get(GAIA_TAP, params={'REQUEST': 'doQuery', 'LANG': 'ADQL', 'FORMAT': 'csv', 'QUERY': q},
                         timeout=20, headers={'User-Agent': UA}).text
        rows = list(csv.DictReader(io.StringIO(t)))
        if not rows:
            return {'found': False}
        g = rows[0]
        f = lambda k: float(g[k]) if g.get(k) not in (None, '') else None
        plx, plx_e = f('parallax'), f('parallax_error')
        dist = None
        if plx and plx > 0 and plx_e and plx / plx_e > 5:          # only quote distances that are well measured
            dist = {'pc': round(1000 / plx, 1), 'ly': round(3261.56 / plx, 1)}
        return {'found': True, 'id': 'Gaia DR3 ' + g['source_id'], 'sep_arcsec': round(f('sep'), 2),
                'G_mag': f('phot_g_mean_mag'), 'bp_rp': f('bp_rp'), 'teff_K': f('teff_gspphot'),
                'parallax_mas': plx, 'distance': dist, 'rv_kms': f('radial_velocity'),
                'note': None if dist else 'no reliable distance (parallax too small or uncertain): likely far away'}

    def simbad():
        q = (f"SELECT TOP 1 main_id, otype_txt, sp_type, DISTANCE(POINT('ICRS',ra,dec), POINT('ICRS',{ra},{dec}))*3600 AS sep "
             f"FROM basic WHERE CONTAINS(POINT('ICRS',ra,dec), CIRCLE('ICRS',{ra},{dec},{r_deg}))=1 ORDER BY sep")
        r = requests.get(SIMBAD_TAP, params={'REQUEST': 'doQuery', 'LANG': 'ADQL', 'FORMAT': 'json', 'QUERY': q},
                         timeout=15, headers={'User-Agent': UA})
        r.raise_for_status()
        d = r.json().get('data') or []
        if not d:
            return {'found': False}
        return {'found': True, 'name': d[0][0], 'type': d[0][1], 'sp_type': d[0][2], 'sep_arcsec': round(d[0][3], 2)}

    def vsx():
        o = {'ra': ra, 'dec': dec}
        vsx_match(o, radius_arcsec=radius_arcsec)
        return o['vsx']

    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {k: ex.submit(fn) for k, fn in (('gaia', gaia), ('simbad', simbad), ('vsx', vsx))}
        for k, fu in futs.items():
            try:
                out['sources'][k] = fu.result(timeout=25)
            except Exception as e:
                out['sources'][k] = {'error': f'{type(e).__name__}: service unavailable'}
    return out


# ── Live feed: the most recent ZTF detections, any class ────────────────────

_live = {'t': 0.0, 'data': None}


def live_feed(n=25):
    """Newest ZTF alerts processed by ALeRCE (refreshed at most once a minute)."""
    if _live['data'] and time.time() - _live['t'] < 60:
        return _live['data']
    items = _get(ALERCE + '/objects/', params=[('classifier', 'stamp_classifier'), ('order_by', 'lastmjd'),
                                                ('order_mode', 'DESC'), ('page_size', 80)], timeout=30).json().get('items', [])
    seen, out = set(), []
    for it in items:                                   # one row per object (ALeRCE lists each classifier version)
        if it['oid'] in seen:
            continue
        seen.add(it['oid'])
        out.append({'oid': it['oid'], 'cls': it['class'], 'prob': round(it['probability'], 2), 'ndet': it['ndet'],
                    'firstmjd': it['firstmjd'], 'lastmjd': it['lastmjd'], 'ra': it['meanra'], 'dec': it['meandec'],
                    'alerce_url': f'https://alerce.online/object/{it["oid"]}'})
        if len(out) >= n:
            break
    data = {'fetched_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'mjd_now': round(_mjd_now(), 5),
            'latest_mjd': max((o['lastmjd'] for o in out), default=None), 'alerts': out,
            'source': 'ZTF alert stream via ALeRCE (stamp classifier)'}
    _live.update(t=time.time(), data=data)
    return data
