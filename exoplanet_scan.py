"""
BK357 robots — live habitability triage of real exoplanet data.

Every number here comes from (a) the NASA Exoplanet Archive, fetched live, or
(b) a published, cited formula. Nothing is invented. Where a value is estimated
rather than measured, the planet carries a caveat saying so.

Data sources
  • Confirmed planets: NASA Exoplanet Archive, Planetary Systems Composite
    Parameters table (pscomppars) — https://exoplanetarchive.ipac.caltech.edu
  • Unconfirmed candidates: TESS Objects of Interest (toi table), TFOPWG
    disposition PC (planet candidate) or APC (ambiguous planet candidate).

Science
  • Habitable zone: Kopparapu et al. 2014, ApJL 787, L29 — stellar-flux limits
    for a 1 Earth-mass planet, polynomial in (Teff − 5780 K), valid 2600–7200 K.
      conservative = runaway greenhouse → maximum greenhouse
      optimistic   = recent Venus       → early Mars
  • Orbit-averaged flux for an eccentric orbit: S = L / (a² √(1−e²)).
  • Size classes: Rogers 2015 (most planets >1.6 R⊕ are not rocky);
    Fulton et al. 2017 radius valley (~1.5–2.0 R⊕).
  • Mass→radius when only a mass is known: Chen & Kipping 2017 ("Forecaster")
    Terran R = 1.008·M^0.279 (M<2.04 M⊕), Neptunian R = 0.808·M^0.589.
  • Earth Similarity Index (radius + stellar-flux form used by the Planetary
    Habitability Laboratory, UPR Arecibo):
      ESI = 1 − √( ½[ ((S−1)/(S+1))² + ((R−1)/(R+1))² ] )
  • Equilibrium temperature, Bond albedo A=0.3, full heat redistribution:
      Teq = 278.6 K · S^¼ · (1−A)^¼   (Earth → 255 K; real surface 288 K
      because of the greenhouse effect).
  • JWST Transmission Spectroscopy Metric: Kempton et al. 2018, PASP 130, 114401.
"""

import csv
import io
import math
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import requests

TAP = 'https://exoplanetarchive.ipac.caltech.edu/TAP/sync'
HEADERS = {'User-Agent': 'CosmosDesk/1.0 (BK357 exoplanet robots)'}
CACHE_TTL = 6 * 3600          # the archive updates weekly; 6 h is plenty fresh
PC_TO_LY = 3.26156

# Kopparapu et al. 2014, Table 1 (1 M⊕): S_eff☉, a, b, c, d
HZ_COEFFS = {
    'recent_venus':    (1.776, 2.136e-4, 2.533e-8, -1.332e-11, -3.097e-15),
    'runaway':         (1.107, 1.332e-4, 1.580e-8, -8.308e-12, -1.931e-15),
    'max_greenhouse':  (0.356, 6.171e-5, 1.698e-9, -3.198e-12, -5.575e-16),
    'early_mars':      (0.320, 5.547e-5, 1.526e-9, -2.874e-12, -5.011e-16),
}
HZ_TEFF_MIN, HZ_TEFF_MAX = 2600.0, 7200.0

DISC_METHODS = {
    'tran': 'Transit', 'rv': 'Radial velocity', 'ima': 'Direct imaging',
    'micro': 'Microlensing', 'ttv': 'Transit timing variations',
    'etv': 'Eclipse timing variations', 'ast': 'Astrometry',
    'pul': 'Pulsar timing', 'obm': 'Orbital brightness modulation',
    'ptv': 'Pulsation timing variations', 'dkin': 'Disk kinematics',
}

CONFIRMED_COLS = (
    'pl_name,hostname,sy_dist,pl_rade,pl_bmasse,pl_bmassprov,pl_orbper,'
    'pl_orbsmax,pl_insol,pl_eqt,pl_orbeccen,st_teff,st_rad,st_mass,st_lum,'
    'st_spectype,st_age,disc_year,disc_method,disc_facility,pl_controv_flag,'
    'ra,dec,sy_pnum,sy_jmag,pl_rade_reflink,tran_flag'
)
TOI_COLS = (
    'toi,tid,tfopwg_disp,pl_rade,pl_orbper,pl_insol,pl_eqt,st_teff,st_rad,'
    'st_logg,st_dist,toi_created,ra,dec,st_tmag'
)


