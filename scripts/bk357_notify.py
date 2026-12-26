"""
BK357 alert notifier — one email when any of the three robot teams flags something for you.

Sources
  1. BK357 Discoveries (tess_robots → data/tess_discoveries.json): eclipsing binaries the BK357
     robots found in raw TESS data that no catalogue lists. These are YOUR finds; VSX is the
     registry for new variable stars, so each alert carries a complete VSX submission DRAFT
     (attached as a .txt) for you to review and submit yourself.
  2. Sky Scanner (sky_scan.py): exceptional ZTF transients (TDE/SLSN/microlensing ≥70 %, newborn
     bright supernovae, bright novae), VSX-clean, not classified on TNS, seen on >1 night.
     Discovery credit belongs to ZTF, so no registry draft: a TNS report needs your own data.
  3. BK357 Astro Robots (exoplanet_scan.py): newly confirmed habitable-zone planets (tier A/B) and
     the newest tier-A/B habitable-zone TESS candidates. News alerts: these are NASA/TESS discoveries.

Nothing is ever submitted anywhere automatically. Each object is emailed once (state file).

Zenodo: with the optional ZENODO_TOKEN secret (scope deposit:write), each TESS find and BK-08 candidate also gets an
UNPUBLISHED Zenodo draft (metadata + figures + draft .txt); the email button opens it and you press Publish.
Without the token the button opens the copy-paste page instead. The robots never publish.

Env: RESEND_API_KEY, NOTIFY_TO   (optional: ZENODO_TOKEN, ZENODO_CREATOR, TNS_ID, TNS_NAME, TNS_TYPE, NOTIFY_FROM)
Usage: python scripts/bk357_notify.py [--dry-run] [--state bk357_notified.json] [--only tess,sky,exo]
"""

import argparse
import base64
import html
import json
import math
import os
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import requests                     # noqa: E402
import registry_drafts as rd       # noqa: E402


def button(href, label, color='#4ade80'):
    return (f'<a href="{E(href)}" style="display:inline-block;margin:10px 8px 0 0;padding:11px 18px;border-radius:8px;'
            f'background:{color};color:#04110a;font-weight:800;text-decoration:none">{E(label)}</a>')

SITE = 'https://cosmosdesk.vercel.app'


def x_text_tess(f):
    kind = (f.get('kind') or 'variable star').split('(')[0].strip()
    art = 'an' if kind[:1].lower() in 'aeiou' else 'a'
    return (f"🔭 New candidate from my BK357 CosmosDesk robots: {f['name']}, {art} {kind.lower()} "
            f"(period {float(f['period_d']):.3f} d) in NASA TESS data, not listed in any catalogue I checked. "
            f"A candidate until VSX accepts it. #TESS #Astronomy\n{SITE}/live")


def x_text_hunter(g):
    return (f"🔭 My BK357 robots flagged TIC {g['tic']}: a repeating {g['depth_ppm']:.0f} ppm dip every "
            f"{g['period']:.3f} d in NASA TESS data, not in any catalogue I checked. Unverified planet candidate, "
            f"follow-up needed. #TESS #Exoplanets\n{SITE}/live")


def x_button(text):
    return button('https://twitter.com/intent/tweet?text=' + urllib.parse.quote(text), 'Post on X ↗', '#e8edf5')


X_NOTE = ('<p style="color:#fbbf24;font-size:12px;margin:8px 0 0">Post on X only after you have submitted it: '
          'a public post before your submission lets anyone register it first. The button opens X with the text '
          'filled in; nothing is posted until you press Post.</p>')
ZENODO = os.getenv('ZENODO_URL', 'https://zenodo.org')
LIVE = {'drafts': False}            # set in main(): only a real run may create Zenodo drafts


def zenodo_button(kind, x, draft_txt):
    """Unpublished Zenodo draft if a token is configured, else the copy-paste page. Never publishes."""
    page = f'{SITE}/submit/zenodo/{kind}/{x["tic"]}' + (f'/{x["period"]:.6f}' if kind == 'hunter' else '')
    tok = os.getenv('ZENODO_TOKEN')
    if not (tok and LIVE['drafts']):
        return button(page, 'Prepare Zenodo record ↗', '#60a5fa')
    try:
        h = {'Authorization': f'Bearer {tok}'}
        meta = rd.zenodo_meta(kind, x)
        d = requests.post(f'{ZENODO}/api/deposit/depositions', json={}, headers=h, timeout=60)
        d.raise_for_status()
        d = d.json()
        bucket = d['links']['bucket']
        for url in meta['figures']:
            img = requests.get(url, timeout=60)
            img.raise_for_status()
            requests.put(f'{bucket}/{url.rsplit("/", 1)[-1]}', data=img.content, headers=h, timeout=120).raise_for_status()
        requests.put(f'{bucket}/BK357_draft_TIC{x["tic"]}.txt', data=draft_txt.encode('utf-8'), headers=h,
                     timeout=60).raise_for_status()
        requests.put(f'{ZENODO}/api/deposit/depositions/{d["id"]}', json={'metadata': meta['metadata']}, headers=h,
                     timeout=60).raise_for_status()
        print(f'Zenodo draft {d["id"]} created for TIC {x["tic"]} (unpublished)')
        return button(f'{ZENODO}/uploads/{d["id"]}', 'Review & publish on Zenodo ↗', '#60a5fa')
    except Exception as e:
        print(f'::warning::Zenodo draft failed for TIC {x["tic"]}: {type(e).__name__}: {e}')
        return button(page, 'Prepare Zenodo record ↗', '#60a5fa')
