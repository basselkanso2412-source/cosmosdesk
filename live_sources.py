"""
BK357 live sources: real feeds that keep the Sky Scanner live 24/7, not only during the Palomar night.

  TESS      NASA TESS: current sector (pointing.json) + TOIs released in the last 60 days (NASA Exoplanet Archive)
  GCN       NASA General Coordinates Network circulars: gamma-ray bursts (Swift, Fermi), neutrinos, X-ray
            transients. Space observatories, so day and night.
  LVK       LIGO-Virgo-KAGRA gravitational-wave candidates from GraceDB (Production category only:
            mock/test "MS…" events are excluded)
  SUN       NOAA SWPC GOES X-ray flux and solar flares (our own star, always observable from orbit)
  NEO       NASA JPL Scout (new, unconfirmed near-Earth object candidates) + CNEOS close approaches

Every source is fetched independently with its own timeout; a failing source is reported, never faked.
"""

import json
import math
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta

import requests

UA = {'User-Agent': 'CosmosDesk-BK357/1.0 (live sky)'}
ROOT = os.path.dirname(os.path.abspath(__file__))
TTL = 120
_cache = {'t': 0.0, 'data': None}
_lock = threading.Lock()


def _get(url, timeout=20, **kw):
    r = requests.get(url, timeout=timeout, headers=UA, **kw)
    r.raise_for_status()
    return r


def _iso(dt):
    return dt.strftime('%Y-%m-%dT%H:%M:%SZ')


# ── TESS ────────────────────────────────────────────────────────────────────

def tess():
    now = datetime.now(timezone.utc)
    p = json.load(open(os.path.join(ROOT, 'static', 'tess', 'pointing.json')))
    cur = None
    for s in p['sectors']:
        a = datetime.fromisoformat(s['start_utc']).replace(tzinfo=timezone.utc)
        b = datetime.fromisoformat(s['end_utc']).replace(tzinfo=timezone.utc)
        if a <= now <= b:
            cur = {'sector': s['sector'], 'start_utc': s['start_utc'], 'end_utc': s['end_utc'],
                   'day': (now - a).days + 1, 'days': (b - a).days + 1}
    since = (now - timedelta(days=60)).strftime('%Y-%m-%d')
    q = ("select toi,tid,toi_created,tfopwg_disp,pl_rade,pl_orbper,pl_insol,st_dist,ra,dec from toi "
         f"where toi_created > '{since}'")
    rows = _get('https://exoplanetarchive.ipac.caltech.edu/TAP/sync', params={'query': q, 'format': 'json'}).json()
    rows.sort(key=lambda r: (r['toi_created'], r['toi']), reverse=True)
    items = [{'id': f"TOI-{r['toi']}", 'time_utc': r['toi_created'].replace(' ', 'T') + 'Z', 'ra': r['ra'], 'dec': r['dec'],
              'title': f"TOI-{r['toi']} · {r['tfopwg_disp'] or 'new, awaiting disposition'}",
              'detail': (f"{(r['pl_rade'] or 0):.2f} R⊕ · P {(r['pl_orbper'] or 0):.3f} d · "
                         f"{(r['pl_insol'] or 0):.1f}× Earth's flux · {(r['st_dist'] or 0):.0f} pc"),
              'url': f"https://exofop.ipac.caltech.edu/tess/target.php?id={r['tid']}"} for r in rows[:12]]
    return {'name': 'TESS', 'observatory': 'NASA TESS (space)', 'mode': 'continuous from orbit',
            'status': f"Sector {cur['sector']} · day {cur['day']} of {cur['days']}" if cur else 'between sectors',
            'note': f'{len(rows)} new TOIs released in the last 60 days. TESS photometry reaches MAST 1–2 months after each sector.',
            'latest_utc': items[0]['time_utc'] if items else None, 'items': items}


# ── GCN (gamma-ray bursts, neutrinos, …) ────────────────────────────────────

POS = re.compile(r'RA,?\s*Dec\.?\s*(?:\(J2000\))?\s*=\s*([0-9]{1,3}\.[0-9]+)\s*,\s*([+-]?[0-9]{1,2}\.[0-9]+)', re.I)


