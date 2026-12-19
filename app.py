import json
import os
import time
from datetime import date
from flask import Flask, render_template, jsonify, request, Response
from news_aggregator import fetch_all_news
from topics_data import TOPICS, TIMELINE, DAILY_FACTS
from scientists_data import SCIENTISTS
from extras_data import GLOSSARY, BOOKS, ON_THIS_DAY, SPACE_EVENTS, MEDIA_PICKS
from debunked_data import DEBUNKED
from arguments_data import FALLACIES, SCRIPTURE_VS_SCIENCE, DESIGNED_VS_ACTUAL, PHILOSOPHY_TREE
from articles_data import ARTICLES
from exoplanet_scan import get_scan, GALLERY as EXO_GALLERY
from sky_scan import get_sky_scan, what_is, live_feed
import html as _html
import registry_drafts as rd
from live_sources import live_all

app = Flask(__name__)

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/news')
def news():
    category = request.args.get('category', 'all').lower()
    data = fetch_all_news(category)
    return jsonify(data)


@app.route('/api/topics')
def topics():
    brief = [{
        'slug':     t['slug'],
        'title':    t['title'],
        'subtitle': t['subtitle'],
        'category': t['category'],
        'color':    t['color'],
        'icon':     t['icon'],
        'summary':  t['summary'],
    } for t in TOPICS]
    return jsonify(brief)


@app.route('/api/topic/<slug>')
def topic(slug):
    t = next((t for t in TOPICS if t['slug'] == slug), None)
    if not t:
        return jsonify({'error': 'Topic not found'}), 404
    return jsonify(t)


@app.route('/api/timeline')
def timeline():
    return jsonify(TIMELINE)


@app.route('/api/scientists')
def scientists():
    return jsonify(SCIENTISTS)


@app.route('/api/daily_fact')
def daily_fact():
    idx = date.today().timetuple().tm_yday % len(DAILY_FACTS)
    resp = jsonify(DAILY_FACTS[idx])
    # Never cache — guarantees a fresh fact each calendar day
    resp.headers['Cache-Control'] = 'no-store, max-age=0, must-revalidate'
    return resp


@app.route('/api/glossary')
def glossary():
    return jsonify(GLOSSARY)


@app.route('/api/books')
def books():
    return jsonify(BOOKS)


@app.route('/api/on_this_day')
def on_this_day():
    today_key = date.today().strftime('%m-%d')
    match = next((e for e in ON_THIS_DAY if e['date'] == today_key), None)
    if not match:
        idx = date.today().timetuple().tm_yday % len(ON_THIS_DAY)
        match = ON_THIS_DAY[idx]
    return jsonify(match)


@app.route('/api/events')
def events():
    return jsonify(SPACE_EVENTS)


@app.route('/api/debunked')
def debunked():
    return jsonify(DEBUNKED)


@app.route('/api/media')
def media():
    return jsonify(MEDIA_PICKS)


@app.route('/api/fallacies')
def fallacies():
    return jsonify(FALLACIES)


@app.route('/api/scripture_vs_science')
def scripture_vs_science():
    return jsonify(SCRIPTURE_VS_SCIENCE)


@app.route('/api/designed_vs_actual')
def designed_vs_actual():
    return jsonify(DESIGNED_VS_ACTUAL)


@app.route('/api/philosophy_tree')
def philosophy_tree():
    return jsonify(PHILOSOPHY_TREE)


@app.route('/api/articles')
def articles():
    brief = [{
        'id':       a['id'],
        'title':    a['title'],
        'subtitle': a['subtitle'],
        'category': a['category'],
        'icon':     a['icon'],
        'color':    a['color'],
        'read_time': a['read_time'],
        'intro':    a['intro'],
    } for a in ARTICLES]
    return jsonify(brief)


@app.route('/api/article/<article_id>')
def article(article_id):
    a = next((a for a in ARTICLES if a['id'] == article_id), None)
    if not a:
        return jsonify({'error': 'Article not found'}), 404
    return jsonify(a)