RARE = {'TDE', 'SLSN', 'Microlensing'}
E = html.escape


# ═══ 1. BK357 Discoveries → VSX drafts ══════════════════════════════════════

def sexagesimal(ra, dec):
    h = ra / 15
    rh, rm = int(h), int((h * 60) % 60)
    rs = (h * 3600) % 60
    sgn = '-' if dec < 0 else '+'
    d = abs(dec)
    dd, dm = int(d), int((d * 60) % 60)
    ds = (d * 3600) % 60
    return f'{rh:02d} {rm:02d} {rs:05.2f}', f'{sgn}{dd:02d} {dm:02d} {ds:04.1f}'


def constellation(ra, dec):
    try:
        from astropy.coordinates import SkyCoord, get_constellation
        import astropy.units as u
        return get_constellation(SkyCoord(ra * u.deg, dec * u.deg), short_name=True)
    except Exception:
        return 'TO FILL (look up from coordinates)'


def vsx_type(kind):
    k = (kind or '').lower()
    if 'eclipsing' in k:
        return 'EA (detached eclipsing binary, Algol type; confirm against the light-curve shape)'
    if 'complex periodic' in k:
        return ('TO DECIDE: VSX has no type for complex periodic variables. Options are ROT (rotational) or VAR; '
                'say "complex periodic variable (scallop-shell)" in the remarks')
    return 'TO FILL (choose from the VSX variability types)'


def vsx_draft(f):
    ra_s, dec_s = sexagesimal(f['ra'], f['dec'])
    tmax = f.get('tmag')
    dmin1 = -2.5 * math.log10(1 - f['depth_pct'] / 100) if f.get('depth_pct') else None
    dmin2 = -2.5 * math.log10(1 - f['secondary_pct'] / 100) if f.get('secondary_pct') else None
    epoch = f.get('epoch_bjd')
    sectors = ', '.join(map(str, f.get('sectors') or [])) or 'see figures'
    disc = os.getenv('DISCOVERER', 'BK357 / CosmosDesk (write your name exactly as it should appear)')
    lines = [
        'AAVSO VSX: NEW VARIABLE STAR SUBMISSION (DRAFT, NOT SUBMITTED)',
        '=' * 64,
        'Review every field, then submit yourself at https://www.aavso.org/vsx/ (requires an AAVSO account).',
        '',
        f'Name ............... {f["name"]}' + (f'  (also {", ".join(f["other_ids"])})' if f.get('other_ids') else ''),
        f'RA (J2000) ......... {ra_s}   ({f["ra"]:.5f} deg)',
        f'Dec (J2000) ........ {dec_s}   ({f["dec"]:+.5f} deg)',
        f'Constellation ...... {constellation(f["ra"], f["dec"])}',
        f'Variability type ... {vsx_type(f.get("kind"))}',
        f'Magnitude max ...... {tmax:.2f} TESS (T)' if tmax else 'Magnitude max ...... TO FILL',
        f'Magnitude min I .... {tmax + dmin1:.2f} TESS (primary eclipse {f["depth_pct"]}% deep)' if (tmax and dmin1) else 'Magnitude min I .... TO FILL',
        f'Magnitude min II ... {tmax + dmin2:.2f} TESS (secondary {f["secondary_pct"]}% deep at phase {f.get("secondary_phase")})' if (tmax and dmin2) else 'Magnitude min II ... TO FILL',
        f'Period ............. {f["period_d"]} d',
        (f'Epoch (min I) ...... {epoch} BJD(TDB)' if epoch
         else 'Epoch .............. TO MEASURE: BJD of the deepest dip (rotation phase reference)' if 'complex periodic' in (f.get('kind') or '').lower()
         else 'Epoch (min I) ...... TO MEASURE: BJD of a primary minimum from the TESS light curve'),
        (f'Eclipse duration ... {f["eclipse_duration_pct"]} % of period' if f.get('eclipse_duration_pct')
         else 'Eclipse duration ... not applicable (no eclipses)' if 'complex periodic' in (f.get('kind') or '').lower()
         else 'Eclipse duration ... TO MEASURE (% of period) from the folded light curve'),
        'Spectral type ...... cool dwarf per TIC (Teff < 4500 K); give a published type if one exists',
        f'Distance ........... {f.get("distance_pc")} pc (Gaia DR3)' if f.get('distance_pc') else 'Distance ........... —',
        f'Discoverer ......... {disc}',
        '',
        'Remarks (suggested):',
        f'  {f.get("summary", "")}',
        f'  Pixel-level check: {f.get("pixel_check", "")}',
        f'  Catalogue check: {f.get("catalogues", "")}',
        f'  Data: NASA TESS 2-min SPOC light curves (MAST), sectors {sectors}.',
        '',
        'Figures to attach (light curve and pixel check):',
        *[f'  {SITE}{p}' for p in f.get('images', [])],
        '',
        'Before submitting:',
        '  [ ] Search VSX again at these coordinates (radius 30") in case it was added since the robots checked.',
        '  [ ] Check SIMBAD for an existing variable designation or spectral type.',
        '  [ ] Confirm the period from all sectors (not half or double the true period).',
        '  [ ] Fill every TO FILL / TO MEASURE field.',
    ]
    return '\n'.join(lines)


