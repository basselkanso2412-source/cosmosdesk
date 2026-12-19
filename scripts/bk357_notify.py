"""
BK357 alert notifier — emails you when the Sky Scanner flags something exceptional.

Runs on a schedule (GitHub Actions). It does NOT submit anything to TNS or VSX:
the objects come from ZTF, whose pipeline already reports its discoveries to TNS,
and official reports must be based on your own observations and a human decision.
Each email includes a ready-to-review summary for that decision.

Alert criteria (all must hold):
  • the scan finished this object's details (not pending)
  • VSX was checked and found no known variable within 5″
  • not already classified on TNS (if TNS is connected)
  • and at least one "exceptional" condition:
      - rare class (TDE, SLSN, Microlensing) with classifier probability ≥ 0.70
      - supernova candidate first seen ≤ 2 days ago, still brightening, peak ≤ 18.5 mag
      - nova / CV candidate brighter than mag 16 (amateur-telescope target)
  • never emailed before (state kept in bk357_notified.json)

Env: RESEND_API_KEY, NOTIFY_TO   (optional: TNS_ID, TNS_NAME, TNS_TYPE, NOTIFY_FROM)
Usage: python scripts/bk357_notify.py [--dry-run] [--state bk357_notified.json]
"""

import argparse
import html
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests                     # noqa: E402
from sky_scan import run_scan       # noqa: E402

RARE = {'TDE', 'SLSN', 'Microlensing'}


def exceptional(o):
    """Return the reason this object deserves an email, or None."""
    if o.get('pending'):
        return None
    if o.get('moving') or o.get('one_night'):
        return None                                   # likely / possibly an asteroid: wait for a second night
    v = o.get('vsx') or {}
    if not v.get('checked') or v.get('match'):
        return None
    t = o.get('tns')
    if t and t.get('match') and t.get('type'):
        return None                                   # already classified by professionals
    if o['cls'] in RARE and o['prob'] >= 0.70:
        return f'Rare class {o["cls"]} at {o["prob"]:.0%} classifier confidence'
    if (o['cls'] == 'SN' and o['age_days'] <= 2 and (o.get('trend_mag_per_day') or 0) < -0.05
            and (o.get('peak_mag') or 99) <= 18.5):
        return f'Supernova candidate only {o["age_days"] * 24:.0f} h old, brightening, peak {o["peak_mag"]} mag'
    if o['cls'] == 'CV/Nova' and (o.get('peak_mag') or 99) <= 16:
        return f'Nova candidate at mag {o["peak_mag"]}: within reach of a backyard telescope'
    return None


def card_html(o, reason):
    e = html.escape
    st = o.get('stamps') or {}
    imgs = ''.join(f'<td style="padding:2px"><img src="{e(st[k])}" width="150" height="150" alt="{k}"><br>'
                   f'<small style="color:#9ba8c8">{lab}</small></td>'
                   for k, lab in (('science', 'new image'), ('template', 'reference'), ('difference', 'difference'))
                   if k in st)
    t = o.get('tns')
    tns_line = ('TNS: not connected. Check manually before doing anything' if t is None
                else f'TNS: {e(t["name"])} (reported, unclassified)' if t.get('match')
                else 'TNS: not in the registry at scan time')
    return f"""
    <div style="border:1px solid #2a3f7a;border-radius:10px;padding:16px;margin:0 0 18px;background:#060e20">
      <div style="font:700 18px monospace;color:#e8edf5">{e(o['oid'])} · {e(o['cls'])} {o['prob']:.0%}</div>
      <div style="color:#4ade80;font-weight:600;margin:4px 0 10px">★ {e(reason)}</div>
      <table style="border-collapse:collapse"><tr>{imgs}</tr></table>
      <table style="color:#9ba8c8;font-size:13px;margin-top:10px">
        <tr><td>Position (J2000)</td><td style="color:#e8edf5">RA {o['ra']:.5f}° · Dec {o['dec']:+.5f}°</td></tr>
        <tr><td>First detected</td><td style="color:#e8edf5">{o['age_days']:.2f} days ago (MJD {o['firstmjd']:.4f})</td></tr>
        <tr><td>Brightness</td><td style="color:#e8edf5">peak {o.get('peak_mag', '—')} {o.get('peak_band', '')} · latest {o.get('last_mag', '—')} {o.get('last_band', '')}</td></tr>
        <tr><td>Trend</td><td style="color:#e8edf5">{o.get('trend_mag_per_day', '—')} mag/day (negative = brightening)</td></tr>
        <tr><td>VSX</td><td style="color:#e8edf5">no known variable within 5″</td></tr>
        <tr><td>Registry</td><td style="color:#e8edf5">{tns_line}</td></tr>
        <tr><td>Discovery data</td><td style="color:#e8edf5">ZTF (Palomar 48-inch) via ALeRCE. Discovery credit belongs to ZTF</td></tr>
      </table>
      <p style="margin:10px 0 0">
        <a href="{e(o['alerce_url'])}" style="color:#00d4ff">ALeRCE page</a> ·
        <a href="{e(o['tns_search_url'])}" style="color:#00d4ff">TNS cone search</a> ·
        <a href="https://cosmosdesk.vercel.app/" style="color:#00d4ff">CosmosDesk Sky Scanner</a></p>
    </div>"""