@app.route('/api/exo/scan')
def exo_scan():
    """BK357 robots: live habitability triage of the NASA Exoplanet Archive."""
    try:
        data = get_scan()
    except Exception as e:
        return jsonify({'error': 'NASA Exoplanet Archive unreachable: ' + type(e).__name__}), 502
    resp = jsonify(data)
    # Let Vercel's CDN hold it — the archive updates weekly
    resp.headers['Cache-Control'] = 'public, max-age=600, s-maxage=21600, stale-while-revalidate=86400'
    return resp


@app.route('/api/sky/scan')
def sky_scan_route():
    """BK357 Sky Scanner: live ZTF transients (ALeRCE), vetted against VSX, cross-checked with TNS."""
    try:
        data = get_sky_scan()
    except Exception as e:
        return jsonify({'error': 'Sky scan failed: ' + type(e).__name__}), 502
    resp = jsonify(data)
    # CDN serves the cached scan instantly and refreshes it in the background
    resp.headers['Cache-Control'] = 'public, max-age=300, s-maxage=1800, stale-while-revalidate=86400'
    return resp


@app.route('/api/tess/discoveries')
def tess_discoveries():
    """BK357 TESS robots: stars found in NASA TESS data that no catalogue lists (written by GitHub Actions)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'tess_discoveries.json')
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        return jsonify({'error': 'Discoveries file unreadable: ' + type(e).__name__}), 500
    order = {'accepted': 0, 'submitted': 1, 'checked': 2, 'robot_candidate': 3, 'rejected': 4}
    data['finds'].sort(key=lambda f: f.get('found_utc', ''), reverse=True)           # newest first…
    data['finds'].sort(key=lambda f: order.get(f.get('status'), 9))                 # …within each status
    resp = jsonify(data)
    resp.headers['Cache-Control'] = 'public, max-age=300, s-maxage=3600'
    return resp


@app.route('/api/sky/live')
def sky_live():
    """Newest ZTF detections (refreshed every minute)."""
    try:
        data = live_feed()
    except Exception as e:
        return jsonify({'error': 'ALeRCE unreachable: ' + type(e).__name__}), 502
    resp = jsonify(data)
    resp.headers['Cache-Control'] = 'public, max-age=30, s-maxage=60, stale-while-revalidate=120'
    return resp


@app.route('/api/live/all')
def live_all_route():
    """24/7 live sources: TESS, NASA GCN, LIGO-Virgo-KAGRA, NOAA SWPC, JPL Scout/CNEOS."""
    resp = jsonify(live_all())
    resp.headers['Cache-Control'] = 'public, max-age=60, s-maxage=120, stale-while-revalidate=600'
    return resp


@app.route('/api/sky/whatis')
def sky_whatis():
    """Identify the object at a clicked sky position (Gaia DR3, SIMBAD, VSX)."""
    try:
        ra, dec = float(request.args['ra']), float(request.args['dec'])
    except (KeyError, ValueError):
        return jsonify({'error': 'ra and dec (degrees) required'}), 400
    if not (0 <= ra < 360 and -90 <= dec <= 90):
        return jsonify({'error': 'coordinates out of range'}), 400
    resp = jsonify(what_is(ra, dec))
    resp.headers['Cache-Control'] = 'public, max-age=3600, s-maxage=86400'
    return resp


@app.route('/api/exo/gallery')
def exo_gallery():
    resp = jsonify(EXO_GALLERY)
    resp.headers['Cache-Control'] = 'public, max-age=3600, s-maxage=86400'
    return resp


@app.route('/api/quiz')
def quiz():
    items = []
    for t in TOPICS:
        for m in t.get('misconceptions', []):
            items.append({'topic': t['title'], 'category': t['category'], 'myth': m['myth'], 'reality': m['reality']})
    return jsonify(items)


@app.route('/api/ask', methods=['POST'])
def ask():
    body = request.get_json(silent=True) or {}
    messages = body.get('messages', [])
    if not messages:
        return jsonify({'error': 'No messages'}), 400

    system_prompt = body.get('system') or (
        "You are a science communicator specializing in cosmology, quantum physics, astrophysics, "
        "evolutionary biology, and the scientific case for a naturalistic worldview. "
        "You explain complex scientific topics with clarity and enthusiasm. "
        "You are honest about what science does and does not know. "
        "You do not shy away from explaining where scientific evidence contradicts religious claims, "
        "but you do so respectfully and factually. "
        "Always cite relevant scientists, experiments, and discoveries. "
        "If asked about religion or God, give the scientific perspective honestly."
    )

    anthropic_key = os.getenv('ANTHROPIC_API_KEY', '')
    openai_key    = os.getenv('OPENAI_API_KEY', '')
    gemini_key    = os.getenv('GEMINI_API_KEY', '')

    def stream_anthropic():
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=anthropic_key)
            with client.messages.stream(
                model='claude-opus-4-8',
                max_tokens=1024,
                system=system_prompt,
                messages=messages,
            ) as stream:
                for text in stream.text_stream:
                    yield f'data: {json.dumps({"delta": text})}\n\n'
        except Exception as e:
            yield f'data: {json.dumps({"delta": "[anthropic error] " + type(e).__name__ + ": " + str(e)[:400]})}\n\n'
        yield 'data: [DONE]\n\n'

    def stream_openai():
        try:
            from openai import OpenAI
            client = OpenAI(api_key=openai_key)
            resp = client.chat.completions.create(
                model='gpt-4o',
                stream=True,
                messages=[{'role': 'system', 'content': system_prompt}] + messages,
            )
            for chunk in resp:
                delta = chunk.choices[0].delta.content or ''
                if delta:
                    yield f'data: {json.dumps({"delta": delta})}\n\n'
        except Exception as e:
            yield f'data: {json.dumps({"delta": "[openai error] " + type(e).__name__ + ": " + str(e)[:400]})}\n\n'
        yield 'data: [DONE]\n\n'

    def stream_gemini():
        try:
            from google import genai as gai
            from google.genai import types as gtypes
            client = gai.Client(api_key=gemini_key)
            # Build contents list: prepend system as a user turn for context
            contents = []
            for m in messages:
                role = 'user' if m['role'] == 'user' else 'model'
                contents.append(gtypes.Content(role=role, parts=[gtypes.Part(text=m['content'])]))
            cfg = gtypes.GenerateContentConfig(system_instruction=system_prompt, max_output_tokens=1024)
            for chunk in client.models.generate_content_stream(
                model='gemini-2.5-flash',
                contents=contents,
                config=cfg,
            ):
                text = chunk.text or ''
                if text:
                    yield f'data: {json.dumps({"delta": text})}\n\n'
        except Exception as e:
            yield f'data: {json.dumps({"delta": "[gemini error] " + type(e).__name__ + ": " + str(e)[:400]})}\n\n'
        yield 'data: [DONE]\n\n'

    if anthropic_key:
        return Response(stream_anthropic(), mimetype='text/event-stream')
    if gemini_key:
        return Response(stream_gemini(), mimetype='text/event-stream')
    if openai_key:
        return Response(stream_openai(), mimetype='text/event-stream')
    return jsonify({'error': 'No API key configured. Add GEMINI_API_KEY, ANTHROPIC_API_KEY, or OPENAI_API_KEY to .env'}), 503



# ── One-click submission pages (VSX / ExoFOP CTOI / TNS) ──────────────────────
SUBMIT_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · BK357 submission</title>
<style>
:root{{color-scheme:dark}}body{{margin:0;background:#030712;color:#e8edf5;font:15px/1.55 Inter,Segoe UI,system-ui,sans-serif}}
main{{max-width:860px;margin:0 auto;padding:28px 18px 60px}}
.k{{font:700 12px ui-monospace,Consolas,monospace;letter-spacing:.14em;color:#4ade80}}
h1{{font-size:26px;margin:6px 0 4px}}.sub{{color:#9ba8c8;margin:0 0 18px}}
.go{{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 18px}}
a.btn,button.btn{{display:inline-flex;align-items:center;gap:8px;border-radius:9px;padding:11px 16px;font:700 14px inherit;
 text-decoration:none;cursor:pointer;border:1px solid #4ade80;background:#0b2a17;color:#bbf7d0}}
button.btn.alt{{border-color:#2a3f7a;background:#0c1530;color:#e8edf5}}
.how{{background:#0c1530;border-left:3px solid #00d4ff;padding:10px 14px;border-radius:0 8px 8px 0;color:#c8d1e6;margin-bottom:18px}}
.f{{display:grid;grid-template-columns:220px 1fr auto;gap:10px;align-items:start;padding:10px 0;border-bottom:1px solid #1e2d55}}
.f b{{color:#9ba8c8;font-weight:500}}.v{{font:13.5px ui-monospace,Consolas,monospace;white-space:pre-wrap;word-break:break-word}}
.v.todo{{color:#fbbf24}}.c{{border:1px solid #2a3f7a;background:#060e20;color:#9ba8c8;border-radius:6px;padding:4px 10px;cursor:pointer;font-size:12px}}
.c.ok{{color:#4ade80;border-color:#4ade80}}
.chk{{margin-top:22px;background:rgba(251,191,36,.06);border:1px solid rgba(251,191,36,.35);border-radius:10px;padding:12px 16px}}
.chk h3{{margin:0 0 6px;color:#fbbf24;font-size:15px}}.chk label{{display:block;color:#c8d1e6;margin:4px 0}}
.note{{color:#5a6888;font-size:12.5px;margin-top:22px}}img{{max-width:100%;border-radius:8px;margin-top:14px}}
@media(max-width:640px){{.f{{grid-template-columns:1fr auto}}.f b{{grid-column:1/-1}}}}
</style></head><body><main>
<div class="k">BK357 · {reg} SUBMISSION</div><h1>{title}</h1><p class="sub">{sub}</p>
<div class="go"><a class="btn" href="{url}" target="_blank" rel="noopener">Open {reg} (official) ↗</a>
<button class="btn alt" id="all">⧉ Copy all fields</button><button class="btn alt" id="dl">⬇ Download draft (.txt)</button></div>
<div class="how"><b>How:</b> {how}</div>
{rows}
<div class="chk"><h3>Before you press submit</h3>{checks}</div>
{img}
<p class="note">Prepared by the BK357 robots for review. Nothing has been submitted: {reg} accepts submissions only from your own
logged-in account, and the decision is yours.</p>
<script>
const TXT = {txt};
function flash(b,t){{const o=b.textContent;b.textContent=t;b.classList.add('ok');setTimeout(()=>{{b.textContent=o;b.classList.remove('ok')}},1400)}}
document.querySelectorAll('.c').forEach(b=>b.onclick=()=>navigator.clipboard.writeText(b.dataset.v).then(()=>flash(b,'Copied ✓')));
document.getElementById('all').onclick=e=>navigator.clipboard.writeText(TXT).then(()=>flash(e.target,'Copied ✓'));
document.getElementById('dl').onclick=()=>{{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([TXT],{{type:'text/plain'}}));a.download={fname};a.click()}};
</script></main></body></html>"""