def tess_items(state):
    path = os.path.join(ROOT, 'data', 'tess_discoveries.json')
    if not os.path.exists(path):
        return []
    finds = json.load(open(path, encoding='utf-8')).get('finds', [])
    out = []
    for f in finds:
        key = f'tess:{f["tic"]}'
        if f.get('status') in ('robot_candidate', 'checked') and key not in state:
            out.append((key, f))
    return out


def tess_card(f):
    imgs = ''.join(f'<img src="{SITE}{E(p)}" width="290" style="margin:0 6px 6px 0;border-radius:6px">'
                   for p in f.get('images', [])[:2])
    ready = 'Ready for VSX: review the attached draft' if f.get('status') == 'checked' \
        else 'Robot candidate: needs your check first'
    return f"""
    <div style="border:1px solid #4ade80;border-radius:10px;padding:16px;margin:0 0 18px;background:#06140c">
      <div style="font:700 18px monospace;color:#e8edf5">{E(f['name'])}{' · ' + E(f['nickname']) if f.get('nickname') else ''}</div>
      <div style="color:#4ade80;font-weight:600;margin:4px 0 8px">🌟 {E(f.get('kind', ''))}: {E(ready)}</div>
      <p style="color:#c8d1e6;margin:0 0 10px">{E(f.get('summary', ''))}</p>
      {imgs}
      <table style="color:#9ba8c8;font-size:13px">
        <tr><td>Period</td><td style="color:#e8edf5">{f['period_d']} d · primary {f.get('depth_pct')}% · secondary {f.get('secondary_pct')}%</td></tr>
        <tr><td>Position</td><td style="color:#e8edf5">RA {f['ra']:.5f}° · Dec {f['dec']:+.5f}° · T = {f.get('tmag')}</td></tr>
        <tr><td>Pixel check</td><td style="color:#e8edf5">{E(f.get('pixel_check', ''))}</td></tr>
        <tr><td>Catalogues</td><td style="color:#e8edf5">{E(f.get('catalogues', ''))}</td></tr>
      </table>
      {button(f'{SITE}/submit/vsx/{f["tic"]}', 'Submit to VSX ↗')}
      {zenodo_button('tess', f, rd.as_text(f'{f["name"]}: new variable star', rd.vsx_fields(f), rd.vsx_checklist(), 'vsx'))}
      {x_button(x_text_tess(f))}{X_NOTE}
      <p style="color:#9ba8c8;font-size:12px;margin:8px 0 0">Opens your submission page: every field ready to copy, the
         official VSX form one click away. The same draft is attached as VSX_draft_TIC{f['tic']}.txt.</p>
    </div>"""


# ═══ 2. Sky Scanner (ZTF) ═══════════════════════════════════════════════════

def sky_reason(o):
    if o.get('pending') or o.get('moving') or o.get('one_night'):
        return None
    v = o.get('vsx') or {}
    if not v.get('checked') or v.get('match'):
        return None
    t = o.get('tns')
    if t and t.get('match') and t.get('type'):
        return None
    if o['cls'] in RARE and o['prob'] >= 0.70:
        return f'Rare class {o["cls"]} at {o["prob"]:.0%} classifier confidence'
    if (o['cls'] == 'SN' and o['age_days'] <= 2 and (o.get('trend_mag_per_day') or 0) < -0.05
            and (o.get('peak_mag') or 99) <= 18.5):
        return f'Supernova candidate only {o["age_days"] * 24:.0f} h old, brightening, peak {o["peak_mag"]} mag'
    if o['cls'] == 'CV/Nova' and (o.get('peak_mag') or 99) <= 16:
        return f'Nova candidate at mag {o["peak_mag"]}: within reach of a backyard telescope'
    return None


def sky_items(state):
    from sky_scan import run_scan
    scan = run_scan(budget_s=240)
    print(f'sky: {scan["generated_utc"]}: {len(scan["objects"])} objects, errors {scan["errors"]}')
    out = []
    for o in scan['objects']:
        r = sky_reason(o)
        key = f'sky:{o["oid"]}'
        seen = key in state or o['oid'] in state          # bare oids = state from the first version
        if r and not seen:
            out.append((key, (o, r)))
    return out


def sky_card(o, reason):
    st = o.get('stamps') or {}
    imgs = ''.join(f'<td style="padding:2px"><img src="{E(st[k])}" width="140" height="140" alt="{k}"><br>'
                   f'<small style="color:#9ba8c8">{lab}</small></td>'
                   for k, lab in (('science', 'new'), ('template', 'reference'), ('difference', 'difference')) if k in st)
    t = o.get('tns')
    reg = ('TNS not connected: check manually' if t is None else
           f'TNS: {E(t["name"])} (reported, unclassified)' if t.get('match') else 'TNS: not in the registry at scan time')
    return f"""
    <div style="border:1px solid #2a3f7a;border-radius:10px;padding:16px;margin:0 0 18px;background:#060e20">
      <div style="font:700 17px monospace;color:#e8edf5">{E(o['oid'])} · {E(o['cls'])} {o['prob']:.0%}</div>
      <div style="color:#00d4ff;font-weight:600;margin:4px 0 8px">🛰️ {E(reason)}</div>
      <table style="border-collapse:collapse"><tr>{imgs}</tr></table>
      <p style="color:#9ba8c8;font-size:13px;margin:8px 0 0">RA {o['ra']:.5f}° · Dec {o['dec']:+.5f}° · first seen
        {o['age_days']:.1f} d ago · peak {o.get('peak_mag', '—')} mag · VSX clean · {reg}<br>
        Discovery: ZTF (Palomar). To report anything yourself you need your own follow-up
        (a classification spectrum for TNS, or photometry for AAVSO).
        <a href="{E(o['alerce_url'])}" style="color:#00d4ff">ALeRCE</a> ·
        <a href="{E(o['tns_search_url'])}" style="color:#00d4ff">TNS search</a></p>
      {button(f'{SITE}/submit/tns/{o["oid"]}', 'Prepare TNS report ↗', '#00d4ff')}
    </div>"""


