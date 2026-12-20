"""
BK357 OBSERVING PLANNER — when and with which iTelescope telescope to observe a BK-08 candidate.

Pure Python (no numpy/astropy) so the website, the e-mail worker and the hunter can all run it.

For a candidate that passed deep vetting it gives, for the next N days:
  • every transit fully observable from each iTelescope site (target ≥ 30° altitude, Sun ≤ −12°, for the whole
    window = transit ± 3σ timing uncertainty ± 1 h baseline), with Moon distance and phase
  • for every telescope with a red photometric filter: a recommended filter/exposure, the expected precision and
    whether ONE transit is enough to see the dip on the target ("detect"), several are needed ("marginal"), or the
    dip is too shallow and the visit can only clear nearby stars ("neighbour check")
  • the Gaia DR3 neighbours within 2.5′ that are bright enough to cause the TESS dip if they were eclipsing
    binaries, the depth each would need, and whether that telescope can rule it out in one visit

Telescope data: copied from the official iTelescope support pages (URLs below, read 2026-12-20). iTelescope
publishes no live availability list, so every telescope is listed: check it is online when booking.
Colour cameras (T2, T68), 135-mm lenses (T70, T80, 5.8″/pixel) and telescopes without an R or I filter (T14, T20)
are left out: they cannot do this photometry. T19 is left out: its official page did not load.

Precision model (stated, so it can be checked): photons from Bessell (1998) Vega zero points; total system
efficiency 0.26 (I) / 0.43 (R); scintillation from Young (1967) with the Osborn et al. (2015) ×1.5 correction;
sky 19.3 (I) / 20.4 (R) mag/arcsec² dark, 18.0 / 18.5 with a bright Moon up; seeing FWHM 2.5″; aperture radius
2 × FWHM; a 300 ppm systematic floor per transit (comparison stars, flats, airmass) — realistic, not optimistic.
Magnitudes: Gaia G and BP−RP converted with Riello et al. (2021) Table C2 polynomials.
"""

import math
from datetime import datetime, timedelta, timezone

