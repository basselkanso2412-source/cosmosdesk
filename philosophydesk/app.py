import json
import os
from datetime import date

from flask import Flask, Response, jsonify, render_template, request

from library_data import BOOKS, DAILY, EXPERIMENTS, FALLACIES, GLOSSARY, QUIZ, THINKERS, TIMELINE
from questions_data import QUESTIONS

app = Flask(__name__)

MODEL = 'claude-opus-5-5'

SYSTEM_PROMPT = (
    "You are the tutor on PhilosophyDesk, a reading site for curious non-specialists. "
    "Answer in plain, clear English with short paragraphs. Explain technical terms the first time you use them. "
    "When a question is contested, lay out the main positions fairly, give the strongest case for and against each, "
    "and name the philosophers who hold them. Say which view you find most persuasive only if asked, and say why. "
    "Do not invent quotations: quote only words you are confident are accurate, with their source; otherwise paraphrase. "
    "Where it helps, end with one question that invites the reader to think further, in the Socratic spirit. "
    "Keep answers under about 350 words unless the reader asks for more."
)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/questions')
def questions():
    return jsonify([{k: q[k] for k in ('slug', 'title', 'area', 'summary')} for q in QUESTIONS])


@app.route('/api/question/<slug>')
def question(slug):
    q = next((q for q in QUESTIONS if q['slug'] == slug), None)
    if not q:
        return jsonify({'error': 'Not found'}), 404
    exps = [e for e in EXPERIMENTS if e['id'] in q['experiments']]
    return jsonify({**q, 'experiment_details': exps})


@app.route('/api/thinkers')
def thinkers():
    return jsonify(THINKERS)


@app.route('/api/experiments')
def experiments():
    return jsonify(EXPERIMENTS)


@app.route('/api/fallacies')
def fallacies():
    return jsonify(FALLACIES)


@app.route('/api/timeline')
def timeline():
    return jsonify(TIMELINE)


@app.route('/api/glossary')
def glossary():
    return jsonify(sorted(GLOSSARY, key=lambda g: g['term'].lower()))


@app.route('/api/books')
def books():
    return jsonify(BOOKS)


@app.route('/api/quiz')
def quiz():
    return jsonify([{'q': item['q'], 'a': [{'text': t, 'scores': s} for t, s in item['a']]} for item in QUIZ])


@app.route('/api/today')
def today():
    day = date.today().timetuple().tm_yday
    t = DAILY[day % len(DAILY)]
    q = QUESTIONS[day % len(QUESTIONS)]
    e = EXPERIMENTS[day % len(EXPERIMENTS)]
    resp = jsonify({
        'quote': {'text': t['quote'], 'name': t['name'], 'source': t['source'], 'id': t['id']},
        'question': {k: q[k] for k in ('slug', 'title', 'summary')},
        'experiment': e,
    })
    resp.headers['Cache-Control'] = 'no-store'
    return resp


@app.route('/api/ask', methods=['POST'])
def ask():
    body = request.get_json(silent=True) or {}
    messages = [
        {'role': m['role'], 'content': str(m['content'])[:4000]}
        for m in body.get('messages', [])[-20:]
        if m.get('role') in ('user', 'assistant') and m.get('content')
    ]
    if not messages or messages[0]['role'] != 'user':
        return jsonify({'error': 'No question received.'}), 400

    try:
        if not (os.getenv('ANTHROPIC_API_KEY') or os.getenv('ANTHROPIC_AUTH_TOKEN')):
            raise RuntimeError('no credentials')
        import anthropic
        client = anthropic.Anthropic()
    except Exception:
        return jsonify({'error': 'The tutor is not configured. Set ANTHROPIC_API_KEY on the server.'}), 503

    def stream():
        try:
            # Server-side fallback: if the model declines, the API retries on a fallback model in the same call.
            with client.beta.messages.stream(
                model=MODEL,
                max_tokens=4000,
                system=SYSTEM_PROMPT,
                messages=messages,
                output_config={'effort': 'low'},
                betas=['server-side-fallback-2026-07-01'],
                extra_body={'fallbacks': 'default'},
            ) as s:
                for text in s.text_stream:
                    yield f'data: {json.dumps({"delta": text})}\n\n'
                final = s.get_final_message()
                if final.stop_reason == 'refusal':
                    yield f'data: {json.dumps({"delta": "(The tutor could not answer this one. Try rephrasing.)"})}\n\n'
        except Exception as e:
            yield f'data: {json.dumps({"delta": f"(Sorry, something went wrong: {type(e).__name__})"})}\n\n'
        yield 'data: [DONE]\n\n'

    return Response(stream(), mimetype='text/event-stream', headers={'Cache-Control': 'no-cache'})


if __name__ == '__main__':
    app.run(debug=True, port=int(os.getenv('PORT', 5050)))