# ═══ 3. BK357 Astro Robots (habitable-zone worlds) ══════════════════════════

def exo_items(state):
    from exoplanet_scan import run_scan as exo_scan
    d = exo_scan()
    print(f'exo: {d["generated_utc"]}: {len(d["confirmed"])} HZ confirmed, {len(d["candidates"])} HZ candidates')
    picks = [p for p in d['new_confirmed'] if p['tier'] in ('A', 'B')] + \
            [p for p in d['new_candidates'] if p['tier'] in ('A', 'B')]
    return [(f'exo:{p["name"]}', p) for p in picks if f'exo:{p["name"]}' not in state]


def exo_card(p):
    cand = p['kind'] == 'candidate'
    head = f"{'UNCONFIRMED TESS candidate' if cand else 'Newly confirmed planet'} · tier {p['tier']} · {p['zone']} habitable zone"
    when = f"flagged by TESS {p.get('toi_created')}" if cand else f"discovered {p.get('disc_year')} ({p.get('disc_method')})"
    return f"""
    <div style="border:1px solid #a855f7;border-radius:10px;padding:16px;margin:0 0 18px;background:#110a1f">
      <div style="font:700 17px monospace;color:#e8edf5">{E(p['name'])}</div>
      <div style="color:#d8b4fe;font-weight:600;margin:4px 0 8px">🪐 {E(head)}</div>
      <p style="color:#9ba8c8;font-size:13px;margin:0">Radius {p.get('radius')} R⊕ ({E(p['size_class'])}) ·
        starlight {p.get('insol')}× Earth's · T<sub>eq</sub> {p.get('teq_a03')} K · ESI {p.get('esi')} ·
        {p.get('dist_ly')} ly · {E(when)}<br>
        {'<i>' + E(p['caveats'][0]) + '</i><br>' if p.get('caveats') else ''}
        <a href="{E(p.get('archive_url') or SITE)}" style="color:#00d4ff">{'ExoFOP' if cand else 'NASA Exoplanet Archive'}</a> ·
        <a href="{SITE}/" style="color:#00d4ff">BK357 Astro Robots tab</a></p>
    </div>"""


# ═══ Email packs: one per registry ═══════════════════════════════════════

def tns_draft(o):
    """TNS classification-report draft. Discovery belongs to ZTF; a classification report is what TNS
    accepts from you, and it requires your own classification spectrum."""
    t = o.get('tns') or {}
    return '\n'.join([
        'IAU TRANSIENT NAME SERVER: CLASSIFICATION REPORT (DRAFT, NOT SUBMITTED)',
        '=' * 66,
        'Submit only after you have your own spectrum: https://www.wis-tns.org (Report → Classification)',
        '',
        f'TNS object name ...... {t.get("name") or "TO FILL: find it with a cone search at the position below"}',
        f'Survey internal name . {o["oid"]} (ZTF, discovery credit belongs to ZTF)',
        f'RA / Dec (J2000) ..... {o["ra"]:.6f}  {o["dec"]:+.6f} deg',
        f'ML suggestion ........ {o["cls"]} ({o["prob"]:.0%}, ALeRCE {o.get("classifier")}): NOT a classification',
        'Classification ....... TO FILL from YOUR spectrum (e.g. SN Ia, SN II, TDE-H, SLSN-I, Nova)',
        'Redshift ............. TO FILL (from your spectrum or a host-galaxy catalogue)',
        'Classifying group .... TO FILL (your name / BK357)',
        'Spectrum file ........ TO ATTACH (ASCII: wavelength [Å], flux)',
        'Obs. date, telescope, instrument, exposure ... TO FILL',
        '',
        f'Light curve so far: peak {o.get("peak_mag")} {o.get("peak_band", "")} mag, latest {o.get("last_mag")} '
        f'{o.get("last_band", "")}, trend {o.get("trend_mag_per_day")} mag/day, {o["ndet"]} ZTF detections.',
        f'ALeRCE: {o["alerce_url"]}',
        f'TNS cone search: {o["tns_search_url"]}',
    ])


def shell(title, kicker, color, sections, footer):
    return f"""<div style="background:#030712;color:#e8edf5;font-family:Segoe UI,Arial,sans-serif;padding:24px">
      <div style="font:700 12px monospace;letter-spacing:.14em;color:{color}">{kicker}</div>
      <h2 style="margin:6px 0 14px">{E(title)}</h2>
      <p style="margin:0 0 14px">{button(f'{SITE}/live', 'Open DeepScan-BK357 LIVE ↗', '#22d3ee')}</p>{sections}
      <div style="border-left:3px solid #fbbf24;padding:10px 14px;background:#0c1530;color:#9ba8c8;font-size:13px;margin-top:10px">
        {footer}</div></div>"""