# ── Helpers ─────────────────────────────────────────────────────────────────

def _f(v):
    """Archive CSV value → float or None."""
    if v is None:
        return None
    v = str(v).strip()
    if v == '' or v.lower() == 'null':
        return None
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except ValueError:
        return None


def _tap_csv(query, timeout=60):
    r = requests.get(TAP, params={'query': query, 'format': 'csv'},
                     headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    if r.text.lstrip().startswith('<'):
        raise RuntimeError('Archive returned an error instead of CSV')
    return list(csv.DictReader(io.StringIO(r.text)))


def hz_limits(teff):
    """Stellar-flux limits (S⊕) of the habitable zone for a star of temperature teff."""
    t = min(max(teff, HZ_TEFF_MIN), HZ_TEFF_MAX) - 5780.0
    return {k: s + a * t + b * t**2 + c * t**3 + d * t**4
            for k, (s, a, b, c, d) in HZ_COEFFS.items()}


def hz_zone(s, lim):
    if s > lim['recent_venus']:
        return 'hot'
    if s < lim['early_mars']:
        return 'cold'
    if lim['max_greenhouse'] <= s <= lim['runaway']:
        return 'conservative'
    return 'optimistic'


def radius_from_mass(m):
    """Chen & Kipping 2017 mean relation (R⊕ from M⊕)."""
    if m is None or m <= 0:
        return None
    if m < 2.04:
        return 1.008 * m ** 0.279
    if m < 132:
        return 0.808 * m ** 0.589
    return None  # gas giants: radius nearly flat with mass — don't guess


def mass_from_radius(r):
    """Inverse of the Chen & Kipping relation; only used for the JWST metric."""
    if r is None or r <= 0:
        return None
    if r < 1.008 * 2.04 ** 0.279:
        return (r / 1.008) ** (1 / 0.279)
    return (r / 0.808) ** (1 / 0.589)


def size_class(r):
    if r is None:
        return 'unknown'
    if r < 1.6:
        return 'rocky'
    if r < 2.0:
        return 'transitional'
    if r < 4.0:
        return 'sub-neptune'
    if r < 10.0:
        return 'neptune'
    return 'giant'


def esi(s, r):
    return 1.0 - math.sqrt(0.5 * (((s - 1) / (s + 1)) ** 2 + ((r - 1) / (r + 1)) ** 2))


def teq_a03(s):
    return 278.6 * (s ** 0.25) * (0.7 ** 0.25)


def tsm(r, m, teq0, rstar, jmag):
    """Kempton et al. 2018 Transmission Spectroscopy Metric."""
    if None in (r, m, teq0, rstar, jmag) or m <= 0 or rstar <= 0 or r >= 10:
        return None
    scale = 0.190 if r < 1.5 else 1.26 if r < 2.75 else 1.28 if r < 4.0 else 1.15
    return scale * (r ** 3 * teq0) / (m * rstar ** 2) * 10 ** (-jmag / 5.0)


def tier(zone, cls):
    """Ranking tier. A = best case for Earth-like habitability."""
    if zone == 'conservative' and cls == 'rocky':
        return 'A'
    if (zone == 'optimistic' and cls == 'rocky') or (zone == 'conservative' and cls == 'transitional'):
        return 'B'
    if zone in ('conservative', 'optimistic') and cls in ('transitional', 'sub-neptune'):
        return 'C'
    return None


def _r(x, n=3):
    return None if x is None else round(x, n)


# ── Robot analysis ──────────────────────────────────────────────────────────

def _analyse(p, kind):
    """Shared physics for confirmed planets and TOI candidates. Returns dict or None."""
    teff, rstar, ecc = p['teff'], p['rstar'], p['ecc'] or 0.0
    if teff is None:
        return None

    # Stellar luminosity (L☉)
    lum = p.get('lum')
    if lum is None and rstar:
        lum = rstar ** 2 * (teff / 5772.0) ** 4

    # Semi-major axis (AU): measured, or Kepler's third law
    a = p.get('a')
    if a is None and p['period'] and p.get('mstar'):
        a = (p['mstar'] * (p['period'] / 365.25) ** 2) ** (1 / 3)

    s = p.get('insol')
    s_derived = False
    if s is None and lum and a:
        s = lum / (a ** 2 * math.sqrt(max(1e-6, 1 - ecc ** 2)))
        s_derived = True
    if s is None or s <= 0:
        return None

    lim = hz_limits(teff)
    zone = hz_zone(s, lim)
    r = p['radius']
    cls = size_class(r)

    caveats = []
    if p.get('radius_estimated'):
        caveats.append('Radius is not measured — the archive estimated it from the mass with a mass–radius relation.')
    if p.get('mass_kind') == 'Msini':
        caveats.append('Mass is a minimum (M·sin i) from radial velocity; the true mass may be larger.')
    if s_derived:
        caveats.append('Stellar flux computed by the robots from luminosity and orbit (not given in the archive).')
    if not (HZ_TEFF_MIN <= teff <= HZ_TEFF_MAX):
        caveats.append(f'Star is {teff:.0f} K — outside the 2600–7200 K range where the Kopparapu habitable-zone fit is calibrated.')
    if teff < 4000 and zone in ('conservative', 'optimistic'):
        caveats.append('Red-dwarf host: a habitable-zone planet this close in is probably tidally locked (one permanent day side) '
                       'and exposed to strong flares and X-ray/UV, which can strip atmospheres.')
    if ecc >= 0.2:
        swing = ((1 + ecc) / (1 - ecc)) ** 2
        caveats.append(f'Eccentric orbit (e = {ecc:.2f}): starlight varies ×{swing:.1f} between closest and farthest point.')
    if cls == 'transitional':
        caveats.append('Size sits in the radius valley (1.6–2.0 R⊕): could be a big rocky world or have a thick gas envelope.')
    if cls == 'sub-neptune':
        caveats.append('Sub-Neptune: likely a deep hydrogen/helium or water-rich envelope with crushing pressures. '
                       '"Hycean" ocean worlds are a debated possibility, not established.')
    if p.get('controversial'):
        caveats.append('The archive flags this planet as controversial — its existence has been questioned in the literature.')

    out = {
        'kind': kind,
        'insol': _r(s, 4),
        'insol_derived': s_derived,
        'zone': zone,
        'hz': {k: _r(v, 4) for k, v in lim.items()},
        'radius': _r(r, 3),
        'size_class': cls,
        'teq_a03': _r(teq_a03(s), 1),
        'esi': _r(esi(s, r), 3) if r else None,
        'teff': _r(teff, 0),
        'rstar': _r(rstar, 3),
        'lum': _r(lum, 5),
        'a': _r(a, 5),
        'period': _r(p['period'], 4),
        'ecc': _r(p['ecc'], 3),
        'dist_pc': _r(p['dist'], 2),
        'dist_ly': _r(p['dist'] * PC_TO_LY, 1) if p['dist'] else None,
        'ra': p['ra'], 'dec': p['dec'],
        'caveats': caveats,
        'tier': tier(zone, cls),
    }
    return out


def _confirmed(rows):
    out = []
    for row in rows:
        reflink = (row.get('pl_rade_reflink') or '').upper()
        p = {
            'teff': _f(row['st_teff']), 'rstar': _f(row['st_rad']), 'mstar': _f(row['st_mass']),
            'lum': (10 ** _f(row['st_lum'])) if _f(row['st_lum']) is not None else None,
            'a': _f(row['pl_orbsmax']), 'period': _f(row['pl_orbper']), 'ecc': _f(row['pl_orbeccen']),
            'insol': _f(row['pl_insol']), 'radius': _f(row['pl_rade']), 'dist': _f(row['sy_dist']),
            'ra': _f(row['ra']), 'dec': _f(row['dec']),
            'radius_estimated': 'CALCULATED' in reflink,
            'mass_kind': row.get('pl_bmassprov'),
            'controversial': row.get('pl_controv_flag') == '1',
        }
        mass = _f(row['pl_bmasse'])
        if p['radius'] is None and mass is not None:
            p['radius'] = radius_from_mass(mass)
            p['radius_estimated'] = p['radius'] is not None
        a = _analyse(p, 'confirmed')
        if not a:
            continue
        # JWST observability (Kempton 2018) — Teq with zero albedo, full redistribution
        teq0 = None
        if a['teff'] and p['rstar'] and a['a']:
            teq0 = a['teff'] * math.sqrt(p['rstar'] * 0.00465047 / a['a']) * 0.25 ** 0.25
        m_for_tsm = mass if mass is not None else mass_from_radius(p['radius'])
        transits = row.get('tran_flag') == '1'
        a.update({
            'name': row['pl_name'],
            'host': row['hostname'],
            'mass': _r(mass, 3),
            'mass_kind': row.get('pl_bmassprov') or None,
            'spectype': row.get('st_spectype') or None,
            'age_gyr': _r(_f(row['st_age']), 2),
            'disc_year': int(_f(row['disc_year'])) if _f(row['disc_year']) else None,
            'disc_method': DISC_METHODS.get(row.get('disc_method'), row.get('disc_method')),
            'disc_facility': row.get('disc_facility') or None,
            'n_planets': int(_f(row['sy_pnum'])) if _f(row['sy_pnum']) else None,
            'transits': transits,
            # TSM only means something if starlight passes through the atmosphere, i.e. the planet transits
            'tsm': _r(tsm(p['radius'], m_for_tsm, teq0, p['rstar'], _f(row['sy_jmag'])), 1) if transits else None,
            'archive_url': 'https://exoplanetarchive.ipac.caltech.edu/overview/' + requests.utils.quote(row['hostname']),
        })
        out.append(a)
    return out


def _candidates(rows):
    out = []
    for row in rows:
        logg, rstar = _f(row['st_logg']), _f(row['st_rad'])
        mstar = (10 ** (logg - 4.438)) * rstar ** 2 if (logg is not None and rstar) else None
        p = {
            'teff': _f(row['st_teff']), 'rstar': rstar, 'mstar': mstar, 'lum': None,
            'a': None, 'period': _f(row['pl_orbper']), 'ecc': None,
            'insol': _f(row['pl_insol']), 'radius': _f(row['pl_rade']), 'dist': _f(row['st_dist']),
            'ra': _f(row['ra']), 'dec': _f(row['dec']),
        }
        a = _analyse(p, 'candidate')
        if not a:
            continue
        a['caveats'].insert(0, 'UNCONFIRMED: a TESS transit signal that could still be an eclipsing binary, '
                               'a background star or instrumental noise. Radius depends on the assumed star size.')
        tid = row.get('tid')
        a.update({
            'name': 'TOI-' + row['toi'],
            'host': 'TIC ' + tid if tid else None,
            'disposition': row['tfopwg_disp'],
            'toi_created': (row.get('toi_created') or '')[:10] or None,
            'tmag': _r(_f(row['st_tmag']), 2),
            'archive_url': f'https://exofop.ipac.caltech.edu/tess/target.php?id={tid}' if tid else None,
        })
        out.append(a)
    return out


# ── Public entry point (cached) ─────────────────────────────────────────────

_cache = {'t': 0.0, 'data': None}
_lock = threading.Lock()


def _rank_key(p):
    return ({'A': 0, 'B': 1, 'C': 2}.get(p['tier'], 3), -(p['esi'] or 0))


def run_scan():
    with ThreadPoolExecutor(max_workers=2) as ex:
        f1 = ex.submit(_tap_csv, f'select {CONFIRMED_COLS} from pscomppars')
        f2 = ex.submit(_tap_csv, f"select {TOI_COLS} from toi where tfopwg_disp in ('PC','APC')")
        conf_rows, toi_rows = f1.result(), f2.result()

    conf = _confirmed(conf_rows)
    cand = _candidates(toi_rows)

    def stage_counts(lst, total):
        hz = [p for p in lst if p['zone'] in ('conservative', 'optimistic')]
        return {
            'scanned': total,
            'usable': len(lst),
            'hz_optimistic': len(hz),
            'hz_conservative': sum(1 for p in hz if p['zone'] == 'conservative'),
            'hz_small': sum(1 for p in hz if p['size_class'] in ('rocky', 'transitional')),
            'tier_a': sum(1 for p in lst if p['tier'] == 'A'),
        }

    hz_conf = sorted([p for p in conf if p['tier']], key=_rank_key)
    hz_cand = sorted([p for p in cand if p['tier']], key=_rank_key)

    this_year = datetime.now(timezone.utc).year
    latest_year = max((p['disc_year'] or 0) for p in conf) if conf else this_year
    new_conf = [p for p in hz_conf if p['disc_year'] and p['disc_year'] >= latest_year - 1]
    new_cand = sorted(hz_cand, key=lambda p: p['toi_created'] or '', reverse=True)[:12]

    return {
        'generated_utc': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),
        'source': 'NASA Exoplanet Archive (pscomppars + TESS TOI tables), queried live',
        'stats': {
            'confirmed': stage_counts(conf, len(conf_rows)),
            'candidates': stage_counts(cand, len(toi_rows)),
            'latest_disc_year': latest_year,
        },
        'confirmed': hz_conf,
        'candidates': hz_cand,
        'new_confirmed': new_conf,
        'new_candidates': new_cand,
    }


