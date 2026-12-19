"""
Submission drafts for the three official registries. Shared by the website's /submit pages and the
email alerts, so both always show the same fields.

  VSX   (AAVSO International Variable Star Index): new variable stars → BK357 TESS Discoveries
  CTOI  (ExoFOP-TESS Community TOI): new planet candidates → BK-08 Discovery Hunter
  TNS   (IAU Transient Name Server): classification reports → Sky Scanner transients (needs your spectrum)

Nothing here submits anything. The registries accept submissions only from a logged-in person.
"""

import json
import math
import os

import requests

SITE = 'https://cosmosdesk.vercel.app'
RAW = 'https://raw.githubusercontent.com/basselkanso2412-source/cosmosdesk/master'
ROOT = os.path.dirname(os.path.abspath(__file__))

OFFICIAL = {
    'vsx': {'name': 'AAVSO VSX', 'url': 'https://www.aavso.org/vsx/',
            'how': 'Log in to your AAVSO account → VSX → Submit → "New Star Form". Paste the fields below.'},
    'ctoi': {'name': 'ExoFOP-TESS', 'url': 'https://exofop.ipac.caltech.edu/tess/',
             'how': 'Log in to ExoFOP-TESS → open the TIC target page → upload a Community TOI (CTOI). '
                    'Paste the fields below and attach the evidence figure.'},
    'tns': {'name': 'IAU Transient Name Server', 'url': 'https://www.wis-tns.org/',
            'how': 'Log in to TNS → find the object (cone search) → "Classification report". '
                   'Requires your own classification spectrum.'},
}