def vsx_pack(tess):
    n = len(tess)
    title = f'{n} new variable star{"s" if n > 1 else ""} found by the BK357 robots'
    body = shell(title, 'BK357 · VSX SUBMISSION PACK', '#4ade80', ''.join(tess_card(f) for _, f in tess),
                 '<b style="color:#fbbf24">Not submitted.</b> One draft per star is attached. Check every field, '
                 'finish the checklist, then submit each at aavso.org/vsx from your AAVSO account, as the discoverer.')
    att = [{'filename': f'VSX_draft_TIC{f["tic"]}.txt',
            'content': base64.b64encode(rd.as_text(f'{f["name"]}: new variable star', rd.vsx_fields(f),
                                                   rd.vsx_checklist(), 'vsx').encode('utf-8')).decode()} for _, f in tess]
    return f'BK357 → VSX: {title}', body, att


def tns_pack(sky):
    n = len(sky)
    title = f'{n} transient{"s" if n > 1 else ""} for TNS follow-up'
    body = shell(title, 'BK357 · TNS PACK', '#00d4ff', ''.join(sky_card(o, r) for _, (o, r) in sky),
                 '<b style="color:#fbbf24">Not submitted.</b> These were discovered by ZTF. What TNS accepts from you is a '
                 '<i>classification report</i> backed by your own spectrum. A draft per object is attached, '
                 'with the fields to fill once you have one.')
    att = [{'filename': f'TNS_classification_draft_{o["oid"]}.txt',
            'content': base64.b64encode(tns_draft(o).encode('utf-8')).decode()} for _, (o, r) in sky]
    return f'BK357 → TNS: {title}', body, att


def hunter_items(state):
    path = os.path.join(ROOT, 'data', 'hunter', 'signals.json')
    if not os.path.exists(path):
        return []
    sigs = json.load(open(path, encoding='utf-8'))
    out = []
    for g in sigs:
        if not rd.hunter_publishable(g):
            continue
        key = f'hunter:{g["tic"]}:{g["period"]:.4f}'
        if key not in state:
            out.append((key, g))
    return out


def deep_row(g):
    d = g.get('deep_vetting') or {}
    return (f'<tr><td>Deep vetting</td><td style="color:#4ade80">PASSED on {len(d.get("sectors", []))} TESS sectors: '
            f'{d.get("n_transits_measured")} transits measured one by one, {d.get("pdc_snr")}σ combined, '
            f'{d.get("snr_without_2_deepest")}σ without the 2 deepest · raw SAP {d.get("sap_snr")}σ (ratio {d.get("sap_pdc_ratio")}) · '
            f'centroid {d.get("centroid_cx_sigma")}σ / {d.get("centroid_cy_sigma")}σ · '
            f'{"★ HABITABLE-ZONE PRIORITY" if g.get("hz_priority") else "not in the habitable-zone priority range"}</td></tr>')


def plan_block(g):
    import observe_plan as op
    try:
        p = op.plan(g)
    except Exception as e:
        return f'<p style="color:#fca5a5">Observing plan failed: {E(type(e).__name__)}. Open the full plan page.</p>'
    if not p.get('ok'):
        return f'<p style="color:#fca5a5">No observing plan: {E(p.get("why", ""))}</p>'
    ws = op.best(p, 6)
    if not ws:
        return ('<p style="color:#fbbf24">No transit fully observable from any iTelescope site in the next '
                f'{p["days"]} days (target ≥ 30°, dark sky, whole window).</p>')
    rows = ''.join(
        f'<tr><td style="color:#e8edf5"><b>{w["telescope"]}</b></td><td>{E(w["site"].split(",")[0])}</td>'
        f'<td style="color:#e8edf5">{w["mid_utc"][:16]} ±{w["mid_err_min"]}m</td><td>{w["start_utc"][11:16]}→{w["end_utc"][11:16]}</td>'
        f'<td>{E(w["filter"])} {w["exposure_s"]}s{" defocus" if w["defocus"] else ""}</td>'
        f'<td style="color:{"#4ade80" if w["verdict"] == "detect" else "#fbbf24" if w["verdict"] == "marginal" else "#7dd3fc"}">'
        f'<b>{E(w["verdict"])}</b> (SNR {w["expected_snr"]})</td></tr>' for w in ws)
    nb = p['neighbours_at_risk']
    return (f'<div style="margin-top:10px;color:#9ba8c8;font-size:13px"><b style="color:#00d4ff">Observe with iTelescope</b> · '
            f'{len(p["windows"])} full windows in {p["days"]} days · {len(nb)} nearby star(s) bright enough to fake the dip'
            f'{" · ⚠ " + str(len(p["unresolvable_neighbours"])) + " closer than 5″ (cannot be separated from the ground)" if p["unresolvable_neighbours"] else ""}'
            f'<table style="font-size:12px;color:#9ba8c8;margin-top:6px">{rows}</table>'
            '<div style="font-size:11px">detect = one transit shows the dip · marginal = combine several · '
            'neighbour check = too shallow from the ground; the visit proves whether a nearby star is the source</div></div>')