def _submit_page(kind, title, sub, fields, checklist, fname, img=None):
    o = rd.OFFICIAL[kind]
    esc = _html.escape
    rows = ''.join(
        f'<div class="f"><b>{esc(k)}</b><div class="v{" todo" if str(v).startswith(("TO ", "TO-")) else ""}">{esc(str(v))}</div>'
        f'<button class="c" data-v="{esc(str(v))}">Copy</button></div>' for k, v in fields)
    checks = ''.join(f'<label><input type="checkbox"> {esc(c)}</label>' for c in checklist)
    txt = rd.as_text(title, fields, checklist, kind)
    page = SUBMIT_PAGE.format(title=esc(title), sub=esc(sub), reg=esc(o['name']), url=o['url'], how=esc(o['how']),
                              rows=rows, checks=checks, txt=json.dumps(txt), fname=json.dumps(fname),
                              img=f'<img src="{esc(img)}" alt="Evidence figure">' if img else '')
    resp = Response(page, mimetype='text/html')
    resp.headers['Cache-Control'] = 'no-store'
    return resp


@app.route('/submit/vsx/<tic>')
def submit_vsx(tic):
    f = rd.find_tess(tic)
    if not f:
        return Response('Unknown BK357 discovery', status=404)
    return _submit_page('vsx', f'{f["name"]}: new variable star', f.get('summary', ''), rd.vsx_fields(f),
                        rd.vsx_checklist(), f'VSX_draft_TIC{f["tic"]}.txt',
                        img=rd.SITE + f['images'][0] if f.get('images') else None)