def email_html(items, scan):
    cards = ''.join(card_html(o, r) for o, r in items)
    return f"""<div style="background:#030712;color:#e8edf5;font-family:Segoe UI,Arial,sans-serif;padding:24px">
      <div style="font:700 12px monospace;letter-spacing:.14em;color:#4ade80">BK357 SKY SCANNER · ALERT</div>
      <h2 style="margin:6px 0 4px">{len(items)} exceptional object{'s' if len(items) > 1 else ''} in tonight's alerts</h2>
      <p style="color:#9ba8c8;margin:0 0 18px">Scan {html.escape(scan['generated_utc'])} · {len(scan['objects'])} objects triaged ·
         criteria: rare class ≥70%, newborn bright supernova, or nova brighter than mag 16, not a known VSX variable.</p>
      {cards}
      <div style="border-left:3px solid #fbbf24;padding:10px 14px;background:#0c1530;color:#9ba8c8;font-size:13px">
        <b style="color:#fbbf24">Before claiming anything:</b> these are machine classifications of ZTF detections.
        Only a spectrum confirms an object's nature. Reporting to TNS or AAVSO VSX should be based on <i>your own</i>
        observations (follow-up photometry or a classification spectrum), submitted by you after review.
        BK357 never submits reports automatically.</div>
    </div>"""


def send(subject, body_html):
    key, to = os.getenv('RESEND_API_KEY'), os.getenv('NOTIFY_TO')
    if not (key and to):
        raise SystemExit('RESEND_API_KEY and NOTIFY_TO must be set (or use --dry-run)')
    r = requests.post('https://api.resend.com/emails', timeout=30,
                      headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                      json={'from': os.getenv('NOTIFY_FROM', 'BK357 Scanner <onboarding@resend.dev>'),
                            'to': [to], 'subject': subject, 'html': body_html})
    if r.status_code >= 300:
        raise SystemExit(f'Resend error {r.status_code}: {r.text[:300]}')
    return r.json().get('id')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true', help='print/save the email instead of sending')
    ap.add_argument('--state', default='bk357_notified.json')
    ap.add_argument('--force-sample', action='store_true',
                    help='dry-run only: include the top object even if it fails the criteria (to preview the layout)')
    a = ap.parse_args()

    state = json.load(open(a.state)) if os.path.exists(a.state) else {}
    scan = run_scan(budget_s=240)                  # no web time limit here: let every object finish
    print(f'scan {scan["generated_utc"]}: {len(scan["objects"])} objects, errors {scan["errors"]}')

    items = []
    for o in scan['objects']:
        reason = exceptional(o)
        print(f'  {o["oid"]:14s} {o["cls"]:12s} p={o["prob"]:.2f} score={o["score"]:.1f} → {reason or "-"}'
              f'{"  (already emailed)" if o["oid"] in state else ""}')
        if reason and o['oid'] not in state:
            items.append((o, reason))
    if a.dry_run and a.force_sample and not items and scan['objects']:
        items = [(scan['objects'][0], 'SAMPLE PREVIEW: did not meet alert criteria')]

    if not items:
        print('nothing exceptional and new: no email')
        return
    subject = f'BK357 alert: {items[0][0]["oid"]} ({items[0][0]["cls"]})' + (
        f' + {len(items) - 1} more' if len(items) > 1 else '')
    body = email_html(items, scan)
    if a.dry_run:
        out = os.path.abspath('bk357_alert_preview.html')
        open(out, 'w', encoding='utf-8').write(body)
        print(f'DRY RUN: would send "{subject}" → preview saved to {out}')
        return
    if not (os.getenv('RESEND_API_KEY') and os.getenv('NOTIFY_TO')):
        # Not configured yet: report what would have been sent, don't fail, don't mark anything as emailed
        print(f'::warning::Email not configured (RESEND_API_KEY / NOTIFY_TO secrets). Would have sent: "{subject}"')
        return
    msg_id = send(subject, body)
    now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    for o, r in items:
        state[o['oid']] = {'emailed': now, 'reason': r, 'cls': o['cls']}
    json.dump(state, open(a.state, 'w'), indent=1)
    print(f'sent "{subject}" (id {msg_id}); {len(items)} objects recorded')


if __name__ == '__main__':
    main()