def hunter_card(g):
    st = g.get('star') or {}
    fig = f'<img src="{rd.RAW}{E(g["figure"])}" width="560" style="max-width:100%;border-radius:6px">' if g.get('figure') else ''
    return f"""
    <div style="border:1px solid #fbbf24;border-radius:10px;padding:16px;margin:0 0 18px;background:#1a1405">
      <div style="font:700 18px monospace;color:#e8edf5">TIC {g['tic']} · P = {g['period']:.5f} d</div>
      <div style="color:#fbbf24;font-weight:700;margin:4px 0 8px">🔭 Independent Unverified Candidate: not in any catalogue we checked</div>
      {fig}
      <table style="color:#9ba8c8;font-size:13px;margin-top:8px">
        <tr><td>Signal</td><td style="color:#e8edf5">depth {g['depth_ppm']:.0f} ± {g['depth_err_ppm']:.0f} ppm · {g['duration_h']:.2f} h ·
            SDE {g['sde']} · SNR {g['snr']} · {g['n_transits']} transits</td></tr>
        <tr><td>Planet (if real)</td><td style="color:#e8edf5">{g.get('radius_earth') or '?'} R⊕ · {g.get('insolation_earth') or '?'}× Earth's starlight</td></tr>
        <tr><td>Star</td><td style="color:#e8edf5">{g.get('gaia_id')} · {g.get('dist_pc')} pc · Teff {st.get('teff')} K · R {st.get('radius_rsun')} R☉</td></tr>
        <tr><td>Data</td><td style="color:#e8edf5">TESS sectors {', '.join(map(str, g.get('sectors') or []))} · {g.get('n_points')} points</td></tr>
        <tr><td>Vetting</td><td style="color:#e8edf5">odd/even {g['odd_even_sigma']}σ · secondary {g['secondary_sigma']}σ ·
            not yet done: {', '.join(g.get('checks_not_done', []))}</td></tr>
        {deep_row(g)}
      </table>
      {plan_block(g)}
      {button(f'{SITE}/observe/{g["tic"]}/{g["period"]:.6f}', 'Full iTelescope plan ↗', '#00d4ff')}
      {button(f'{SITE}/submit/ctoi/{g["tic"]}/{g["period"]:.6f}', 'Submit CTOI to ExoFOP ↗', '#fbbf24')}
      {zenodo_button('hunter', g, rd.as_text(f'TIC {g["tic"]}: planet candidate', rd.ctoi_fields(g), rd.ctoi_checklist(), 'ctoi'))}
      {button(f'https://exofop.ipac.caltech.edu/tess/target.php?id={g["tic"]}', 'Check ExoFOP target ↗', '#9ba8c8')}
      {x_button(x_text_hunter(g))}{X_NOTE}
    </div>"""


def ctoi_pack(items):
    n = len(items)
    title = f'{n} new planet candidate{"s" if n > 1 else ""} from the BK-08 Discovery Hunter'
    body = shell(title, 'BK357 · EXOFOP CTOI PACK', '#fbbf24', ''.join(hunter_card(g) for _, g in items),
                 '<b style="color:#fbbf24">Not submitted, and not a discovery yet.</b> These signals are in no catalogue we checked. '
                 'Before submitting a Community TOI, do the pixel-level check and look at each transit (see the checklist on the '
                 'submission page). If it survives, the CTOI is filed under your name.')
    att = [{'filename': f'CTOI_draft_TIC{g["tic"]}.txt',
            'content': base64.b64encode(rd.as_text(f'TIC {g["tic"]}: planet candidate', rd.ctoi_fields(g),
                                                   rd.ctoi_checklist(), 'ctoi').encode('utf-8')).decode()} for _, g in items]
    return f'BK357 → ExoFOP: {title}', body, att


def exo_news(exo):
    n = len(exo)
    title = f'{n} new habitable-zone world{"s" if n > 1 else ""} on the robots\' radar'
    body = shell(title, 'BK357 ASTRO ROBOTS · NEWS', '#d8b4fe', ''.join(exo_card(p) for _, p in exo),
                 'These are NASA/TESS discoveries, so there is nothing to submit. "Habitable zone" means the right '
                 'starlight for liquid water if the planet has a suitable atmosphere. It is not evidence of life.')
    return f'BK357 Astro Robots: {title}', body, []


def send(subject, body, attachments):
    r = requests.post('https://api.resend.com/emails', timeout=60,
                      headers={'Authorization': f'Bearer {os.environ["RESEND_API_KEY"]}',
                               'Content-Type': 'application/json'},
                      json={'from': os.getenv('NOTIFY_FROM') or 'BK357 Robots <onboarding@resend.dev>',
                            'to': [os.environ['NOTIFY_TO']], 'subject': subject, 'html': body,
                            **({'attachments': attachments} if attachments else {})})
    if r.status_code >= 300:
        raise SystemExit(f'Resend error {r.status_code}: {r.text[:300]}')
    return r.json().get('id')