@app.route('/submit/ctoi/<tic>/<period>')
def submit_ctoi(tic, period):
    try:
        s = rd.find_hunter_signal(tic, float(period))
    except ValueError:
        s = None
    if not s or s.get('class') != 'Independent Unverified Candidate':
        return Response('No BK-08 Independent Unverified Candidate with that TIC and period', status=404)
    return _submit_page('ctoi', f'TIC {s["tic"]}: planet candidate (P = {s["period"]:.4f} d)',
                        f'Independent Unverified Candidate from the BK-08 Discovery Hunter · '
                        f'{s.get("radius_earth") or "?"} R⊕ · {s.get("dist_pc")} pc away',
                        rd.ctoi_fields(s), rd.ctoi_checklist(), f'CTOI_draft_TIC{s["tic"]}.txt',
                        img=(rd.RAW + s['figure']) if s.get('figure') else None)


@app.route('/submit/tns/<oid>')
def submit_tns(oid):
    try:
        data = get_sky_scan()
    except Exception:
        data = {'objects': []}
    o = next((x for x in data['objects'] if x['oid'] == oid), None)
    if not o:
        return Response('Object not in the current Sky Scanner list', status=404)
    return _submit_page('tns', f'{o["oid"]}: TNS classification report', f'{o["hunt_label"]} · ZTF discovery',
                        rd.tns_fields(o), ['Obtain and reduce a classification spectrum.',
                                           'Confirm the object on TNS by cone search; use its TNS name.',
                                           'Classify with a standard tool (e.g. SNID / NGSF) and quote the match.'],
                        f'TNS_classification_{o["oid"]}.txt')

@app.route('/submit/zenodo/<kind>/<tic>', defaults={'period': None})
@app.route('/submit/zenodo/<kind>/<tic>/<period>')
def submit_zenodo(kind, tic, period):
    x = None
    if kind == 'tess':
        x = rd.find_tess(tic)
    elif kind == 'hunter' and period:
        try:
            x = rd.find_hunter_signal(tic, float(period))
        except ValueError:
            x = None
        if x and x.get('class') != 'Independent Unverified Candidate':
            x = None
    if not x:
        return Response('No BK357 find with that ID', status=404)
    meta = rd.zenodo_meta(kind, x)
    return _submit_page('zenodo', meta['metadata']['title'], 'A dated, citable public record of this BK357 find (DOI)',
                        rd.zenodo_fields(meta), rd.zenodo_checklist(), f'Zenodo_draft_TIC{tic}.txt',
                        img=meta['figures'][0] if meta['figures'] else None)

# ── Entry ───────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    from dotenv import load_dotenv
    load_dotenv()
    app.run(debug=True, port=5001)