def load_json(rel):
    """Latest copy from GitHub (robots commit there), falling back to the deployed file."""
    try:
        r = requests.get(f'{RAW}/{rel}', timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception:
        p = os.path.join(ROOT, rel)
        return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None


def sexagesimal(ra, dec):
    h = ra / 15
    rs = (h * 3600) % 60
    d = abs(dec)
    return (f'{int(h):02d} {int((h * 60) % 60):02d} {rs:05.2f}',
            f'{"-" if dec < 0 else "+"}{int(d):02d} {int((d * 60) % 60):02d} {(d * 3600) % 60:04.1f}')


def constellation(ra, dec):
    try:
        from astropy.coordinates import SkyCoord, get_constellation
        import astropy.units as u
        return get_constellation(SkyCoord(ra * u.deg, dec * u.deg), short_name=True)
    except Exception:
        return 'TO FILL (look up from coordinates)'


# ── VSX ─────────────────────────────────────────────────────────────────────

def vsx_fields(f, discoverer='TO FILL: your name exactly as it should appear (e.g. "B. Kanso, BK357/CosmosDesk")'):
    k = (f.get('kind') or '').lower()
    cpv = 'complex periodic' in k
    ra_s, dec_s = sexagesimal(f['ra'], f['dec'])
    tmax = f.get('tmag')
    d1 = -2.5 * math.log10(1 - f['depth_pct'] / 100) if f.get('depth_pct') else None
    d2 = -2.5 * math.log10(1 - f['secondary_pct'] / 100) if f.get('secondary_pct') else None
    vtype = ('EA (detached eclipsing binary, Algol type; confirm against the light-curve shape)' if 'eclipsing' in k
             else 'TO DECIDE: VSX has no CPV type. Options are ROT or VAR; describe as "complex periodic variable" '
                  'in the remarks' if cpv else 'TO FILL')
    sectors = ', '.join(map(str, f.get('sectors') or [])) or 'see figures'
    remarks = ' '.join(x for x in [f.get('summary'), 'Pixel check: ' + f['pixel_check'] if f.get('pixel_check') else '',
                                   f'Discovered in NASA TESS 2-min SPOC photometry (sectors {sectors}) by the BK357 robots.']
                       if x)
    return [
        ('Name', f['name'] + (f' (= {", ".join(f["other_ids"])})' if f.get('other_ids') else '')),
        ('RA J2000', ra_s), ('Dec J2000', dec_s),
        ('Constellation', f.get('constellation') or constellation(f['ra'], f['dec'])),
        ('Variability type', vtype),
        ('Max magnitude', f'{tmax:.2f} (TESS band)' if tmax else 'TO FILL'),
        ('Min magnitude', f'{tmax + d1:.2f} (TESS band; primary {f["depth_pct"]}% deep)' if (tmax and d1) else 'TO FILL'),
        ('Min II magnitude', f'{tmax + d2:.2f} (TESS band; secondary {f["secondary_pct"]}%, phase {f.get("secondary_phase")})'
         if (tmax and d2) else '—'),
        ('Period (d)', str(f['period_d'])),
        ('Epoch (BJD)', str(f['epoch_bjd']) if f.get('epoch_bjd') else
         'TO MEASURE (deepest dip)' if cpv else 'TO MEASURE (primary minimum)'),
        ('Eclipse duration (% of P)', str(f['eclipse_duration_pct']) if f.get('eclipse_duration_pct') else
         'not applicable' if cpv else 'TO MEASURE'),
        ('Spectral type', 'cool dwarf (TIC Teff < 4500 K); use a published type if one exists'),
        ('Discoverer', discoverer),
        ('Remarks', remarks),
        ('Figures', ' '.join(SITE + p for p in f.get('images', []))),
    ]


def vsx_checklist():
    return ['Search VSX at these coordinates (30″) in case it was added since the robots checked.',
            'Check SIMBAD for an existing variable designation or spectral type.',
            'Confirm the period from all TESS sectors (not half or double the true period).',
            'Fill every TO FILL / TO MEASURE / TO DECIDE field.']


def find_tess(tic):
    db = load_json('data/tess_discoveries.json') or {}
    return next((f for f in db.get('finds', []) if str(f['tic']) == str(tic)), None)


# ── ExoFOP CTOI (BK-08 planet candidates) ───────────────────────────────────

def ctoi_fields(s):
    st = s.get('star') or {}
    notes = (f'BK-08 Discovery Hunter (CosmosDesk) blind BLS search of TESS 2-min SPOC data, sectors '
             f'{", ".join(map(str, s.get("sectors") or []))}. SDE {s["sde"]}, SNR {s["snr"]}, {s["n_transits"]} transits; '
             f'odd/even {s["odd_even_sigma"]}σ, secondary {s["secondary_sigma"]}σ. '
             f'Not in the NASA Exoplanet Archive or the TOI list at analysis time ({s["analysed_utc"]}). '
             f'Pixel-level centroid check not yet done.')
    return [
        ('TIC ID', str(s['tic'])),
        ('Period (days)', f'{s["period"]:.6f}'),
        ('Epoch (BJD_TDB, mid-transit)', f'{s["epoch_bjd"]:.5f}'),
        ('Depth (ppm)', f'{s["depth_ppm"]:.0f} ± {s["depth_err_ppm"]:.0f}'),
        ('Duration (hours)', f'{s["duration_h"]:.2f}'),
        ('Planet radius (R⊕)', f'{s["radius_earth"]}' if s.get('radius_earth') else 'TO FILL (needs stellar radius)'),
        ('Insolation (S⊕)', f'{s["insolation_earth"]}' if s.get('insolation_earth') else '—'),
        ('Stellar Teff / radius', f'{st.get("teff")} K / {st.get("radius_rsun")} R☉ (TIC)'),
        ('Disposition', 'PC (planet candidate)'),
        ('Notes', notes),
        ('Evidence figure', SITE + s['figure'] if s.get('figure') else '—'),
    ]


def ctoi_checklist():
    return ['Check ExoFOP for this TIC: no TOI/CTOI already at this period.',
            'Inspect the target-pixel data: the dip must be on the target, not a neighbour (centroid / difference image).',
            'Look at every individual transit: consistent depth, no data gaps or momentum dumps causing the dip.',
            'Check the period is not half/double the true one.']


def find_hunter_signal(tic, period):
    sigs = load_json('data/hunter/signals.json') or []
    best = None
    for s in sigs:
        if str(s['tic']) == str(tic) and (best is None or abs(s['period'] - period) < abs(best['period'] - period)):
            best = s
    return best if best and abs(best['period'] - period) / period < 1e-3 else None


# ── TNS classification (Sky Scanner) ────────────────────────────────────────

def tns_fields(o):
    t = o.get('tns') or {}
    return [
        ('TNS object name', t.get('name') or 'TO FILL: run a cone search at the position below'),
        ('Survey internal name', f'{o["oid"]} (ZTF: discovery credit belongs to ZTF)'),
        ('RA / Dec (deg)', f'{o["ra"]:.6f}  {o["dec"]:+.6f}'),
        ('ML suggestion (not a classification)', f'{o["cls"]} ({o["prob"]:.0%}, ALeRCE)'),
        ('Classification', 'TO FILL from YOUR spectrum (e.g. SN Ia, SN II, TDE-H, SLSN-I, Nova)'),
        ('Redshift', 'TO FILL (from your spectrum or the host galaxy)'),
        ('Spectrum', 'TO ATTACH: ASCII wavelength [Å] / flux'),
        ('Observation date / telescope / instrument', 'TO FILL'),
        ('Light curve so far', f'peak {o.get("peak_mag")} {o.get("peak_band", "")} mag, latest {o.get("last_mag")}, '
                               f'{o.get("ndet")} ZTF detections'),
    ]


def as_text(title, fields, checklist, kind):
    o = OFFICIAL[kind]
    lines = [f'{title}  (DRAFT, NOT SUBMITTED)', '=' * 64, f'Where: {o["url"]}', f'How:   {o["how"]}', '']
    w = max(len(k) for k, _ in fields) + 2
    lines += [f'{k:.<{w}} {v}' for k, v in fields]
    lines += ['', 'Before submitting:'] + [f'  [ ] {c}' for c in checklist]
    return '\n'.join(lines)
