// PhilosophyDesk: a small hash-routed reader.
const main = document.getElementById('main');
const cache = {};

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const paras = (s) => String(s || '').split(/\n\n+/).map((p) => `<p>${esc(p)}</p>`).join('');

async function get(url) {
  if (cache[url]) return cache[url];
  const r = await fetch(url);
  if (!r.ok) throw new Error(r.status);
  return (cache[url] = await r.json());
}

function setPage(html, title) {
  main.innerHTML = html;
  document.title = title ? `${title} · PhilosophyDesk` : 'PhilosophyDesk: The Big Questions, Clearly Explained';
  window.scrollTo(0, 0);
  main.focus({ preventScroll: true });
}

function filterBar(values, current, attr = 'data-f') {
  return `<div class="filters" role="group" aria-label="Filter">${['All', ...values]
    .map((v) => `<button ${attr}="${esc(v)}" aria-pressed="${v === current}">${esc(v)}</button>`).join('')}</div>`;
}

// ── Views ────────────────────────────────────────────────────────────────────

const views = {
  async today() {
    const d = await get('/api/today');
    const e = d.experiment;
    setPage(`
      <p class="kicker">Today on PhilosophyDesk</p>
      <h1>Think slowly about big things.</h1>
      <p class="lede">The great questions of philosophy, explained clearly and fairly. Each topic sets out the main positions with the best case for and against, so you can make up your own mind.</p>
      <figure class="quote-block">
        <blockquote>“${esc(d.quote.text)}”</blockquote>
        <cite>${esc(d.quote.name)}, ${esc(d.quote.source)}</cite>
      </figure>
      <h2>Today's question</h2>
      <a class="card" href="#question/${esc(d.question.slug)}"><h3>${esc(d.question.title)}</h3><p>${esc(d.question.summary)}</p></a>
      <h2>Today's thought experiment</h2>
      <div class="card"><p class="kicker">${esc(e.topic)}</p><h3>${esc(e.title)}</h3><p class="meta">${esc(e.by)}</p>
        <p>${esc(e.setup)}</p><p><strong>${esc(e.question)}</strong></p></div>
      <h2>Where to start</h2>
      <a class="card" href="#questions"><h3>The Big Questions</h3><p>Ten questions, from free will to justice, each with the main answers laid side by side.</p></a>
      <a class="card" href="#quiz"><h3>Which thinker are you?</h3><p>Eight quick questions to find the philosophers you already agree with.</p></a>
      <a class="card" href="#ask"><h3>Ask a tutor</h3><p>Talk any idea through with an AI tutor that explains, compares positions and asks you questions back.</p></a>
    `);
  },

  async questions() {
    const qs = await get('/api/questions');
    setPage(`
      <h1>The Big Questions</h1>
      <p class="lede">Each question shows the main positions, the strongest reasons for and against them, and where to read more.</p>
      ${qs.map((q) => `<a class="card" href="#question/${esc(q.slug)}"><p class="kicker">${esc(q.area)}</p><h3>${esc(q.title)}</h3><p>${esc(q.summary)}</p></a>`).join('')}
    `, 'Big Questions');
  },

  async question(slug) {
    const q = await get(`/api/question/${encodeURIComponent(slug)}`);
    setPage(`
      <a class="back" href="#questions">← All questions</a>
      <p class="kicker">${esc(q.area)}</p>
      <h1>${esc(q.title)}</h1>
      <p class="lede">${esc(q.summary)}</p>
      ${paras(q.intro)}
      <h2>The main positions</h2>
      ${q.positions.map((p) => `
        <section class="card position">
          <h3>${esc(p.name)}</h3>
          <p>${esc(p.view)}</p>
          <div class="pc"><div class="for"><strong>The case for</strong>${esc(p.for)}</div>
          <div class="against"><strong>The case against</strong>${esc(p.against)}</div></div>
          <p class="meta">Held by: ${p.thinkers.map(esc).join(', ')}</p>
        </section>`).join('')}
      ${q.experiment_details.length ? `<h2>Thought experiments</h2>${q.experiment_details.map((e) => `
        <div class="card"><h3>${esc(e.title)}</h3><p class="meta">${esc(e.by)}</p><p>${esc(e.setup)}</p>
        <p><strong>${esc(e.question)}</strong></p><p class="small">${esc(e.takeaway)}</p></div>`).join('')}` : ''}
      <h2>Start reading</h2>
      <p>${esc(q.start_with)}</p>
      <p><a class="btn primary" href="#ask" data-ask="${esc(q.title)}">Discuss this with the tutor →</a></p>
    `, q.title);
  },

  async thinkers(_, state = { era: 'All' }) {
    const all = await get('/api/thinkers');
    const eras = [...new Set(all.map((t) => t.era))];
    const list = state.era === 'All' ? all : all.filter((t) => t.era === state.era);
    setPage(`
      <h1>Thinkers</h1>
      <p class="lede">${all.length} philosophers from China, India, Greece, the Islamic world, Europe and beyond: what they argued, in a few lines.</p>
      ${filterBar(eras, state.era)}
      ${list.map((t) => `
        <article class="card" id="t-${esc(t.id)}">
          <h3>${esc(t.name)}</h3>
          <p class="meta">${esc(t.years)} · ${esc(t.school)}</p>
          <p>${esc(t.idea)}</p>
          ${t.quote ? `<p><em>“${esc(t.quote)}”</em><br><span class="meta">${esc(t.source)}</span></p>` : ''}
          <p class="meta">Read first: ${esc(t.read)}</p>
        </article>`).join('')}
    `, 'Thinkers');
    main.querySelectorAll('[data-f]').forEach((b) => b.onclick = () => views.thinkers(null, { era: b.dataset.f }));
  },

  async experiments(_, state = { topic: 'All' }) {
    const all = await get('/api/experiments');
    const topics = [...new Set(all.map((e) => e.topic))];
    const list = state.topic === 'All' ? all : all.filter((e) => e.topic === state.topic);
    setPage(`
      <h1>Thought Experiments</h1>
      <p class="lede">Imaginary scenarios that test our ideas. Read the setup, answer the question for yourself, then open the takeaway.</p>
      ${filterBar(topics, state.topic)}
      ${list.map((e) => `
        <article class="card">
          <p class="kicker">${esc(e.topic)}</p>
          <h3>${esc(e.title)}</h3>
          <p class="meta">${esc(e.by)}</p>
          <p>${esc(e.setup)}</p>
          <p><strong>${esc(e.question)}</strong></p>
          <details><summary class="meta" style="cursor:pointer">Show the takeaway</summary><p class="small" style="margin-top:8px">${esc(e.takeaway)}</p></details>
        </article>`).join('')}
    `, 'Thought Experiments');
    main.querySelectorAll('[data-f]').forEach((b) => b.onclick = () => views.experiments(null, { topic: b.dataset.f }));
  },

  async fallacies() {
    const all = await get('/api/fallacies');
    setPage(`
      <h1>Fallacies</h1>
      <p class="lede">Common mistakes in reasoning: how to spot them in others, and in yourself.</p>
      ${all.map((f) => `
        <details class="card"><summary><h3>${esc(f.name)}</h3></summary>
          <p>${esc(f.what)}</p>
          <p class="small"><strong>Example:</strong> ${esc(f.example)}</p>
          <p class="small"><strong>What to do instead:</strong> ${esc(f.fix)}</p>
        </details>`).join('')}
    `, 'Fallacies');
  },

  async timeline() {
    const all = await get('/api/timeline');
    setPage(`
      <h1>Timeline</h1>
      <p class="lede">Twenty-six centuries of philosophy, in key moments.</p>
      <ol class="timeline">${all.map((t) => `<li><span class="yr">${esc(t.year)}</span>${esc(t.event)}</li>`).join('')}</ol>
    `, 'Timeline');
  },

  async glossary(_, state = { q: '' }) {
    const all = await get('/api/glossary');
    const render = (q) => all.filter((g) => (g.term + ' ' + g.def).toLowerCase().includes(q.toLowerCase()))
      .map((g) => `<dt>${esc(g.term)}</dt><dd>${esc(g.def)}</dd>`).join('') || '<p class="meta">No matching terms.</p>';
    setPage(`
      <h1>Glossary</h1>
      <p class="lede">Key terms in plain English.</p>
      <input type="search" id="gq" placeholder="Search terms…" aria-label="Search the glossary" value="${esc(state.q)}">
      <dl class="gloss" id="gl">${render(state.q)}</dl>
    `, 'Glossary');
    document.getElementById('gq').oninput = (ev) => { document.getElementById('gl').innerHTML = render(ev.target.value); };
  },

  async books() {
    const all = await get('/api/books');
    const levels = [...new Set(all.map((b) => b.level))];
    setPage(`
      <h1>Reading List</h1>
      <p class="lede">Good places to start, then primary texts, then deeper dives.</p>
      ${levels.map((l) => `<h2>${esc(l)}</h2>${all.filter((b) => b.level === l).map((b) => `
        <div class="card"><h3>${esc(b.title)}</h3><p class="meta">${esc(b.author)}</p><p class="small">${esc(b.why)}</p></div>`).join('')}`).join('')}
    `, 'Reading List');
  },

  async quiz() {
    const [qs, thinkers] = await Promise.all([get('/api/quiz'), get('/api/thinkers')]);
    setPage(`
      <h1>Which thinker are you?</h1>
      <p class="lede">Answer eight questions with your honest first instinct. There are no wrong answers.</p>
      <form id="quiz">
        ${qs.map((q, i) => `
          <fieldset class="quiz-q" style="border:0;padding:0;margin:0 0 24px">
            <legend><h3>${i + 1}. ${esc(q.q)}</h3></legend>
            <div class="opts">${q.a.map((a, j) => `<label><input type="radio" name="q${i}" value="${j}" required> <span>${esc(a.text)}</span></label>`).join('')}</div>
          </fieldset>`).join('')}
        <button class="btn primary" type="submit">See my results</button>
      </form>
      <div id="quiz-result" aria-live="polite"></div>
    `, 'Which Thinker?');
    document.getElementById('quiz').onsubmit = (ev) => {
      ev.preventDefault();
      const score = {};
      qs.forEach((q, i) => {
        const v = ev.target[`q${i}`].value;
        Object.entries(q.a[v].scores).forEach(([k, n]) => { score[k] = (score[k] || 0) + n; });
      });
      const top = Object.entries(score).sort((a, b) => b[1] - a[1]).slice(0, 3)
        .map(([id]) => thinkers.find((t) => t.id === id)).filter(Boolean);
      document.getElementById('quiz-result').innerHTML = `
        <h2>Your closest thinkers</h2>
        ${top.map((t, i) => `<div class="card"><p class="kicker">${i === 0 ? 'Closest match' : 'Also close'}</p><h3>${esc(t.name)}</h3>
          <p class="meta">${esc(t.years)} · ${esc(t.school)}</p><p>${esc(t.idea)}</p><p class="meta">Read first: ${esc(t.read)}</p></div>`).join('')}
        <p class="small">This is a light starting point, not a verdict. Most people agree with different thinkers on different questions.</p>`;
      document.getElementById('quiz-result').scrollIntoView({ behavior: 'smooth' });
    };
  },

  ask(_, state = {}) {
    const history = views.ask.history || (views.ask.history = []);
    const suggestions = ['What is the difference between Stoicism and Epicureanism?', 'Explain Kant\'s categorical imperative simply.', 'Is the trolley problem actually useful?', 'What would Camus say to someone who feels life is pointless?'];
    setPage(`
      <h1>Ask a Tutor</h1>
      <p class="lede">Talk through any philosophical idea. The tutor explains in plain English, sets out competing views fairly and may ask you a question back.</p>
      <div class="chat" id="chat" aria-live="polite">${history.map((m) => `<div class="msg ${m.role}">${esc(m.content)}</div>`).join('')}</div>
      ${history.length ? '' : `<div class="suggest">${suggestions.map((s) => `<button class="btn" data-s="${esc(s)}">${esc(s)}</button>`).join('')}</div>`}
      <form class="ask-form" id="ask-form">
        <label for="ask-input" class="meta">Your question</label>
        <textarea id="ask-input" rows="3" placeholder="For example: Can we be good without God?">${esc(state.prefill || '')}</textarea>
        <div class="row">${history.length ? '<button type="button" class="btn" id="ask-clear">Start over</button>' : ''}<button class="btn primary" type="submit">Ask</button></div>
      </form>
      <p class="meta">Answers are written by AI and can be wrong. Check important claims against the sources.</p>
    `, 'Ask a Tutor');
    const input = document.getElementById('ask-input');
    main.querySelectorAll('[data-s]').forEach((b) => b.onclick = () => { input.value = b.dataset.s; input.focus(); });
    const clear = document.getElementById('ask-clear');
    if (clear) clear.onclick = () => { views.ask.history = []; views.ask(); };
    input.onkeydown = (ev) => { if (ev.key === 'Enter' && !ev.shiftKey) { ev.preventDefault(); document.getElementById('ask-form').requestSubmit(); } };
    document.getElementById('ask-form').onsubmit = async (ev) => {
      ev.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      input.value = '';
      history.push({ role: 'user', content: text });
      const chat = document.getElementById('chat');
      main.querySelector('.suggest')?.remove();
      chat.insertAdjacentHTML('beforeend', `<div class="msg user">${esc(text)}</div><div class="msg assistant">…</div>`);
      const out = chat.lastElementChild;
      out.scrollIntoView({ block: 'nearest' });
      let answer = '';
      try {
        const r = await fetch('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ messages: history }) });
        if (!r.ok) { const e = await r.json().catch(() => ({})); throw new Error(e.error || `Error ${r.status}`); }
        const reader = r.body.getReader();
        const dec = new TextDecoder();
        let buf = '';
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          buf += dec.decode(value, { stream: true });
          const lines = buf.split('\n');
          buf = lines.pop();
          for (const line of lines) {
            if (!line.startsWith('data: ')) continue;
            const data = line.slice(6);
            if (data === '[DONE]') continue;
            answer += JSON.parse(data).delta || '';
            out.textContent = answer;
          }
        }
      } catch (err) {
        answer = answer || `Sorry, the tutor is unavailable right now. (${err.message})`;
        out.textContent = answer;
      }
      history.push({ role: 'assistant', content: answer });
    };
  },
};

// ── Router ───────────────────────────────────────────────────────────────────

async function route() {
  const [name, arg] = (location.hash.slice(1) || 'today').split('/');
  const view = views[name] ? name : 'today';
  document.querySelectorAll('.nav a').forEach((a) => {
    const target = a.getAttribute('href').slice(1);
    a.classList.toggle('active', target === view || (view === 'question' && target === 'questions'));
  });
  document.getElementById('nav').classList.remove('open');
  try {
    await views[view](decodeURIComponent(arg || ''), view === 'ask' ? { prefill: route.prefill } : undefined);
    route.prefill = '';
  } catch (e) {
    setPage('<h1>Not found</h1><p>That page does not exist. <a href="#today">Go to today\'s page</a>.</p>');
  }
}

document.addEventListener('click', (ev) => {
  const a = ev.target.closest('[data-ask]');
  if (a) route.prefill = `I'd like to discuss: ${a.dataset.ask}`;
});
document.querySelector('.menu-btn').onclick = (ev) => {
  const nav = document.getElementById('nav');
  nav.classList.toggle('open');
  ev.currentTarget.setAttribute('aria-expanded', nav.classList.contains('open'));
};
window.addEventListener('hashchange', route);
route();
