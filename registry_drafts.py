"""
Submission drafts for the three official registries. Shared by the website's /submit pages and the
email alerts, so both always show the same fields.

  VSX   (AAVSO International Variable Star Index): new variable stars → BK357 TESS Discoveries
  CTOI  (ExoFOP-TESS Community TOI): new planet candidates → BK-08 Discovery Hunter
  TNS   (IAU Transient Name Server): classification reports → Sky Scanner transients (needs your spectrum)

  Zenodo (CERN open repository): a citable, DOI-stamped, dated record of a BK357 find (TESS variables,
        BK-08 candidates). Gives you public priority with a timestamp; it is not a peer-reviewed claim.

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
    'zenodo': {'name': 'Zenodo', 'url': 'https://zenodo.org/uploads/new',
               'how': 'Log in to Zenodo → New upload → drop in the evidence figure and the draft .txt → paste the fields '
                      'below → Publish. Publishing mints a permanent DOI dated today: check everything first, '
                      'a published record cannot be deleted.'},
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
        ('Spectral type', f.get('spectral_type') or 'cool dwarf (TIC Teff < 4500 K); use a published type if one exists'),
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


def hunter_publishable(s):
    """Only a candidate that passed the full deep vetting (hunter ≥ 1.2, all sectors) may be e-mailed,
    drafted for CTOI or recorded on Zenodo."""
    return bool(s and s.get('class') == 'Independent Unverified Candidate'
                and (s.get('deep_vetting') or {}).get('passed') is True)


def hunter_plannable(s):
    """Candidates that passed deep vetting, plus known planets/TOIs that passed it (practice targets)."""
    return bool(s and (s.get('deep_vetting') or {}).get('passed') is True and s.get('class') in (
        'Independent Unverified Candidate', 'Confirmed Exoplanet', 'Published Candidate'))


def find_hunter_signal(tic, period):
    sigs = load_json('data/hunter/signals.json') or []
    best = None
    for s in sigs:
        if str(s['tic']) == str(tic) and (best is None or abs(s['period'] - period) < abs(best['period'] - period)):
            best = s
    return best if best and abs(best['period'] - period) / period < 1e-3 else None


# ── Zenodo (dated, citable record) ───────────────────────────────────────────

def _creator():
    return os.getenv('ZENODO_CREATOR') or 'TO FILL: Family name, Given name'


def zenodo_meta(kind, x):
    """Zenodo deposition metadata for a TESS variable ('tess') or a BK-08 candidate ('hunter')."""
    tic = x['tic']
    if kind == 'tess':
        title = x.get('zenodo_title') or f'{x["name"]}: a new {x.get("kind", "variable star").lower()} in NASA TESS photometry (BK357)'
        desc = (f'<p>{x.get("summary", "")}</p><p>Period {x["period_d"]} d; primary depth {x.get("depth_pct")} %; '
                f'secondary {x.get("secondary_pct")} %. Epoch {x.get("epoch_bjd", "n/a")} BJD. Position RA {x["ra"]:.5f}°, '
                f'Dec {x["dec"]:+.5f}° (J2000). TESS sectors {", ".join(map(str, x.get("sectors") or []))}.</p>'
                f'<p>Pixel check: {x.get("pixel_check", "n/a")}. Catalogues checked: {x.get("catalogues", "n/a")}.</p>')
        if x.get('youth'):
            kw0 = ['young stars', 'pre-main sequence', x['youth']['association']]
        else:
            kw0 = []
        kw = kw0 + ['TESS', 'variable star', 'eclipsing binary' if 'eclips' in (x.get('kind') or '').lower() else 'periodic variable']
        figs = x.get('images') or []
        base = SITE
    else:
        title = f'TIC {tic}: a transit-like signal at P = {x["period"]:.4f} d (BK-08 Discovery Hunter, unverified)'
        desc = (f'<p>Independent Unverified Candidate found by a blind BLS search of NASA TESS 2-min SPOC photometry. '
                f'It is not a confirmed planet.</p><p>P = {x["period"]:.6f} d, epoch {x["epoch_bjd"]:.5f} BJD_TDB, '
                f'depth {x["depth_ppm"]:.0f} ± {x["depth_err_ppm"]:.0f} ppm, duration {x["duration_h"]:.2f} h, SDE {x["sde"]}, '
                f'SNR {x["snr"]}, {x["n_transits"]} transits. Planet radius if real: {x.get("radius_earth") or "?"} R⊕.</p>'
                f'<p>Vetting passed: odd/even ({x["odd_even_sigma"]}σ), secondary eclipse ({x["secondary_sigma"]}σ), physical '
                f'maximum duration, out-of-transit shape, repeat-period, TESS-orbit. Not yet done: '
                f'{", ".join(x.get("checks_not_done") or [])}. Not in the NASA Exoplanet Archive or TOI list at '
                f'{x["analysed_utc"]}.</p>')
        kw = ['TESS', 'exoplanet candidate', 'transit', 'M dwarf']
        figs = [x['figure']] if x.get('figure') else []
        base = RAW
    desc += ('<p>Data: NASA TESS mission, retrieved from MAST. Analysis: BK357 robots, CosmosDesk '
             f'(<a href="{SITE}">{SITE}</a>).</p>')
    return {'metadata': {
        'upload_type': 'dataset', 'title': title, 'creators': [{'name': _creator()}],
        'description': desc, 'keywords': kw + ['BK357', 'CosmosDesk'], 'access_right': 'open', 'license': 'cc-by-4.0',
        'related_identifiers': [{'identifier': f'https://exofop.ipac.caltech.edu/tess/target.php?id={tic}',
                                 'relation': 'isSupplementTo', 'resource_type': 'dataset'}],
        'notes': 'Draft prepared by the BK357 robots. Review every field before publishing.'},
        'figures': [base + f for f in figs]}


def zenodo_fields(meta):
    m = meta['metadata']
    import re as _re
    return [('Upload type', 'Dataset'), ('Title', m['title']),
            ('Creators', '; '.join(c['name'] for c in m['creators'])),
            ('Description', _re.sub(r'<[^>]+>', '', m['description'].replace('</p><p>', '\n\n'))),
            ('Keywords', ', '.join(m['keywords'])), ('License', 'Creative Commons Attribution 4.0 (CC BY 4.0)'),
            ('Related identifier', m['related_identifiers'][0]['identifier'] + '  (is supplement to)'),
            ('Files to upload', '\n'.join(meta['figures']) or '—')]


def zenodo_checklist():
    return ['Put your real name in Creators (Family, Given) and add your ORCID if you have one.',
            'Search Zenodo and the literature for this TIC: no one has published it since the robots checked.',
            'Upload the evidence figure(s) and the draft .txt.',
            'Publishing mints a permanent DOI dated today: it cannot be deleted, only versioned.']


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