def test_email():
    """One clearly labelled TEST email: proves the alert e-mail works. No state change, nothing submitted."""
    def load(path, default):
        try:
            return json.load(open(os.path.join(ROOT, path), encoding='utf-8'))
        except Exception:
            return default
    summ = load('data/hunter/summary.json', {})
    tess = load('data/tess_discoveries.json', {})
    cls = summ.get('signals_by_class', {})
    sections = f"""<p style="font-size:15px;line-height:1.6">This is a <b>test</b>: your BK357 alert e-mails are working.
      Real alerts arrive only when the robots find something new (a BK-08 planet candidate or a new TESS variable star).</p>
      <table style="font-size:14px;color:#e8edf5;border-collapse:collapse">
        <tr><td style="padding:4px 14px 4px 0;color:#9ba8c8">BK-08 hunter</td><td>{E(str(summ.get('stars_processed', '?')))} of {E(str(summ.get('targets_total', '?')))} nearby red dwarfs searched</td></tr>
        <tr><td style="padding:4px 14px 4px 0;color:#9ba8c8">Signals</td><td>{E(str(cls.get('Confirmed Exoplanet', 0)))} known planets re-found, {E(str(cls.get('False Positive', 0)))} rejected, {E(str(summ.get('hz_priority_candidates', 0)))} habitable-zone candidates</td></tr>
        <tr><td style="padding:4px 14px 4px 0;color:#9ba8c8">TESS finds</td><td>{len(tess.get('finds', []))} uncatalogued stars on the TESS Discoveries tab</td></tr>
      </table>"""
    # Top candidates, best first: the strongest uncatalogued stars, then the rest of the TESS finds.
    rank = {436693263: 0, 167458680: 1, 208351772: 2, 144289734: 3, 433440773: 4}
    finds = sorted(tess.get('finds', []), key=lambda f: (rank.get(f.get('tic'), 9), f.get('tic') or 0))
    rows = ''.join(
        f'<tr><td style="padding:6px 12px 6px 0;font-weight:800;color:#22d3ee">#{i + 1}</td>'
        f'<td style="padding:6px 12px 6px 0"><b>{E(f.get("name", ""))}</b>'
        f'{" (" + E(f["nickname"]) + ")" if f.get("nickname") else ""}<br>'
        f'<span style="color:#9ba8c8">{E(f.get("kind", ""))} · period {E(str(f.get("period_d")))} d'
        f'{" · dip " + E(str(f.get("depth_pct"))) + "%" if f.get("depth_pct") else ""} · status: {E(f.get("status", ""))}</span></td>'
        f'<td style="padding:6px 0"><a href="{SITE}/submit/vsx/{f["tic"]}" style="color:#4ade80">VSX draft ↗</a><br>'
        f'<a href="https://twitter.com/intent/tweet?text={urllib.parse.quote(x_text_tess(f))}" style="color:#e8edf5">Post on X ↗</a></td></tr>'
        for i, f in enumerate(finds[:5]))
    sections += (f'<h3 style="margin:18px 0 6px;color:#22d3ee">Your top candidates, best first</h3>'
                 f'<table style="font-size:14px;color:#e8edf5;border-collapse:collapse">{rows}</table>'
                 '<p style="font-size:13px;color:#9ba8c8">Candidates, not discoveries: no catalogue we checked lists them, '
                 'but each one counts as yours only once VSX accepts your submission. Start with #1. '
                 'The BK-08 planet hunter has no candidate that survived its checks yet. '
                 '“Post on X” opens X with the text filled in; post only after submitting to VSX.</p>')
    body = shell('Test alert: your BK357 e-mails work', 'BK357 ROBOTS · TEST', '#22d3ee', sections,
                 'Test message sent on request from GitHub Actions. Nothing was submitted anywhere.')
    return 'BK357 TEST alert: your robot e-mails work', body


HUNT_START = '2026-12-19'                 # first BK-08 hunter run: day 1 of the daily log


PHOTO_CID = 'deepscan-live'