SITES = {
    'SSO': {'name': 'Siding Spring Observatory, Australia', 'lat': -31.27333, 'lon': 149.06444, 'elev': 1122},
    'DSC': {'name': 'Deep Sky Chile, Río Hurtado', 'lat': -30.52631, 'lon': -70.85330, 'elev': 1710},
    'UDRO': {'name': 'Utah Desert Remote Observatory, USA', 'lat': 37.7378, 'lon': -113.6975, 'elev': 1570},
    'NERPIO': {'name': 'AstroCamp, Nerpio, Spain', 'lat': 38.15, 'lon': -2.31667, 'elev': 1650},
    'SRO': {'name': 'Sierra Remote Observatory, California, USA', 'lat': 37.07, 'lon': -119.4, 'elev': 1405},
}
KB = 'https://support.itelescope.net/support/solutions/articles/'
# band: best red photometric filter on that telescope (exact name as listed on its page)
TELESCOPES = [
    {'id': 'T5', 'site': 'UDRO', 'D': 250, 'obs': 0.8, 'pix': 1.65, 'band': 'I', 'filter': 'Johnson-Cousins I', 'cmos': False, 'url': KB + '231902-telescope-5'},
    {'id': 'T8', 'site': 'SSO', 'D': 106, 'obs': 1.0, 'pix': 3.5, 'band': 'R', 'filter': 'Red (Astrodon)', 'cmos': False, 'url': KB + '231911-telescope-8'},
    {'id': 'T9', 'site': 'SSO', 'D': 127, 'obs': 1.0, 'pix': 2.75, 'band': 'R', 'filter': 'Red (Astrodon)', 'cmos': False, 'url': KB + '231912-telescope-9'},
    {'id': 'T10', 'site': 'SSO', 'D': 130, 'obs': 1.0, 'pix': 2.44, 'band': 'R', 'filter': 'Red (Astrodon E)', 'cmos': False, 'url': KB + '248501-telescope-10'},
    {'id': 'T11', 'site': 'UDRO', 'D': 510, 'obs': 0.8, 'pix': 0.81, 'band': 'I', 'filter': 'I', 'cmos': False, 'url': KB + '231903-telescope-11'},
    {'id': 'T17', 'site': 'SSO', 'D': 432, 'obs': 0.8, 'pix': 0.531, 'band': 'R', 'filter': 'Red-E', 'cmos': True, 'url': KB + '231915-telescope-17'},
    {'id': 'T18', 'site': 'NERPIO', 'D': 318, 'obs': 0.8, 'pix': 0.921, 'band': 'I', 'filter': 'I (Astrodon Johnson/Cousins)', 'cmos': True, 'url': KB + '231910-telescope-18'},
    {'id': 'T21', 'site': 'UDRO', 'D': 431, 'obs': 0.8, 'pix': 0.96, 'band': 'I', 'filter': 'I (Astrodon Johnson/Cousins)', 'cmos': False, 'url': KB + '231906-telescope-21'},
    {'id': 'T24', 'site': 'SRO', 'D': 610, 'obs': 0.8, 'pix': 0.395, 'band': 'I', 'filter': 'Ic', 'cmos': True, 'url': KB + '231907-telescope-24'},
    {'id': 'T30', 'site': 'SSO', 'D': 508, 'obs': 0.8, 'pix': 0.81, 'band': 'I', 'filter': 'Ic', 'cmos': False, 'url': KB + '231917-telescope-30'},
    {'id': 'T31', 'site': 'SSO', 'D': 510, 'obs': 0.8, 'pix': 0.343, 'band': 'I', 'filter': 'Ic', 'cmos': True, 'url': KB + '231918-telescope-31'},
    {'id': 'T32', 'site': 'SSO', 'D': 431, 'obs': 0.8, 'pix': 0.531, 'band': 'I', 'filter': 'Ic', 'cmos': True, 'url': KB + '231919-telescope-32'},
    {'id': 'T33', 'site': 'SSO', 'D': 320, 'obs': 0.8, 'pix': 0.66, 'band': 'R', 'filter': 'Red (Astrodon II)', 'cmos': False, 'url': KB + '231920-telescope-33'},
    {'id': 'T71', 'site': 'DSC', 'D': 180, 'obs': 0.75, 'pix': 1.55, 'band': 'R', 'filter': 'Red (Astrodon I-series)', 'cmos': True, 'url': KB + '251753-telescope-71'},
    {'id': 'T72', 'site': 'DSC', 'D': 510, 'obs': 0.8, 'pix': 0.359, 'band': 'I', 'filter': 'I', 'cmos': False, 'url': KB + '254436-telescope-72'},
    {'id': 'T73', 'site': 'DSC', 'D': 356, 'obs': 0.8, 'pix': 0.3, 'band': 'R', 'filter': 'Red (Chroma)', 'cmos': True, 'url': KB + '261371-telescope-t73'},
    {'id': 'T75', 'site': 'DSC', 'D': 250, 'obs': 0.75, 'pix': 1.72, 'band': 'R', 'filter': 'Red (Chroma)', 'cmos': True, 'url': KB + '258871-telescope-t75'},
]
ZP = {'I': 7.0e5 * 0.26, 'R': 1.11e6 * 0.43}         # detected e-/s/cm² for a magnitude-0 star
SKY = {'I': (19.3, 18.0), 'R': (20.4, 18.5)}
SEEING = 2.5
FLOOR = 300e-6
MIN_ALT, SUN_MAX = 30.0, -12.0
NEB_RADIUS_ARCMIN = 2.5
R2D, D2R = 180 / math.pi, math.pi / 180


# ── magnitudes ───────────────────────────────────────────────────────────────────

def mag(G, bp_rp, band):
    """Gaia G, BP−RP → Johnson-Cousins Ic or R (Riello et al. 2021, Table C2)."""
    x = bp_rp if bp_rp is not None else 2.5                 # nearby M dwarfs: assume M3-like colour if missing
    x = max(-0.5, min(x, 4.5))
    if band == 'I':
        return G - (0.02085 + 0.7419 * x - 0.09631 * x * x)
    return G - (-0.02275 + 0.3961 * x - 0.1243 * x ** 2 - 0.01396 * x ** 3 + 0.003775 * x ** 4)


# ── Sun, Moon, altitude (low-precision Astronomical Almanac formulas; ~0.01° Sun, ~0.3° Moon) ─────

def jd_of(dt):
    return dt.timestamp() / 86400 + 2440587.5


def sun_radec(jd):
    n = jd - 2451545.0
    L, g = (280.460 + 0.9856474 * n) % 360, (357.528 + 0.9856003 * n) % 360
    lam = L + 1.915 * math.sin(g * D2R) + 0.020 * math.sin(2 * g * D2R)
    eps = 23.439 - 4e-7 * n
    ra = math.atan2(math.cos(eps * D2R) * math.sin(lam * D2R), math.cos(lam * D2R)) * R2D % 360
    return ra, math.asin(math.sin(eps * D2R) * math.sin(lam * D2R)) * R2D, lam