def gcn(n=10):
    html = _get('https://gcn.nasa.gov/circulars').text
    ids = []
    for m in re.findall(r'/circulars/(\d{5,})', html):
        if int(m) not in ids:
            ids.append(int(m))
    ids = sorted(ids, reverse=True)[:n]

    def one(i):
        c = _get(f'https://gcn.nasa.gov/circulars/{i}.json', timeout=15).json()
        m = POS.search(c.get('body') or '')
        return {'id': f"GCN {i}", 'event': c.get('eventId'),
                'time_utc': _iso(datetime.fromtimestamp(c['createdOn'] / 1000, timezone.utc)),
                'title': c.get('subject', ''), 'types': c.get('eventType') or [],
                'ra': float(m.group(1)) if m else None, 'dec': float(m.group(2)) if m else None,
                'url': f'https://gcn.nasa.gov/circulars/{i}'}          # submitter e-mails deliberately not copied

    with ThreadPoolExecutor(max_workers=6) as ex:
        items = [x for x in ex.map(lambda i: _safe1(one, i), ids) if x]
    items.sort(key=lambda x: x['time_utc'], reverse=True)
    return {'name': 'GCN', 'observatory': 'NASA GCN: Swift, Fermi, IceCube, Einstein Probe, …', 'mode': '24/7 (space-based)',
            'status': f"{sum(1 for x in items if 'GRB' in (x['event'] or '') or 'GRB' in x['title'])} GRB circulars in the latest {len(items)}",
            'note': 'Official circulars from the teams that detected each event.',
            'latest_utc': items[0]['time_utc'] if items else None, 'items': items}


def _safe1(fn, x):
    try:
        return fn(x)
    except Exception:
        return None


# ── LIGO-Virgo-KAGRA ────────────────────────────────────────────────────────

def lvk(n=5):
    d = _get('https://gracedb.ligo.org/api/superevents/',
             params={'query': 'category: Production', 'count': n, 'format': 'json'}).json()
    items = []
    for s in d.get('superevents', [])[:n]:
        far = s.get('far')
        once = f"false alarm ~1 per {1 / (far * 3.15576e7):,.0f} yr" if far else ''
        items.append({'id': s['superevent_id'], 'time_utc': s['created'].replace(' UTC', 'Z').replace(' ', 'T'),
                      'title': f"{s['superevent_id']}{' · ' + s['gw_id'] if s.get('gw_id') else ''}",
                      'detail': once, 'url': f"https://gracedb.ligo.org/superevents/{s['superevent_id']}/"})
    latest = items[0]['time_utc'] if items else None
    age = (datetime.now(timezone.utc) - datetime.fromisoformat(latest.replace('Z', '+00:00'))).days if latest else None
    return {'name': 'LVK', 'observatory': 'LIGO · Virgo · KAGRA gravitational-wave detectors', 'mode': '24/7 when observing',
            'status': 'issuing alerts' if age is not None and age < 14 else f'no public alert for {age} days (detectors likely between observing runs)',
            'note': 'Real candidates only: mock/test events are filtered out.', 'latest_utc': latest, 'items': items}


# ── The Sun (NOAA SWPC / GOES) ──────────────────────────────────────────────

def flare_class(flux):
    if not flux or flux <= 0:
        return '?'
    for letter, base in (('X', 1e-4), ('M', 1e-5), ('C', 1e-6), ('B', 1e-7), ('A', 1e-8)):
        if flux >= base:
            return f'{letter}{flux / base:.1f}'
    return 'A0'