def get_scan():
    now = time.time()
    if _cache['data'] and now - _cache['t'] < CACHE_TTL:
        return _cache['data']
    with _lock:
        if _cache['data'] and time.time() - _cache['t'] < CACHE_TTL:
            return _cache['data']
        try:
            data = run_scan()
            _cache.update(t=time.time(), data=data)
        except Exception:
            if _cache['data']:          # serve stale rather than fail
                return _cache['data']
            raise
    return _cache['data']


# ── Real telescope imagery (hand-verified against the official captions) ────

GALLERY = [
    {
        'id': 'weic2421a', 'cdn': 'esawebb', 'kind': 'Direct image',
        'title': 'Epsilon Indi Ab', 'telescope': 'JWST · MIRI coronagraph', 'year': 2024,
        'caption': 'A cold gas giant 12 light-years away, photographed directly. The host star is blocked by the '
                   'coronagraph (dashed circle); the orange dot is the planet itself. It is one of the coldest '
                   'exoplanets ever imaged, close to the temperature of Earth.',
        'life': 'A gas giant has no surface, so it is not habitable itself. It shows Webb can now photograph '
                'temperate worlds around the nearest stars.',
        'credit': 'ESA/Webb, NASA, CSA, STScI, E. Matthews (MPIA)',
    },
    {
        'id': 'weic2512', 'cdn': 'esawebb', 'kind': 'Direct image',
        'title': 'TWA 7 b', 'telescope': 'JWST · MIRI coronagraph', 'year': 2025,
        'caption': "Webb's first direct-imaging discovery of a planet: a Saturn-mass object (if confirmed) sitting in a "
                   'gap in a dusty debris ring around a young nearby star. It is about ten times lighter than any '
                   'planet imaged before.',
        'life': 'Too young and too massive for life. Each step down in mass brings direct images of Earth-like '
                'planets closer.',
        'credit': 'ESA/Webb, NASA, CSA, A.M. Lagrange, M. Zamani (ESA/Webb)',
    },
    {
        'id': 'weic2607b', 'cdn': 'esawebb', 'kind': 'Direct image',
        'title': '29 Cygni b', 'telescope': 'JWST · NIRCam coronagraph', 'year': 2026,
        'caption': 'A 15-Jupiter-mass companion imaged at 4–5 µm. Its colours show carbon dioxide, meaning heavy '
                   'elements. That points to it forming like a planet, by accretion in a disc, rather than like a star.',
        'life': 'Not habitable. It is a direct test of how planets form, which sets how many systems build small rocky worlds.',
        'credit': 'NASA, ESA, CSA, W. Balmer (JHU, STScI), L. Pueyo (STScI). Image processing: A. Pagan (STScI)',
    },
    {
        'id': 'weic2515b', 'cdn': 'esawebb', 'kind': 'Direct image',
        'title': 'Alpha Centauri A — planet candidate', 'telescope': 'DSS · Hubble · JWST MIRI', 'year': 2025,
        'caption': 'The nearest Sun-like star, 4.4 light-years away, seen three ways. Ground surveys show one blob, '
                   'Hubble splits A and B, and Webb (with A masked) reveals a possible gas-giant planet. It is a '
                   'CANDIDATE that needs confirmation by further observations.',
        'life': 'A gas giant would not host life itself, but it would orbit within the habitable zone of a Sun-like star.',
        'credit': 'NASA, ESA, CSA, STScI, DSS, A. Sanghi (Caltech), C. Beichman (JPL), D. Mawet (Caltech), J. DePasquale (STScI)',
    },
    {
        'id': 'opo1129a', 'cdn': 'esahubble', 'kind': 'Direct image',
        'title': 'HR 8799 b, c, d, e', 'telescope': 'Hubble · NICMOS (1998 data)', 'year': 2011,
        'caption': 'Four giant planets around a young star 129 light-years away, first imaged from the ground in 2008. '
                   'Astronomers then recovered three of them in Hubble data taken in 1998. Left: raw glare. Middle: '
                   'after starlight subtraction. Right: the orbits.',
        'life': 'Gas giants with hot, young atmospheres. They are the first multi-planet system ever photographed.',
        'credit': 'NASA, ESA, and R. Soummer (STScI)',
    },
    {
        'id': 'opo1605b', 'cdn': 'esahubble', 'kind': 'Direct image',
        'title': '2M1207 b', 'telescope': 'Hubble · near-infrared', 'year': 2016,
        'caption': 'The first exoplanet ever directly imaged (VLT, 2004), seen here by Hubble. Subtracting the brown '
                   'dwarf\'s glare (right) reveals a companion of a few Jupiter masses, 170 light-years away. Its '
                   'brightness flickers because patchy clouds rotate every ~10 hours.',
        'life': 'Very hot (it is only ~10 million years old), with clouds that may rain molten glass and iron.',
        'credit': 'NASA, ESA, and Y. Zhou (University of Arizona)',
    },
    {
        'id': 'heic0821a', 'cdn': 'esahubble', 'kind': 'Direct image',
        'title': 'Fomalhaut b — a lesson in self-correction', 'telescope': 'Hubble · ACS', 'year': 2008,
        'caption': 'Announced in 2008 as a planet moving through Fomalhaut\'s dust ring (inset: 2004 and 2006 positions). '
                   'Later Hubble data showed it fading and expanding, and in 2020 it was reinterpreted as most likely '
                   'a dust cloud from a collision between two bodies (Gáspár & Rieke 2020).',
        'life': 'Science updated its own claim when the evidence changed. The BK357 robots carry caveats for the same reason.',
        'credit': 'NASA, ESA and P. Kalas (University of California, Berkeley, USA)',
    },
    {
        'id': 'trappist1e', 'cdn': 'esawebb', 'kind': 'Spectrum',
        'title': 'TRAPPIST-1 e — habitable-zone atmosphere test', 'telescope': 'JWST · NIRSpec', 'year': 2025,
        'caption': 'Real transmission data compared with models with an atmosphere (blue) and without one (orange). '
                   'Many points fit either, so an atmosphere cannot be ruled out yet. A thick hydrogen-rich '
                   'atmosphere IS ruled out, because it would produce prominent spikes.',
        'life': 'TRAPPIST-1 e is one of the best-studied rocky worlds in a habitable zone. Whether it kept a '
                'secondary atmosphere is one of the key open questions in the field.',
        'credit': 'NASA, ESA, CSA, STScI, J. Olmsted (STScI)',
    },
    {
        'id': 'weic2309b', 'cdn': 'esawebb', 'kind': 'Light curve',
        'title': 'TRAPPIST-1 b — the planet disappears behind its star', 'telescope': 'JWST · MIRI 15 µm', 'year': 2023,
        'caption': 'The system dims slightly when planet b passes behind the star, which isolates the planet\'s own heat. '
                   'Its dayside temperature (~500 K) fits a bare rock with little or no atmosphere.',
        'life': 'Rocky planets close to active red dwarfs may lose their air. That is a key caveat for every '
                'red-dwarf target on the robots\' list.',
        'credit': 'NASA, ESA, CSA, J. Olmsted (STScI), T. P. Greene (NASA Ames), T. Bell (BAERI), E. Ducrot (CEA), P. Lagage (CEA)',
    },
    {
        'id': 'weic2321b', 'cdn': 'esawebb', 'kind': 'Spectrum',
        'title': 'K2-18 b — methane & CO₂ in a habitable-zone sub-Neptune', 'telescope': 'JWST · NIRISS + NIRSpec', 'year': 2023,
        'caption': 'Methane and carbon dioxide were detected in the atmosphere of a planet 8.6 times Earth\'s mass in its '
                   'star\'s habitable zone, 120 light-years away. The plot also marks a POSSIBLE signal of dimethyl '
                   'sulfide (DMS).',
        'life': 'Treat with care: the DMS signal is weak, and later independent re-analyses found no robust evidence for '
                'it. Whether K2-18 b has a liquid-water ocean at all is debated. It is not evidence of life.',
        'credit': 'NASA, CSA, ESA, J. Olmsted (STScI), N. Madhusudhan (Cambridge University)',
    },
    {
        'id': 'weic2302d', 'cdn': 'esawebb', 'kind': 'Spectrum',
        'title': 'LHS 475 b — a flat line that teaches a lot', 'telescope': 'JWST · NIRSpec', 'year': 2023,
        'caption': 'Webb confirmed this Earth-sized rocky planet 41 light-years away. No molecule was detected. The data '
                   'match a planet with no atmosphere, though a pure CO₂ atmosphere cannot yet be distinguished. A '
                   'methane-rich atmosphere is disfavoured.',
        'life': 'Non-detections still narrow the possibilities. This is how real atmospheric surveys of rocky worlds proceed.',
        'credit': 'NASA, ESA, CSA, L. Hustak (STScI), K. Stevenson, J. Lustig-Yaeger, E. May (Johns Hopkins University Applied Physics Laboratory), G. Fu (Johns Hopkins University), and S. Moran (University of Arizona)',
    },
    {
        'id': 'weic2412c', 'cdn': 'esawebb', 'kind': 'Spectrum',
        'title': '55 Cancri e — a rocky planet with an atmosphere?', 'telescope': 'JWST · NIRCam + MIRI', 'year': 2024,
        'caption': 'Thermal emission from a lava-ocean super-Earth 41 light-years away fits a volatile-rich atmosphere '
                   '(CO₂ or CO) outgassed from magma better than vaporised rock alone.',
        'life': 'Far too hot for life (dayside well over 1,000 °C). It is among the strongest evidence yet that a '
                'rocky exoplanet can hold an atmosphere.',
        'credit': 'NASA, ESA, CSA, J. Olmsted (STScI), R. Hu (JPL), A. Bello-Arufe (JPL), M. Zhang (University of Chicago), M. Zilinskas (SRON Netherlands Institute for Space Research)',
    },
    {
        'id': 'weic2221b', 'cdn': 'esawebb', 'kind': 'Spectrum',
        'title': 'WASP-39 b — the first exoplanet CO₂', 'telescope': 'JWST · NIRSpec, NIRCam, NIRISS', 'year': 2022,
        'caption': 'Four transmission spectra of a hot Saturn-mass planet. They show the first unambiguous carbon '
                   'dioxide in an exoplanet atmosphere, plus water, sulfur dioxide (made by photochemistry) and sodium.',
        'life': 'Not habitable, but this is the technique that will search temperate rocky worlds for gases like '
                'O₂, CH₄ and CO₂ together.',
        'credit': 'NASA, ESA, CSA, J. Olmsted (STScI)',
    },
]

for g in GALLERY:
    g['src'] = f"https://cdn.{g['cdn']}.org/archives/images/screen/{g['id']}.jpg"
    g['page'] = f"https://{g['cdn']}.org/images/{g['id']}/"