def moon_radec(jd):
    T = (jd - 2451545.0) / 36525
    s = lambda a, b: math.sin((a + b * T) * D2R)
    lam = (218.32 + 481267.881 * T + 6.29 * s(135.0, 477198.87) - 1.27 * s(259.3, -413335.36)
           + 0.66 * s(235.7, 890534.22) + 0.21 * s(269.9, 954397.74) - 0.19 * s(357.5, 35999.05)
           - 0.11 * s(186.5, 966404.03)) % 360
    bet = 5.13 * s(93.3, 483202.02) + 0.28 * s(228.2, 960400.89) - 0.28 * s(318.3, 6003.15) - 0.17 * s(217.6, -407332.21)
    eps = 23.439 * D2R
    l, b = lam * D2R, bet * D2R
    x = math.cos(b) * math.cos(l)
    y = math.cos(eps) * math.cos(b) * math.sin(l) - math.sin(eps) * math.sin(b)
    z = math.sin(eps) * math.cos(b) * math.sin(l) + math.cos(eps) * math.sin(b)
    return math.atan2(y, x) * R2D % 360, math.asin(z) * R2D, lam, bet


def altitude(ra, dec, jd, lat, lon, moon=False):
    gmst = (280.46061837 + 360.98564736629 * (jd - 2451545.0)) % 360
    H = (gmst + lon - ra) * D2R
    a = math.asin(math.sin(lat * D2R) * math.sin(dec * D2R)
                  + math.cos(lat * D2R) * math.cos(dec * D2R) * math.cos(H)) * R2D
    return a - 0.95 * math.cos(a * D2R) if moon else a      # lunar horizontal parallax ≈ 0.95°


def precess(ra, dec, year):
    """J2000 → equinox of date (first-order IAU 1976 rates; < 0.01° error over decades)."""
    n = year - 2000.0
    m, nn = 46.1244 / 3600, 20.0431 / 3600                  # deg per year
    return (ra + n * (m + nn * math.sin(ra * D2R) * math.tan(dec * D2R)), dec + n * nn * math.cos(ra * D2R))


def sep_deg(ra1, d1, ra2, d2):
    c = (math.sin(d1 * D2R) * math.sin(d2 * D2R) + math.cos(d1 * D2R) * math.cos(d2 * D2R) * math.cos((ra1 - ra2) * D2R))
    return math.acos(max(-1, min(1, c))) * R2D


def moon_illum(jd):
    _, _, ls = sun_radec(jd)
    _, _, lm, bm = moon_radec(jd)
    psi = math.acos(math.cos(bm * D2R) * math.cos((lm - ls) * D2R))
    return (1 - math.cos(psi)) / 2


def propagate(ra, dec, pmra, pmdec, year):
    dt = year - 2016.0
    return (ra + (pmra or 0) / 3.6e6 * dt / max(math.cos(dec * D2R), 1e-6), dec + (pmdec or 0) / 3.6e6 * dt)


# ── photometric precision ────────────────────────────────────────────────────────

def precision(tel, m_band, dur_h, airmass, bright_moon):
    """Expected error of the mean in-transit flux (relative) for one transit, and the exposure plan."""
    band = tel['band']
    area = math.pi / 4 * (tel['D'] / 10) ** 2 * tel['obs']
    rate = ZP[band] * area * 10 ** (-0.4 * m_band) * 10 ** (-0.4 * 0.08 * (airmass - 1))
    well = 50000 if tel['cmos'] else 90000
    overhead = 4 if tel['cmos'] else 20
    read = 3.5 if tel['cmos'] else 10
    fwhm, defocus = SEEING, False
    peak = lambda F: math.erf(tel['pix'] * math.sqrt(math.log(2)) / F) ** 2
    texp = 0.5 * well / (rate * peak(fwhm))
    if texp < 20:                                           # bright star: defocus instead of uselessly short frames
        defocus, fwhm = True, max(SEEING, min(12.0, SEEING * math.sqrt(20 / texp)))
        texp = 0.5 * well / (rate * peak(fwhm))
    texp = max(10.0, min(texp, 120.0))
    r_ap = 2 * fwhm
    npix = math.pi * r_ap ** 2 / tel['pix'] ** 2
    sky = ZP[band] * area * 10 ** (-0.4 * SKY[band][1 if bright_moon else 0]) * math.pi * r_ap ** 2
    S = rate * texp
    var_ph = S + sky * texp + npix * read ** 2
    h = SITES[tel['site']]['elev']
    scint = 1.5 * 0.09 * (tel['D'] / 10) ** (-2 / 3) * airmass ** 1.75 * math.exp(-h / 8000) / math.sqrt(2 * texp)
    s_exp = math.sqrt(var_ph / S ** 2 + 2 * scint ** 2)     # ×2: target and comparison star both scintillate
    n_in = max(1, dur_h * 3600 / (texp + overhead))
    s_mean = math.sqrt(s_exp ** 2 / n_in * 1.5 + FLOOR ** 2)  # ×1.5: baseline of half the in-transit length each side
    return s_mean, {'exposure_s': round(texp), 'defocus': defocus, 'fwhm_arcsec': round(fwhm, 1),
                    'per_exposure_ppm': round(s_exp * 1e6), 'frames_in_transit': int(n_in)}