def daily_post(photo=None):
    """The day's X post (robot progress, honest numbers) in an e-mail with a one-tap Post on X button.
    photo: file name of today's 16:9 /live capture, attached inline (cid) so it can be saved and added to the post."""
    from datetime import datetime, timezone, timedelta, date

    def load(path, default):
        try:
            return json.load(open(os.path.join(ROOT, path), encoding='utf-8'))
        except Exception:
            return default
    summ = load('data/hunter/summary.json', {})
    proc = load('data/hunter/processed.json', {})
    tess = load('data/tess_discoveries.json', {})
    now = datetime.now(timezone.utc)

    def recent(v):
        t = v.get('analysed_utc')
        return bool(t) and now - datetime.fromisoformat(t.replace('Z', '+00:00')) < timedelta(hours=24)
    today = sum(1 for v in proc.values() if recent(v))
    total, goal = len(proc), summ.get('targets_total') or 3000
    cls = summ.get('signals_by_class', {})
    known = cls.get('Confirmed Exoplanet', 0)
    cands = sum(v for k, v in cls.items() if k not in ('False Positive', 'Confirmed Exoplanet'))
    day_n = (date.fromisoformat(now.strftime('%Y-%m-%d')) - date.fromisoformat(HUNT_START)).days + 1
    found = (f"🚨 New candidates: {cands}, being checked now." if cands
             else "New planet candidates: 0, still hunting.")
    text = (f"🔭 BK357 robots, day {day_n}: searched {today} nearby red dwarfs in NASA TESS data today "
            f"({total}/{goal} so far).\n"
            f"✅ Known planets re-found on their own: {known}\n"
            f"{found}\n"
            f"⭐ Uncatalogued stars found: {len(tess.get('finds', []))}\n"
            f"Live: {SITE}/live\n#TESS #Exoplanets #Astronomy")
    sections = (f'<p style="font-size:15px">Your post for today, ready to go ({len(text)} of 280 characters):</p>'
                f'<div style="white-space:pre-wrap;background:#0c1530;border:1px solid #1d2a55;border-radius:10px;'
                f'padding:14px;font-size:15px;line-height:1.5">{E(text)}</div>'
                f'<p>{x_button(text)} {button(f"{SITE}/live", "Open DeepScan-BK357 LIVE ↗", "#22d3ee")}</p>')
    if photo:
        sections += (f'<p style="font-size:15px;margin:18px 0 8px">Photo for the post (16:9, taken from the LIVE page '
                     f'just now). It is attached as <b>{E(photo)}</b>: save it, then add it to the post on X, '
                     f'because the Post on X button can only fill in the text.</p>'
                     f'<img src="cid:{PHOTO_CID}" width="560" alt="DeepScan-BK357 LIVE" '
                     f'style="max-width:100%;border-radius:8px;border:1px solid #1d2a55">')
    else:
        sections += ('<p style="color:#fbbf24;font-size:13px">No photo today: the LIVE page capture failed. '
                     'A screenshot of the LIVE page works just as well.</p>')
    body = shell(f'Daily X post · day {day_n}', 'BK357 ROBOTS · DAILY POST', '#22d3ee', sections,
                 'Sent once a day by GitHub Actions. Nothing is posted until you press Post on X.')
    return f'BK357 daily X post · day {day_n}', body, text


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--state', default='bk357_notified.json')
    ap.add_argument('--only', default='hunter,tess', help='alert streams: hunter,tess,sky,exo')
    ap.add_argument('--zenodo-test', metavar='TIC', help='create one unpublished Zenodo draft for a TESS find, then stop')
    ap.add_argument('--test-email', action='store_true', help='send one TEST email and stop (no state change)')
    ap.add_argument('--daily-post', action='store_true', help="e-mail today's ready-made X post and stop")
    ap.add_argument('--no-photo', action='store_true', help='daily post without the LIVE page photo')
    a = ap.parse_args()
    if a.daily_post:
        from datetime import datetime, timezone
        name, att = f'deepscan-bk357-{datetime.now(timezone.utc):%Y-%m-%d}.png', []
        if not a.no_photo:
            try:
                from live_snapshot import snapshot
                path = snapshot(os.path.join(ROOT, name))
                att = [{'filename': name, 'content_id': PHOTO_CID,
                        'content': base64.b64encode(open(path, 'rb').read()).decode()}]
                print(f'photo: {path} ({os.path.getsize(path) // 1024} KB)')
            except Exception as e:
                print(f'::warning::LIVE page photo failed, sending without it: {type(e).__name__}: {e}')
        subject, body, text = daily_post(name if att else None)
        print(text)
        if a.dry_run:
            if att:
                body = body.replace(f'cid:{PHOTO_CID}', name)       # so the preview shows the photo locally
            open('preview_daily.html', 'w', encoding='utf-8').write(body)
            print(f'DRY RUN: "{subject}" · preview_daily.html' + (f' · {name}' if att else ''))
            return
        print(f'sent daily post (id {send(subject, body, att)})')
        return
    if a.test_email:
        subject, body = test_email()
        if a.dry_run:
            open('preview_test.html', 'w', encoding='utf-8').write(body)
            print(f'DRY RUN: "{subject}" · preview_test.html')
            return
        print(f'sent test email (id {send(subject, body, [])})')
        return
    if a.zenodo_test:
        f = rd.find_tess(a.zenodo_test)
        if not f or not os.getenv('ZENODO_TOKEN'):
            raise SystemExit('unknown TIC or ZENODO_TOKEN missing')
        LIVE['drafts'] = True
        html_btn = zenodo_button('tess', f, rd.as_text(f'{f["name"]}: new variable star', rd.vsx_fields(f),
                                                         rd.vsx_checklist(), 'vsx'))
        if '/uploads/' not in html_btn:
            raise SystemExit('Zenodo draft NOT created (see warning above)')
        print('OK:', html_btn.split('href="')[1].split('"')[0])
        return
    only = set(a.only.split(','))
    LIVE['drafts'] = not a.dry_run and bool(os.getenv('RESEND_API_KEY') and os.getenv('NOTIFY_TO'))
    state = json.load(open(a.state)) if os.path.exists(a.state) else {}

    def safe(name, fn):
        try:
            return fn(state) if name in only else []
        except Exception as e:                       # one broken source must not silence the others
            print(f'::warning::{name} source failed: {type(e).__name__}: {e}')
            return []

    hunter = safe('hunter', hunter_items)
    tess, sky, exo = safe('tess', tess_items), safe('sky', sky_items), safe('exo', exo_items)
    for label, items in (('hunter', hunter), ('tess', tess), ('sky', sky), ('exo', exo)):
        print(f'{label}: {len(items)} new → {[k for k, _ in items]}')
    packs = [(items, build) for items, build in
             ((hunter, ctoi_pack), (tess, vsx_pack), (sky, tns_pack), (exo, exo_news)) if items]
    if not packs:
        print('nothing new: no email')
        return
    configured = os.getenv('RESEND_API_KEY') and os.getenv('NOTIFY_TO')
    for items, build in packs:                      # one email per registry, recorded separately
        subject, body, att = build(items)
        if a.dry_run:
            tag = build.__name__
            open(f'preview_{tag}.html', 'w', encoding='utf-8').write(body)
            for x in att:
                open(x['filename'], 'w', encoding='utf-8').write(base64.b64decode(x['content']).decode())
            print(f'DRY RUN: "{subject}" · preview_{tag}.html · {len(att)} draft(s)')
            continue
        if not configured:
            print(f'::warning::Email not configured. Would have sent: "{subject}"')
            continue
        msg_id = send(subject, body, att)
        now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        for k, _ in items:
            state[k] = now
        json.dump(state, open(a.state, 'w'), indent=1)   # save after each email so a later failure can't re-send it
        print(f'sent "{subject}" (id {msg_id}); {len(items)} items recorded')


if __name__ == '__main__':
    main()