def sun():
    xr = _get('https://services.swpc.noaa.gov/json/goes/primary/xrays-6-hour.json').json()
    long = [x for x in xr if x.get('energy') == '0.1-0.8nm' and x.get('flux')]
    cur = long[-1] if long else None
    fl = _get('https://services.swpc.noaa.gov/json/goes/primary/xray-flares-7-day.json').json()
    fl = sorted(fl, key=lambda x: x.get('begin_time') or '', reverse=True)
    items = [{'id': f"flare {f.get('max_class')}", 'time_utc': f.get('max_time') or f.get('begin_time'),
              'title': f"{f.get('max_class')} flare", 'detail': f"began {f.get('begin_time', '')[11:16]} UTC",
              'url': 'https://www.swpc.noaa.gov/products/goes-x-ray-flux'} for f in fl[:8]]
    return {'name': 'SUN', 'observatory': 'NOAA SWPC · GOES X-ray sensors (geostationary orbit)', 'mode': '24/7 from orbit',
            'status': f"X-ray level now {flare_class(cur['flux'])} ({cur['time_tag'][11:16]} UTC)" if cur else 'no data',
            'note': f'{len(fl)} flares in the last 7 days (class B < C < M < X, each 10× stronger).',
            'latest_utc': cur['time_tag'] if cur else None, 'items': items}


# ── Near-Earth objects (JPL Scout + CNEOS) ──────────────────────────────────

def neo():
    sc = _get('https://ssd-api.jpl.nasa.gov/scout.api').json().get('data', [])
    sc = sorted(sc, key=lambda x: x.get('lastRun') or '', reverse=True)
    items = []
    for x in sc[:8]:
        try:
            ra_h = [float(v) for v in (x.get('ra') or '').split(':')] if ':' in (x.get('ra') or '') else None
            ra = (ra_h[0] + ra_h[1] / 60 + ra_h[2] / 3600) * 15 if ra_h else None
            dec = float(x['dec']) if x.get('dec') not in (None, '') else None
        except Exception:
            ra = dec = None
        items.append({'id': x['objectName'], 'time_utc': (x.get('lastRun') or '').replace(' ', 'T') + 'Z',
                      'title': f"{x['objectName']} · NEO score {x.get('neoScore')}%",
                      'detail': f"V {x.get('Vmag')} · {x.get('nObs')} obs over {x.get('arc')} h · unconfirmed",
                      'ra': ra, 'dec': dec, 'url': 'https://cneos.jpl.nasa.gov/scout/'})
    ca = _get('https://ssd-api.jpl.nasa.gov/cad.api', params={'dist-max': '0.02', 'date-min': 'now',
                                                               'date-max': '+30', 'sort': 'date'}).json()
    nxt = None
    if ca.get('data'):
        f = dict(zip(ca['fields'], ca['data'][0]))
        nxt = f"next close approach: {f['des']} on {f['cd']} UTC at {float(f['dist']) * 389.17:.1f} lunar distances"
    return {'name': 'NEO', 'observatory': 'NASA JPL Scout & CNEOS (worldwide asteroid surveys)', 'mode': 'continuous',
            'status': f'{len(sc)} unconfirmed NEO candidates being tracked', 'note': nxt or '',
            'latest_utc': items[0]['time_utc'] if items else None, 'items': items}


# ── All sources ─────────────────────────────────────────────────────────────

SOURCES = {'tess': tess, 'gcn': gcn, 'lvk': lvk, 'sun': sun, 'neo': neo}


def live_all():
    if _cache['data'] and time.time() - _cache['t'] < TTL:
        return _cache['data']
    with _lock:
        if _cache['data'] and time.time() - _cache['t'] < TTL:
            return _cache['data']
        out = {'fetched_utc': _iso(datetime.now(timezone.utc)), 'sources': {}}
        with ThreadPoolExecutor(max_workers=len(SOURCES)) as ex:
            futs = {k: ex.submit(fn) for k, fn in SOURCES.items()}
            for k, f in futs.items():
                try:
                    out['sources'][k] = {**f.result(timeout=40), 'ok': True}
                except Exception as e:
                    prev = (_cache['data'] or {}).get('sources', {}).get(k)
                    out['sources'][k] = ({**prev, 'ok': False, 'stale': True, 'error': type(e).__name__} if prev and prev.get('ok')
                                         else {'name': k.upper(), 'ok': False, 'error': f'{type(e).__name__}: unreachable', 'items': []})
        _cache.update(t=time.time(), data=out)
    return _cache['data']