def verdict(snr):
    if snr >= 5:
        return 'detect', 'one transit shows the dip on the target'
    if snr >= 3:
        n = math.ceil((5 / snr) ** 2)
        return 'marginal', f'needs about {n} transits combined to see the dip'
    return 'neighbour check', 'dip too shallow for this telescope: the visit can only clear nearby stars'


# ── the plan ─────────────────────────────────────────────────────────────────────

def neighbours_at_risk(field, depth, now_year):
    """Gaia stars within 2.5′ bright enough to produce the TESS dip if they were eclipsing binaries."""
    t = field['target']
    tra, tde = propagate(t['ra'], t['dec'], t['pmra'], t['pmdec'], now_year)
    out = []
    for n in field.get('neighbours', []):
        dI = mag(n['G'], n['bp_rp'], 'I') - mag(t['G'], t['bp_rp'], 'I')
        need = depth * 10 ** (0.4 * dI)                       # eclipse depth the neighbour would need
        if need > 1:
            continue                                          # even a total eclipse could not make the dip
        nra, nde = propagate(n['ra'], n['dec'], n['pmra'], n['pmdec'], now_year)
        out.append({'gaia': n['gaia'], 'sep_arcsec': round(sep_deg(tra, tde, nra, nde) * 3600, 1), 'dI_mag': round(dI, 2),
                    'G': n['G'], 'depth_needed_pct': round(need * 100, 2), 'ra': round(nra, 6), 'dec': round(nde, 6)})
    return sorted(out, key=lambda x: x['depth_needed_pct'])


def plan(sig, now=None, days=45, step_min=5):
    """sig: a BK-08 signals.json entry that passed deep vetting (needs deep_vetting.ephemeris and field)."""
    now = now or datetime.now(timezone.utc)
    dv = sig.get('deep_vetting') or {}
    eph = dv.get('ephemeris') or {}
    field = sig.get('field') or {}
    if not (dv.get('passed') and eph.get('period_err') is not None and field.get('target')):
        return {'ok': False, 'why': 'planner needs a candidate that passed deep vetting, with a fitted ephemeris and Gaia field'}
    # Errors doubled, T_ref error ≥ 2 min: tested on GJ 357 b and LTT 1445 A b, our predictions agree with the
    # published ephemerides to 1–9 min, about 2× our formal error (published solutions scatter as much)
    P, sP = eph['period'], 2 * eph['period_err']
    Tref, sT = eph['t_ref_btjd'] + 2457000, max(2 * eph['t_ref_err_min'], 2.0) / 1440
    dur = eph['duration_h'] / 24
    depth = max(dv.get('pdc_depth_ppm') or sig['depth_ppm'], 1) * 1e-6
    year = 2000 + (jd_of(now) - 2451545.0) / 365.25
    t = field['target']
    ra, dec = propagate(t['ra'], t['dec'], t['pmra'], t['pmdec'], year)
    ra_d, dec_d = precess(ra, dec, year)            # equinox of date, for altitudes
    m_band = {b: mag(t['G'], t['bp_rp'], b) for b in ('I', 'R')}
    risky = [n for n in neighbours_at_risk(field, depth, year) if n['sep_arcsec'] <= NEB_RADIUS_ARCMIN * 60]
    jd0, jd1 = jd_of(now), jd_of(now + timedelta(days=days))
    n0 = math.ceil((jd0 - Tref) / P)
    windows, too_uncertain = [], None
    n = n0
    while Tref + n * P < jd1:
        tc = Tref + n * P
        s_n = math.sqrt(sT ** 2 + (n * sP) ** 2)
        if 3 * s_n > max(dur, 1 / 24) * 2:
            too_uncertain = too_uncertain or datetime.fromtimestamp((tc - 2440587.5) * 86400, timezone.utc)
            n += 1
            continue
        base = max(1 / 24, dur / 2)
        a, b = tc - dur / 2 - 3 * s_n - base, tc + dur / 2 + 3 * s_n + base
        steps = max(2, int((b - a) * 1440 / step_min) + 1)
        jds = [a + (b - a) * k / (steps - 1) for k in range(steps)]
        suns = [sun_radec(j) for j in jds]
        moon = moon_radec(tc)
        msep = sep_deg(ra, dec, moon[0], moon[1])
        illum = moon_illum(tc)
        for code, site in SITES.items():
            alts = [altitude(ra_d, dec_d, j, site['lat'], site['lon']) for j in jds]
            if min(alts) < MIN_ALT:
                continue
            if max(altitude(s[0], s[1], j, site['lat'], site['lon']) for s, j in zip(suns, jds)) > SUN_MAX:
                continue
            moon_up = altitude(moon[0], moon[1], tc, site['lat'], site['lon'], moon=True) > 0
            bright = moon_up and illum > 0.5
            X = 1 / math.sin(min(alts) * D2R)
            for tel in (x for x in TELESCOPES if x['site'] == code):
                s_mean, exp = precision(tel, m_band[tel['band']], dur * 24, X, bright)
                snr = depth / s_mean
                v, why = verdict(snr)
                nb = []
                for r in risky:
                    resolvable = r['sep_arcsec'] >= max(2 * exp['fwhm_arcsec'], 3 * tel['pix'])
                    if resolvable:
                        s_nb, _ = precision(tel, m_band[tel['band']] + r['dI_mag'], dur * 24, X, bright)
                        clear = r['depth_needed_pct'] / 100 >= 3 * s_nb
                    else:
                        clear = False
                    nb.append({'gaia': r['gaia'], 'resolvable': resolvable, 'cleared_in_one_visit': clear})
                windows.append({
                    'telescope': tel['id'], 'site': site['name'], 'filter': tel['filter'],
                    'epoch': n, 'mid_utc': _iso(tc), 'mid_err_min': round(s_n * 1440, 1),
                    'start_utc': _iso(a), 'end_utc': _iso(b), 'hours': round((b - a) * 24, 2),
                    'min_alt_deg': round(min(alts), 1), 'max_airmass': round(X, 2),
                    'moon_sep_deg': round(msep), 'moon_illum_pct': round(illum * 100), 'moon_up': moon_up,
                    'expected_snr': round(snr, 1), 'verdict': v, 'verdict_text': why, 'precision_ppm': round(s_mean * 1e6),
                    **exp, 'neighbours': nb, 'telescope_page': tel['url'],
                    'moon_warning': bool(moon_up and illum > 0.6 and msep < 30),
                })
        n += 1
    rank = {'detect': 0, 'marginal': 1, 'neighbour check': 2}
    windows.sort(key=lambda w: (rank[w['verdict']], w['moon_warning'], -w['expected_snr'], w['mid_utc']))
    unres = [r for r in risky if r['sep_arcsec'] < 2 * SEEING]
    return {
        'ok': True, 'generated_utc': _iso(jd_of(now)), 'days': days,
        'target': {'tic': sig['tic'], 'gaia': t['gaia'], 'ra_now': round(ra, 6), 'dec_now': round(dec, 6),
                   'I_mag': round(m_band['I'], 2), 'R_mag': round(m_band['R'], 2), 'tmag': round((sig.get('star') or {}).get('tmag') or 0, 2) or None},
        'ephemeris': {'period_d': P, 'period_err_d': sP, 't_ref_bjd': round(Tref, 5), 't_ref_err_min': round(sT * 1440, 2), 'errors': 'doubled formal errors (safety)',
                      'duration_h': eph['duration_h'], 'depth_ppm': round(depth * 1e6)},
        'neighbours_at_risk': risky, 'unresolvable_neighbours': unres,
        'timing_too_uncertain_from': too_uncertain.strftime('%Y-%m-%d') if too_uncertain else None,
        'windows': windows,
        'assumptions': {'min_altitude_deg': MIN_ALT, 'sun_max_alt_deg': SUN_MAX, 'seeing_arcsec': SEEING,
                        'systematic_floor_ppm': FLOOR * 1e6, 'baseline': '≥ 1 h each side',
                        'window': 'transit ± 3σ timing ± baseline', 'availability': 'not published by iTelescope: check when booking'},
    }


def _iso(jd):
    return datetime.fromtimestamp((jd - 2440587.5) * 86400, timezone.utc).strftime('%Y-%m-%d %H:%M UTC')


def best(p, k=6):
    """The k best opportunities, at most 2 per night per site, for e-mails."""
    out, seen = [], {}
    for w in p.get('windows', []):
        key = (w['epoch'], w['site'])
        if seen.get(key, 0) >= 2:
            continue
        seen[key] = seen.get(key, 0) + 1
        out.append(w)
        if len(out) == k:
            break
    return out
