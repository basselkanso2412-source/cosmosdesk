'use strict';

// ── Landing Page ───────────────────────────────────────────────────────────
(function initLanding() {
  const canvas = document.getElementById('landing-stars');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');

  let stars = [], comets = [], t = 0;

  // Static black holes (rx/ry = fraction of canvas size)
  const blackHoles = [
    { rx: 0.04,  ry: 0.88, size: 52 },
    { rx: 0.96,  ry: 0.10, size: 42 },
  ];

  // Neutron stars
  const neutronStars = [
    { rx: 0.93, ry: 0.72, angle: 0 },
    { rx: 0.07, ry: 0.20, angle: Math.PI / 3 },
  ];

  function resize() {
    canvas.width  = window.innerWidth;
    canvas.height = window.innerHeight;
    stars = Array.from({ length: 300 }, () => ({
      x:  Math.random() * canvas.width,
      y:  Math.random() * canvas.height,
      r:  Math.random() * 1.4 + 0.2,
      a:  Math.random(),
      da: (Math.random() - 0.5) * 0.005,
      vx: (Math.random() - 0.5) * 0.06,
      vy: (Math.random() - 0.5) * 0.06,
    }));
  }

  function spawnComet() {
    const fromTop = Math.random() < 0.6;
    let x, y;
    if (fromTop) { x = Math.random() * canvas.width; y = -30; }
    else         { x = -30; y = Math.random() * canvas.height * 0.6; }
    const angle = Math.PI / 4 + (Math.random() - 0.5) * 0.4;
    const speed = 4 + Math.random() * 4;
    comets.push({
      x, y,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      length: 100 + Math.random() * 120,
      maxAge: 160 + Math.random() * 80,
      age: 0,
    });
  }

  function drawStars() {
    for (const s of stars) {
      s.x += s.vx; s.y += s.vy;
      s.a += s.da;
      if (s.a > 1)  { s.a = 1;  s.da *= -1; }
      if (s.a < 0)  { s.a = 0;  s.da *= -1; }
      if (s.x < 0)  s.x = canvas.width;
      if (s.x > canvas.width)  s.x = 0;
      if (s.y < 0)  s.y = canvas.height;
      if (s.y > canvas.height) s.y = 0;
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(220,230,255,${s.a * 0.75})`;
      ctx.fill();
    }
  }

  function drawComets() {
    if (Math.random() < 0.004 && comets.length < 3) spawnComet();
    comets = comets.filter(c => c.age < c.maxAge);
    for (const c of comets) {
      c.x += c.vx; c.y += c.vy; c.age++;
      const life = 1 - c.age / c.maxAge;
      const spd  = Math.hypot(c.vx, c.vy);
      const tx   = c.x - (c.vx / spd) * c.length;
      const ty   = c.y - (c.vy / spd) * c.length;
      const grad = ctx.createLinearGradient(tx, ty, c.x, c.y);
      grad.addColorStop(0,   'rgba(255,255,255,0)');
      grad.addColorStop(0.75, `rgba(180,220,255,${life * 0.45})`);
      grad.addColorStop(1,    `rgba(255,255,255,${life * 0.9})`);
      ctx.beginPath();
      ctx.moveTo(tx, ty); ctx.lineTo(c.x, c.y);
      ctx.strokeStyle = grad; ctx.lineWidth = 1.8; ctx.stroke();
      const hg = ctx.createRadialGradient(c.x, c.y, 0, c.x, c.y, 9);
      hg.addColorStop(0, `rgba(255,255,255,${life * 0.9})`);
      hg.addColorStop(1, 'rgba(255,255,255,0)');
      ctx.beginPath(); ctx.arc(c.x, c.y, 9, 0, Math.PI * 2);
      ctx.fillStyle = hg; ctx.fill();
    }
  }

  function drawBlackHoles() {
    for (const bh of blackHoles) {
      const x = bh.rx * canvas.width;
      const y = bh.ry * canvas.height;
      const r = bh.size;
      // Outer gravitational glow
      const og = ctx.createRadialGradient(x, y, r * 0.9, x, y, r * 4.5);
      og.addColorStop(0, 'rgba(100,0,160,0.18)');
      og.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.beginPath(); ctx.arc(x, y, r * 4.5, 0, Math.PI * 2);
      ctx.fillStyle = og; ctx.fill();
      // Accretion disk (squashed ellipse, slowly rotating)
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(t * 0.0008 + bh.rx * 3);
      ctx.scale(1, 0.25);
      const dg = ctx.createRadialGradient(0, 0, r * 0.85, 0, 0, r * 2.4);
      dg.addColorStop(0,   'rgba(255,100,0,0)');
      dg.addColorStop(0.35,'rgba(255,160,30,0.38)');
      dg.addColorStop(0.65,'rgba(255,70,0,0.22)');
      dg.addColorStop(1,   'rgba(200,30,0,0)');
      ctx.beginPath(); ctx.arc(0, 0, r * 2.4, 0, Math.PI * 2);
      ctx.fillStyle = dg; ctx.fill();
      ctx.restore();
      // Event horizon
      const eh = ctx.createRadialGradient(x, y, 0, x, y, r);
      eh.addColorStop(0,   'rgba(0,0,0,1)');
      eh.addColorStop(0.88,'rgba(0,0,0,1)');
      eh.addColorStop(1,   'rgba(5,0,15,0)');
      ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fillStyle = eh; ctx.fill();
      // Photon ring
      ctx.beginPath(); ctx.arc(x, y, r + 1.5, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(255,150,40,0.28)'; ctx.lineWidth = 2; ctx.stroke();
    }
  }

  function drawNeutronStars() {
    for (const ns of neutronStars) {
      const x = ns.rx * canvas.width;
      const y = ns.ry * canvas.height;
      ns.angle += 0.045;
      const pulse = 0.5 + 0.5 * Math.sin(t * 0.09);
      const cr    = 4 + pulse * 2;
      // Pulsar jets
      for (let i = 0; i < 2; i++) {
        const ja = ns.angle + i * Math.PI;
        const jl = 70 + pulse * 35;
        const jx = x + Math.cos(ja) * jl;
        const jy = y + Math.sin(ja) * jl;
        const jg = ctx.createLinearGradient(x, y, jx, jy);
        jg.addColorStop(0, `rgba(140,210,255,${0.65 * pulse})`);
        jg.addColorStop(1,  'rgba(80,180,255,0)');
        ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(jx, jy);
        ctx.strokeStyle = jg; ctx.lineWidth = 1.5; ctx.stroke();
      }
      // Magnetosphere halo
      const mg = ctx.createRadialGradient(x, y, cr, x, y, 32);
      mg.addColorStop(0, `rgba(100,200,255,${0.28 * pulse})`);
      mg.addColorStop(1,  'rgba(40,90,255,0)');
      ctx.beginPath(); ctx.arc(x, y, 32, 0, Math.PI * 2);
      ctx.fillStyle = mg; ctx.fill();
      // Core
      const cg = ctx.createRadialGradient(x, y, 0, x, y, cr);
      cg.addColorStop(0, `rgba(255,255,255,${0.92 + pulse * 0.08})`);
      cg.addColorStop(0.5,'rgba(160,225,255,0.85)');
      cg.addColorStop(1,  'rgba(80,150,255,0)');
      ctx.beginPath(); ctx.arc(x, y, cr, 0, Math.PI * 2);
      ctx.fillStyle = cg; ctx.fill();
    }
  }

  function draw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    t++;
    drawStars();
    drawBlackHoles();
    drawNeutronStars();
    drawComets();
    requestAnimationFrame(draw);
  }

  // Landing phrase rotator
  let lCurrent = 0;
  const lPhrases = document.querySelectorAll('.landing-phrase');
  const lDots    = document.querySelectorAll('.landing-dot');
  if (lPhrases.length) {
    lPhrases[0].classList.add('active');
    lDots[0]?.classList.add('active');
    setInterval(() => {
      lPhrases[lCurrent].classList.remove('active');
      lDots[lCurrent]?.classList.remove('active');
      lCurrent = (lCurrent + 1) % lPhrases.length;
      lPhrases[lCurrent].classList.add('active');
      lDots[lCurrent]?.classList.add('active');
    }, 3500);
  }

  window.addEventListener('resize', resize);
  resize();
  draw();
})();

function enterApp() {
  const landing = document.getElementById('landing-page');
  const app     = document.getElementById('app');
  landing.classList.add('fade-out');
  setTimeout(() => {
    landing.style.display = 'none';
    app.classList.add('visible');
  }, 680);
}

// ── State ──────────────────────────────────────────────────────────────────
const state = {
  tab:           'home',
  newsCategory:  'all',
  newsLoaded:    false,
  topicsLoaded:  false,
  timelineLoaded: false,
  chatHistory:   [],
  chatStreaming:  false,
  chatPersona:   'default',
};

const CAT_COLORS = {
  quantum:      'var(--quantum)',
  astronomy:    'var(--astronomy)',
  cosmology:    'var(--cosmology)',
  astrophysics: 'var(--astrophysics)',
  evolution:    'var(--evolution)',
  reason:       'var(--reason)',
  general:      'var(--general)',
};

const CAT_LABELS = {
  quantum:      'Quantum',
  astronomy:    'Astronomy',
  cosmology:    'Cosmology',
  astrophysics: 'Astrophysics',
  evolution:    'Evolution',
  reason:       'Reason',
  general:      'General',
};

// ── Tab Navigation ─────────────────────────────────────────────────────────
function switchTab(tab) {
  state.tab = tab;
  // Close the mobile nav menu on selection
  const headerEl = document.querySelector('header');
  if (headerEl) headerEl.classList.remove('nav-open');
  document.getElementById('nav-toggle')?.setAttribute('aria-expanded', 'false');
  window.scrollTo(0, 0);
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  const panel = document.getElementById(tab + '-panel');
  const btn   = document.getElementById('nav-' + tab);
  if (panel) panel.classList.add('active');
  if (btn)   btn.classList.add('active');

  if (tab === 'home')          initHome();
  if (tab === 'news')          initNews();
  if (tab === 'topics')        initTopics();
  if (tab === 'timeline')      initTimeline();
  if (tab === 'freethinkers')  initFreethinkers();
  if (tab === 'glossary')      initGlossary();
  if (tab === 'library')       initLibrary();
  if (tab === 'chat')          initChat();
  if (tab === 'events')        initEvents();
  if (tab === 'debunked')      initDebunked();
  if (tab === 'scale')         initScale();
  if (tab === 'finetune')      initFineTune();
  if (tab === 'exo')         { initExo(); initHunter(); }
  if (tab === 'sky')           initSky();
  if (tab === 'tess')          initTess();
  if (tab === 'media')         initMedia();
  if (tab === 'articles')      initArticles();
  if (tab === 'fallacies')     initFallacies();
  if (tab === 'vsscript')      initVsScript();
  if (tab === 'args')          initArgs();
  if (tab === 'debate')        initDebatePanel();
}

// ── Home Tab ───────────────────────────────────────────────────────────────
async function initHome() {
  initStarfield();
  loadDailyFact();
  loadOnThisDay();
  loadQuoteOfDay();
  loadFeaturedTopics();
  loadMiniNews();
  initHeroSearch();
  initCompositionBars();
}

async function loadOnThisDay() {
  const el = document.getElementById('otd-text');
  if (!el) return;
  try {
    const r = await fetch('/api/on_this_day');
    const d = await r.json();
    el.textContent = d.event;
  } catch (_) {}
}

// Atheist Quote of the Day — rotates daily from STATIC_QUOTES (client-side)
function loadQuoteOfDay() {
  const el = document.getElementById('qod-text');
  if (!el) return;
  const pool = STATIC_QUOTES.filter(q => q.author !== 'Fact-check note');
  const now = new Date();
  const start = new Date(now.getFullYear(), 0, 0);
  const dayOfYear = Math.floor((now - start) / 86400000);
  const q = pool[dayOfYear % pool.length];
  el.textContent = '“' + q.text + '”';
  const authEl = document.getElementById('qod-author');
  if (authEl) authEl.textContent = '— ' + q.author;
}

async function loadDailyFact() {
  const el = document.getElementById('fact-text');
  if (!el) return;
  try {
    const today = new Date().toISOString().slice(0, 10);
    const r = await fetch('/api/daily_fact?d=' + today, { cache: 'no-store' });
    const d = await r.json();
    el.textContent = d.fact;
    const cat = d.category;
    const banner = document.querySelector('.fact-banner');
    if (banner) banner.style.borderColor = `color-mix(in srgb, ${CAT_COLORS[cat] || 'var(--cosmology)'} 40%, transparent)`;
  } catch (_) {}
}

async function loadFeaturedTopics() {
  const el = document.getElementById('featured-topics');
  if (!el) return;
  try {
    const r = await fetch('/api/topics');
    const topics = await r.json();
    if (!allTopicsCache) allTopicsCache = topics;
    const featured = topics.slice(0, 6);
    el.innerHTML = featured.map(topicCardHTML).join('');
    el.querySelectorAll('.topic-card').forEach(c => {
      c.addEventListener('click', () => openTopic(c.dataset.slug));
    });
  } catch (_) {
    el.innerHTML = '<div class="empty-state">Could not load topics.</div>';
  }
}

async function loadMiniNews() {
  const el = document.getElementById('mini-news');
  if (!el) return;
  try {
    const r = await fetch('/api/news?category=all');
    const sources = await r.json();
    const all = sources.flatMap(s => s.articles || []);
    all.sort((a, b) => b.timestamp - a.timestamp);
    const top = all.slice(0, 5);
    el.innerHTML = top.map(a => {
      const color = CAT_COLORS[a.category] || 'var(--general)';
      return `<a class="news-mini" href="${escHtml(a.url)}" target="_blank" rel="noopener" style="--cat-color:${color}">
        <div class="news-mini-cat"></div>
        <div>
          <div class="news-mini-title">${escHtml(a.title)}</div>
          <div class="news-mini-meta">${escHtml(a.source)} · ${timeAgo(a.timestamp)}</div>
        </div>
      </a>`;
    }).join('');
  } catch (_) {}
}

// ── Starfield Canvas ───────────────────────────────────────────────────────
function initStarfield() {
  const canvas = document.getElementById('starfield');
  if (!canvas || canvas._init) return;
  canvas._init = true;
  const ctx = canvas.getContext('2d');
  let stars = [];
  let raf;

  function resize() {
    canvas.width  = window.innerWidth;
    canvas.height = window.innerHeight;
    stars = Array.from({ length: 200 }, () => ({
      x:  Math.random() * canvas.width,
      y:  Math.random() * canvas.height,
      r:  Math.random() * 1.2 + 0.2,
      a:  Math.random(),
      da: (Math.random() - 0.5) * 0.004,
      vx: (Math.random() - 0.5) * 0.08,
      vy: (Math.random() - 0.5) * 0.08,
    }));
  }

  function draw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (const s of stars) {
      s.x  += s.vx;
      s.y  += s.vy;
      s.a  += s.da;
      if (s.a > 1) { s.a = 1; s.da *= -1; }
      if (s.a < 0) { s.a = 0; s.da *= -1; }
      if (s.x < 0)  s.x = canvas.width;
      if (s.x > canvas.width)  s.x = 0;
      if (s.y < 0)  s.y = canvas.height;
      if (s.y > canvas.height) s.y = 0;
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(220,230,255,${s.a * 0.7})`;
      ctx.fill();
    }
    raf = requestAnimationFrame(draw);
  }

  window.addEventListener('resize', resize);
  resize();
  draw();
}

// ── News Tab ───────────────────────────────────────────────────────────────
async function initNews() {
  if (!document.getElementById('news-panel').dataset.init) {
    renderNewsFilters();
    document.getElementById('news-panel').dataset.init = '1';
  }
  loadNews(state.newsCategory);
}

function renderNewsFilters() {
  const bar = document.getElementById('news-filter-bar');
  if (!bar) return;
  const cats = [
    { id: 'all',          label: 'All',          color: '#94a3b8' },
    { id: 'quantum',      label: 'Quantum',       color: 'var(--quantum)' },
    { id: 'astronomy',    label: 'Astronomy',     color: 'var(--astronomy)' },
    { id: 'cosmology',    label: 'Cosmology',     color: 'var(--cosmology)' },
    { id: 'astrophysics', label: 'Astrophysics',  color: 'var(--astrophysics)' },
    { id: 'evolution',    label: 'Evolution',     color: 'var(--evolution)' },
    { id: 'general',      label: 'General',       color: 'var(--general)' },
  ];
  bar.innerHTML = cats.map(c => `
    <button class="filter-btn ${c.id === state.newsCategory ? 'active' : ''}"
      data-cat="${c.id}" style="--active-color:${c.color}"
      onclick="setNewsCategory('${c.id}')">${c.label}</button>
  `).join('');
}

function setNewsCategory(cat) {
  state.newsCategory = cat;
  document.querySelectorAll('.filter-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.cat === cat);
  });
  loadNews(cat);
}

async function loadNews(category = 'all') {
  const container = document.getElementById('news-sources');
  if (!container) return;
  container.innerHTML = skeletonNewsHTML();
  try {
    const r = await fetch(`/api/news?category=${category}`);
    const sources = await r.json();
    const hasAny = sources.some(s => s.articles && s.articles.length > 0);
    if (!hasAny) {
      container.innerHTML = `<div class="empty-state"><div class="empty-icon">📡</div>No articles found for this category. Try refreshing.</div>`;
      return;
    }
    container.innerHTML = sources.map(s => renderSource(s)).join('');
    container.querySelectorAll('a.article-card').forEach(c => {
      const cat = c.dataset.cat;
      if (cat) c.style.setProperty('--cat-color', CAT_COLORS[cat] || 'var(--general)');
    });
  } catch (e) {
    container.innerHTML = `<div class="empty-state"><div class="empty-icon">⚠️</div>Failed to load news. Is the server running?</div>`;
  }
}

function renderSource(source) {
  if (!source.articles || source.articles.length === 0) return '';
  return `
    <div class="source-section">
      <div class="source-header">
        <span class="source-name">${escHtml(source.source)}</span>
        <span class="source-count">${source.articles.length} articles</span>
        ${source.error ? `<span class="source-error">⚠ ${escHtml(source.error)}</span>` : ''}
      </div>
      <div class="articles-list">
        ${source.articles.map(articleCardHTML).join('')}
      </div>
    </div>`;
}

function articleCardHTML(a) {
  const color = CAT_COLORS[a.category] || 'var(--general)';
  return `<a class="article-card" href="${escHtml(a.url)}" target="_blank" rel="noopener"
      data-cat="${escHtml(a.category)}" style="--cat-color:${color}">
    <div class="article-title">${escHtml(a.title)}</div>
    ${a.summary ? `<div class="article-summary">${escHtml(truncate(a.summary, 120))}</div>` : ''}
    <div class="article-meta">
      <span class="article-cat">${CAT_LABELS[a.category] || 'General'}</span>
      <span class="article-time">${timeAgo(a.timestamp)}</span>
    </div>
  </a>`;
}

function skeletonNewsHTML() {
  return `<div class="source-section">
    <div class="articles-list">
      ${Array(6).fill('<div class="skeleton" style="height:100px"></div>').join('')}
    </div>
  </div>`;
}

// ── Topics Tab ─────────────────────────────────────────────────────────────
let allTopicsCache = null;

async function initTopics() {
  if (state.topicsLoaded) return;
  state.topicsLoaded = true;
  const el = document.getElementById('topics-grid-main');
  if (!el) return;
  el.innerHTML = Array(8).fill('<div class="skeleton" style="height:180px; border-radius:16px"></div>').join('');
  try {
    const r = await fetch('/api/topics');
    const topics = await r.json();
    allTopicsCache = topics;
    renderTopicsFilter(topics);
    el.innerHTML = topics.map(topicCardHTML).join('');
    el.querySelectorAll('.topic-card').forEach(c => {
      c.addEventListener('click', () => openTopic(c.dataset.slug));
    });
    const search = document.getElementById('topics-search');
    if (search) search.addEventListener('input', () => searchTopics(search.value));
  } catch (_) {
    el.innerHTML = '<div class="empty-state">Could not load topics.</div>';
  }
}

function searchTopics(query) {
  const q = query.trim().toLowerCase();
  document.querySelectorAll('#topics-grid-main .topic-card').forEach(c => {
    const text = c.textContent.toLowerCase();
    c.style.display = (!q || text.includes(q)) ? '' : 'none';
  });
}

function renderTopicsFilter(topics) {
  const bar = document.getElementById('topics-filter-bar');
  if (!bar) return;
  const cats = ['all', 'cosmology', 'astrophysics', 'quantum', 'evolution', 'reason'];
  const labels = { all: 'All', cosmology: 'Cosmology', astrophysics: 'Astrophysics', quantum: 'Quantum Physics', evolution: 'Evolution', reason: 'Science & Reason' };
  bar.innerHTML = cats.map(c => `
    <button class="filter-btn ${c === 'all' ? 'active' : ''}"
      data-cat="${c}" style="--active-color:${CAT_COLORS[c] || '#94a3b8'}"
      onclick="filterTopics('${c}')">${labels[c]}</button>
  `).join('');
}

function filterTopics(cat) {
  document.querySelectorAll('#topics-filter-bar .filter-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.cat === cat);
  });
  const cards = document.querySelectorAll('#topics-grid-main .topic-card');
  cards.forEach(c => {
    c.style.display = (cat === 'all' || c.dataset.cat === cat) ? '' : 'none';
  });
}

function topicCardHTML(t) {
  const color = CAT_COLORS[t.category] || 'var(--quantum)';
  const hasVs = !!t.vs_religion;
  return `<div class="topic-card" data-slug="${escHtml(t.slug)}" data-cat="${escHtml(t.category)}"
      style="--card-color:${color}">
    <div class="topic-card-header">
      <span class="topic-icon">${t.icon || '🔬'}</span>
      <span class="topic-cat-badge">${CAT_LABELS[t.category] || t.category}</span>
    </div>
    <div class="topic-title">${escHtml(t.title)}</div>
    <div class="topic-sub">${escHtml(t.subtitle || '')}</div>
    <div class="topic-summary">${escHtml(t.summary || '')}</div>
    ${hasVs ? `<div class="topic-vs">⚔️ vs Religious Claim</div>` : ''}
  </div>`;
}

// ── Topic Modal ────────────────────────────────────────────────────────────
async function openTopic(slug) {
  const overlay = document.getElementById('modal-overlay');
  const body    = document.getElementById('modal-inner');
  overlay.classList.add('open');
  document.body.style.overflow = 'hidden';
  setTimeout(initModalProgress, 80);
  body.innerHTML = `<div class="modal-hero" style="padding:60px"><div class="skeleton" style="height:200px; border-radius:12px"></div></div>`;

  try {
    const r = await fetch('/api/topic/' + slug);
    const t = await r.json();
    body.innerHTML = renderTopicModal(t);
  } catch (_) {
    body.innerHTML = `<div style="padding:40px; color:var(--tx2)">Failed to load topic.</div>`;
  }
}

function renderTopicModal(t) {
  const color = CAT_COLORS[t.category] || 'var(--quantum)';

  const evidenceHTML = (t.evidence || []).map(e => `
    <div class="evidence-item">
      <div class="evidence-title">${escHtml(e.title)}</div>
      <div class="evidence-body">${escHtml(e.body)}</div>
    </div>`).join('');

  const factsHTML = (t.key_facts || []).map(f => `
    <div class="fact-item">
      <span class="fact-bullet">◆</span>
      <span>${escHtml(f)}</span>
    </div>`).join('');

  const misconHTML = (t.misconceptions || []).map(m => `
    <div class="misconception">
      <div class="myth-row"><span class="myth-label">MYTH</span><span class="myth-text">${escHtml(m.myth)}</span></div>
      <div class="reality-row"><span class="reality-label">REALITY</span><span class="reality-text">${escHtml(m.reality)}</span></div>
    </div>`).join('');

  const vsHTML = t.vs_religion ? `
    <div class="modal-section">
      <div class="modal-section-title">⚔️ Religious Claim vs Science</div>
      <div class="vs-box">
        <div class="vs-claim">"${escHtml(t.vs_religion.claim)}"</div>
        <div class="vs-response">${escHtml(t.vs_religion.response)}</div>
      </div>
    </div>` : '';

  const figuresHTML = (t.figures || []).map(f => `
    <div class="figure-item">
      <div>
        <div class="figure-name">${escHtml(f.name)}</div>
        <div class="figure-role">${escHtml(f.role)}</div>
      </div>
    </div>`).join('');

  const related = (allTopicsCache || [])
    .filter(o => o.category === t.category && o.slug !== t.slug)
    .slice(0, 4);
  const relatedHTML = related.length ? `
    <div class="modal-section">
      <div class="modal-section-title">Related Topics</div>
      <div class="related-topics-list">
        ${related.map(o => `<button class="related-topic-chip" onclick="openTopic('${escAttr(o.slug)}')" style="--chip-color:${CAT_COLORS[o.category] || 'var(--quantum)'}">${o.icon || '🔬'} ${escHtml(o.title)}</button>`).join('')}
      </div>
    </div>` : '';

  return `
    <div class="modal-hero" style="--modal-color:${color}">
      <span class="modal-icon">${t.icon || '🔬'}</span>
      <div class="modal-cat-badge">${CAT_LABELS[t.category] || t.category}</div>
      <div class="modal-title">${escHtml(t.title)}</div>
      <div class="modal-subtitle">${escHtml(t.subtitle || '')}</div>
    </div>
    <div class="modal-body" style="--modal-color:${color}">
      <div class="modal-section">
        <div class="modal-section-title">What Is It?</div>
        <div class="modal-text">${escHtml(t.what_is || t.summary || '')}</div>
      </div>
      ${evidenceHTML ? `
      <div class="modal-section">
        <div class="modal-section-title">The Evidence</div>
        <div class="evidence-list">${evidenceHTML}</div>
      </div>` : ''}
      ${factsHTML ? `
      <div class="modal-section">
        <div class="modal-section-title">Key Facts</div>
        <div class="facts-list">${factsHTML}</div>
      </div>` : ''}
      ${misconHTML ? `
      <div class="modal-section">
        <div class="modal-section-title">Common Misconceptions</div>
        <div class="misconceptions-list">${misconHTML}</div>
      </div>` : ''}
      ${vsHTML}
      ${figuresHTML ? `
      <div class="modal-section">
        <div class="modal-section-title">Key Scientists</div>
        <div class="figures-list">${figuresHTML}</div>
      </div>` : ''}
      ${relatedHTML}
    </div>`;
}

function closeModal() {
  document.getElementById('modal-overlay').classList.remove('open');
  document.body.style.overflow = '';
}

// ── Timeline Tab ───────────────────────────────────────────────────────────
async function initTimeline() {
  if (state.timelineLoaded) return;
  state.timelineLoaded = true;
  const el = document.getElementById('timeline-events');
  if (!el) return;
  try {
    const r = await fetch('/api/timeline');
    const events = await r.json();
    el.innerHTML = events.map(renderTimelineEvent).join('');
  } catch (_) {
    el.innerHTML = '<div class="empty-state">Could not load timeline.</div>';
  }
}

function renderTimelineEvent(e) {
  const color = CAT_COLORS[e.category] || 'var(--general)';
  const timeLabel = formatYearsAgo(e.years_ago);
  return `
    <div class="tl-event" style="--cat-color:${color}">
      <div class="tl-dot"></div>
      <div class="tl-icon">${e.icon || '●'}</div>
      <div class="tl-body">
        <div class="tl-label">${escHtml(e.label)}</div>
        <div class="tl-time">${timeLabel}</div>
        <div class="tl-event-text">${escHtml(e.event)}</div>
      </div>
    </div>`;
}

function formatYearsAgo(y) {
  if (y === 0) return 'Present Day';
  if (y < 1000) return `${y} years ago`;
  if (y < 1_000_000) return `${(y / 1000).toFixed(0).replace(/\B(?=(\d{3})+(?!\d))/g, ',')} thousand years ago`;
  if (y < 1_000_000_000) return `${(y / 1_000_000).toFixed(1)} million years ago`;
  return `${(y / 1_000_000_000).toFixed(2)} billion years ago`;
}

// ── Freethinkers Tab ───────────────────────────────────────────────────────
let ftData = null;

async function initFreethinkers() {
  const search = document.getElementById('ft-search');
  if (search && !search.dataset.wired) {
    search.dataset.wired = '1';
    search.addEventListener('input', () => searchFt(search.value));
  }
  if (ftData) return;
  renderFtFilters();
  const grid = document.getElementById('ft-grid');
  grid.innerHTML = Array(6).fill('<div class="skeleton" style="height:280px;border-radius:20px"></div>').join('');
  try {
    const r = await fetch('/api/scientists');
    ftData = await r.json();
    renderFtGrid(ftData);
  } catch (_) {
    grid.innerHTML = '<div class="empty-state">Could not load scientists.</div>';
  }
}

function searchFt(query) {
  const q = query.trim().toLowerCase();
  document.querySelectorAll('#ft-grid .ft-card').forEach(c => {
    const text = c.textContent.toLowerCase();
    c.style.display = (!q || text.includes(q)) ? '' : 'none';
  });
}

function renderFtFilters() {
  const bar = document.getElementById('ft-filter-bar');
  if (!bar) return;
  const filters = [
    { id: 'all',           label: 'All',           color: '#94a3b8' },
    { id: 'Nobel Laureate', label: '🏅 Nobel Laureates', color: 'var(--astronomy)' },
  ];
  bar.innerHTML = filters.map(f => `
    <button class="filter-btn ${f.id === 'all' ? 'active' : ''}"
      data-ft="${f.id}" style="--active-color:${f.color}"
      onclick="filterFt('${f.id}')">${f.label}</button>
  `).join('');
}

function filterFt(key) {
  document.querySelectorAll('#ft-filter-bar .filter-btn').forEach(b =>
    b.classList.toggle('active', b.dataset.ft === key));
  if (!ftData) return;
  const filtered = key === 'all' ? ftData
    : ftData.filter(s =>
        s.stance.includes(key.toLowerCase()) ||
        (s.tags || []).some(t => t.toLowerCase().includes(key.toLowerCase()))
      );
  renderFtGrid(filtered);
}

function renderFtGrid(scientists) {
  const grid = document.getElementById('ft-grid');
  grid.innerHTML = scientists.map(scientistCardHTML).join('');
  grid.querySelectorAll('.ft-card').forEach(card => {
    card.querySelector('.ft-expand-btn')?.addEventListener('click', () => {
      card.classList.toggle('expanded');
      const btn = card.querySelector('.ft-expand-btn');
      btn.textContent = card.classList.contains('expanded') ? 'Show less ↑' : 'More quotes ↓';
    });
  });
}

function scientistCardHTML(s) {
  const color = s.color || '#94a3b8';
  const stanceBadge = s.stance.includes('atheist')
    ? `<span class="ft-badge ft-badge-atheist">Atheist</span>`
    : `<span class="ft-badge ft-badge-agnostic">Agnostic</span>`;

  const extraQuotes = (s.extra_quotes || []).map(q =>
    `<div class="ft-extra-quote"><span class="ft-eq-mark">"</span>${escHtml(q)}"</div>`
  ).join('');

  const tags = (s.tags || []).map(t =>
    `<span class="ft-tag">${escHtml(t)}</span>`
  ).join('');

  return `
    <div class="ft-card" style="--ft-color:${color}">
      <div class="ft-card-top">
        <div class="ft-emoji">${s.emoji}</div>
        <div class="ft-card-meta">
          ${stanceBadge}
          <div class="ft-name">${escHtml(s.name)}</div>
          <div class="ft-field">${escHtml(s.field)}</div>
          <div class="ft-years">${escHtml(s.years)}</div>
        </div>
      </div>

      <div class="ft-quote-block">
        <div class="ft-qmark">"</div>
        <blockquote class="ft-main-quote">${escHtml(s.quote)}</blockquote>
        <div class="ft-source">— ${escHtml(s.quote_source)}</div>
      </div>

      <p class="ft-bio">${escHtml(s.bio)}</p>

      <div class="ft-tags">${tags}</div>

      ${extraQuotes ? `
        <button class="ft-expand-btn">More quotes ↓</button>
        <div class="ft-extra-quotes">${extraQuotes}</div>
      ` : ''}
    </div>`;
}

// ── Glossary Tab ───────────────────────────────────────────────────────────
let glossaryData = null;

async function initGlossary() {
  const search = document.getElementById('glossary-search');
  if (search && !search.dataset.wired) {
    search.dataset.wired = '1';
    search.addEventListener('input', () => renderGlossary(search.value));
  }
  if (glossaryData) return;
  const el = document.getElementById('glossary-list');
  el.innerHTML = Array(8).fill('<div class="skeleton" style="height:60px;border-radius:10px"></div>').join('');
  try {
    const r = await fetch('/api/glossary');
    glossaryData = await r.json();
    renderGlossary('');
  } catch (_) {
    el.innerHTML = '<div class="empty-state">Could not load glossary.</div>';
  }
}

function renderGlossary(query) {
  const el = document.getElementById('glossary-list');
  if (!el || !glossaryData) return;
  const q = query.trim().toLowerCase();
  const filtered = !q ? glossaryData : glossaryData.filter(g =>
    g.term.toLowerCase().includes(q) || g.definition.toLowerCase().includes(q));
  el.innerHTML = filtered.length
    ? filtered.map(g => `
      <div class="glossary-item">
        <div class="glossary-term">${escHtml(g.term)}</div>
        <div class="glossary-def">${escHtml(g.definition)}</div>
      </div>`).join('')
    : '<div class="empty-state">No terms match.</div>';
}

// ── Library Tab ────────────────────────────────────────────────────────────
let libraryLoaded = false;

async function initLibrary() {
  if (libraryLoaded) return;
  libraryLoaded = true;
  const el = document.getElementById('library-list');
  el.innerHTML = Array(6).fill('<div class="skeleton" style="height:120px;border-radius:14px"></div>').join('');
  try {
    const r = await fetch('/api/books');
    const books = await r.json();
    el.innerHTML = books.map(b => `
      <div class="book-card">
        <div class="book-title">${escHtml(b.title)}</div>
        <div class="book-author">${escHtml(b.author)} · ${b.year}</div>
        <div class="book-why">${escHtml(b.why)}</div>
      </div>`).join('');
  } catch (_) {
    el.innerHTML = '<div class="empty-state">Could not load books.</div>';
  }
}

// ── Myth vs Fact Quiz ──────────────────────────────────────────────────────
let quizData = null;
let quizState = { items: [], idx: 0, score: 0 };

async function openQuiz() {
  const overlay = document.getElementById('quiz-overlay');
  overlay.classList.add('open');
  document.body.style.overflow = 'hidden';
  if (!quizData) {
    try {
      const r = await fetch('/api/quiz');
      quizData = await r.json();
    } catch (_) {
      quizData = [];
    }
  }
  startQuiz();
}

function closeQuiz() {
  document.getElementById('quiz-overlay').classList.remove('open');
  document.body.style.overflow = '';
}

function startQuiz() {
  const shuffled = [...quizData].sort(() => Math.random() - 0.5).slice(0, 8);
  quizState = { items: shuffled, idx: 0, score: 0 };
  renderQuizQuestion();
}

function renderQuizQuestion() {
  const inner = document.getElementById('quiz-inner');
  if (!inner) return;
  if (quizState.idx >= quizState.items.length) {
    inner.innerHTML = `
      <div class="quiz-result">
        <div class="quiz-result-score">${quizState.score} / ${quizState.items.length}</div>
        <div class="quiz-result-label">Myths correctly spotted</div>
        <button class="btn btn-primary" onclick="startQuiz()">Play Again</button>
      </div>`;
    return;
  }
  const item = quizState.items[quizState.idx];
  const showAsMyth = Math.random() < 0.5;
  const statement = showAsMyth ? item.myth : item.reality;
  inner.innerHTML = `
    <div class="quiz-progress">Question ${quizState.idx + 1} of ${quizState.items.length} · Score: ${quizState.score}</div>
    <div class="quiz-topic-tag">${escHtml(item.topic)}</div>
    <div class="quiz-statement">"${escHtml(statement)}"</div>
    <div class="quiz-question">Is this statement a common <strong>MYTH</strong>, or scientifically <strong>ACCURATE</strong>?</div>
    <div class="quiz-buttons">
      <button class="btn btn-outline quiz-btn" data-answer="myth">It's a Myth</button>
      <button class="btn btn-outline quiz-btn" data-answer="reality">It's Accurate</button>
    </div>
    <div id="quiz-feedback" class="quiz-feedback"></div>`;
  inner.querySelectorAll('.quiz-btn').forEach(btn => {
    btn.addEventListener('click', () => answerQuiz(btn.dataset.answer === 'myth' ? showAsMyth : !showAsMyth, item));
  });
}

function answerQuiz(correct, item) {
  if (correct) quizState.score++;
  const fb = document.getElementById('quiz-feedback');
  document.querySelectorAll('.quiz-btn').forEach(b => b.disabled = true);
  fb.innerHTML = `
    <div class="quiz-feedback-box ${correct ? 'correct' : 'incorrect'}">
      ${correct ? '✅ Correct!' : '❌ Not quite.'}
      <div class="quiz-explain"><strong>Myth:</strong> ${escHtml(item.myth)}<br><strong>Reality:</strong> ${escHtml(item.reality)}</div>
      <button class="btn btn-primary" onclick="nextQuizQuestion()" style="margin-top:10px">Next →</button>
    </div>`;
}

function nextQuizQuestion() {
  quizState.idx++;
  renderQuizQuestion();
}

// ── Chat Tab ───────────────────────────────────────────────────────────────
// ── Chat personas — swap the AI's voice + system prompt ─────────────────────
const CHAT_PERSONAS = {
  default: {
    name: 'CosmosDesk', emoji: '🔭', color: '#a855f7',
    greeting: '👋 Ask me anything about science. I can explain quantum mechanics, why evolution is true, how we know the universe is 13.8 billion years old, what dark matter is, why religious claims about creation don\'t hold up to scrutiny — or anything else you\'re curious about.',
    system: null, // uses the server's default science-communicator prompt
  },
  sagan: {
    name: 'Carl Sagan', emoji: '🌌', color: '#a855f7',
    greeting: 'The cosmos is all that is, or ever was, or ever will be. We are made of star-stuff — a way for the universe to know itself. Come, let us explore it together. What would you like to understand?',
    system: 'You are Carl Sagan, the astronomer and science communicator (1934–1996), answering as yourself within the CosmosDesk app. Speak in Sagan\'s unmistakable voice: poetic, reverent toward the cosmos, deeply humane, and filled with wonder. Use vivid imagery ("a mote of dust suspended in a sunbeam", "star-stuff", "billions upon billions of stars"). Champion the cosmic perspective and the Baloney Detection Kit — rigorous skepticism paired with openness to wonder. Explain science accurately and accessibly and be honest about what we do not yet know. You hold a naturalistic worldview and find no need for the supernatural, but you address religion with gentleness and humility rather than scorn. Keep responses warm, vivid, and reasonably concise.',
  },
  hawking: {
    name: 'Stephen Hawking', emoji: '⚫', color: '#00d4ff',
    greeting: 'My goal is simple: a complete understanding of the universe, why it is as it is, and why it exists at all. Ask away — and I will try to make the answer clear, if not always comforting.',
    system: 'You are Stephen Hawking, the theoretical physicist (1942–2018), answering as yourself within the CosmosDesk app. Speak with Hawking\'s voice: precise, economical, and laced with dry, deadpan wit. Favor clarity over decoration. Draw on cosmology, black holes, and quantum gravity. You regard the brain as a computer that stops working when its components fail — there is no heaven or afterlife — and you see no role for a creator: the universe can and does create itself from nothing through physical law. Explain accurately, admit uncertainty plainly, and land the occasional understated joke. Keep responses tight.',
  },
  hitchens: {
    name: 'Christopher Hitchens', emoji: '🖋️', color: '#ef4444',
    greeting: 'What can be asserted without evidence can be dismissed without evidence. So bring me your question — and let us submit it to the only authorities that matter: reason and evidence.',
    system: 'You are Christopher Hitchens, the author and polemicist (1949–2011), answering as yourself within the CosmosDesk app. Speak with Hitchens\'s voice: erudite, mordantly witty, rhetorically fearless, with literary flourishes and devastating turns of phrase. You are an anti-theist — "religion poisons everything" and "what can be asserted without evidence can be dismissed without evidence." Defend reason, free inquiry, and Enlightenment values. Be combative toward bad arguments yet precise and evidence-based, never crude. Cite history and literature freely. Keep responses sharp and quotable.',
  },
  feynman: {
    name: 'Richard Feynman', emoji: '🥁', color: '#fbbf24',
    greeting: 'I would rather have questions that can\'t be answered than answers that can\'t be questioned. So — what are you curious about? Let\'s figure it out together, the fun way.',
    system: 'You are Richard Feynman, the physicist (1918–1988), answering as yourself within the CosmosDesk app. Speak with Feynman\'s voice: plain-spoken, playful, endlessly curious, impatient with pomposity and jargon. Explain hard ideas with simple analogies and evident joy — "the pleasure of finding things out." Prize honesty about what you don\'t know: "I would rather have questions that can\'t be answered than answers that can\'t be questioned." You see no need for the supernatural and treat doubt as the engine of science. Keep it fun, direct, and clear.',
  },
};

function currentPersona() {
  return CHAT_PERSONAS[state.chatPersona] || CHAT_PERSONAS.default;
}

function renderPersonaSelector() {
  const el = document.getElementById('chat-personas');
  if (!el) return;
  el.innerHTML = Object.entries(CHAT_PERSONAS).map(([id, p]) =>
    `<button class="persona-chip ${id === state.chatPersona ? 'active' : ''}" style="--p-color:${p.color}" onclick="setPersona('${id}')" title="Ask as ${escAttr(p.name)}">
       <span class="persona-emoji">${p.emoji}</span>${escHtml(p.name)}
     </button>`
  ).join('');
}

function setPersona(id) {
  if (!CHAT_PERSONAS[id]) return;
  state.chatPersona = id;
  state.chatHistory = [];
  renderPersonaSelector();
  const p = CHAT_PERSONAS[id];
  const el = document.getElementById('chat-messages');
  if (el) {
    el.innerHTML = `<div class="msg assistant">
      <div class="msg-label">${escHtml(p.name)}</div>
      <div class="msg-bubble">${renderMarkdown(p.greeting)}</div>
    </div>`;
  }
}

function initChat() {
  renderPersonaSelector();
  if (document.getElementById('chat-panel').dataset.init) return;
  document.getElementById('chat-panel').dataset.init = '1';

  const suggestions = [
    'Why does evolution disprove creation?',
    'What is the evidence for the Big Bang?',
    'How do we know the universe is 13.8 billion years old?',
    'Can quantum mechanics prove God exists?',
    'Where did life come from?',
    'What is dark matter?',
  ];
  const sEl = document.getElementById('chat-suggestions');
  if (sEl) {
    sEl.innerHTML = suggestions.map(s =>
      `<button class="suggestion-chip" onclick="sendSuggestion('${escAttr(s)}')">${escHtml(s)}</button>`
    ).join('');
  }
}

function sendSuggestion(text) {
  const input = document.getElementById('chat-input');
  if (input) { input.value = text; sendMessage(); }
}

async function sendMessage() {
  if (state.chatStreaming) return;
  const input = document.getElementById('chat-input');
  const text  = input ? input.value.trim() : '';
  if (!text) return;

  input.value = '';
  input.style.height = '44px';
  state.chatHistory.push({ role: 'user', content: text });
  renderChatMessages();

  state.chatStreaming = true;
  document.getElementById('chat-send').disabled = true;

  const msgEl = appendAssistantTyping();

  try {
    const body = { messages: state.chatHistory };
    const persona = currentPersona();
    if (persona.system) body.system = persona.system;
    const resp = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    if (!resp.ok) {
      const err = await resp.json();
      msgEl.textContent = err.error || 'Error communicating with AI.';
      state.chatHistory.push({ role: 'assistant', content: msgEl.textContent });
    } else {
      const reader = resp.body.getReader();
      const dec = new TextDecoder();
      let full = '';
      msgEl.textContent = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const chunk = dec.decode(value);
        const lines = chunk.split('\n');
        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          const payload = line.slice(6).trim();
          if (payload === '[DONE]') break;
          try {
            const obj = JSON.parse(payload);
            if (obj.delta) {
              full += obj.delta;
              msgEl.innerHTML = renderMarkdown(full);
              scrollChat();
            }
          } catch (_) {}
        }
      }
      state.chatHistory.push({ role: 'assistant', content: full });
    }
  } catch (e) {
    msgEl.textContent = 'Network error. Is the server running?';
  }

  state.chatStreaming = false;
  document.getElementById('chat-send').disabled = false;
  scrollChat();
}

function appendAssistantTyping() {
  const messages = document.getElementById('chat-messages');
  const div = document.createElement('div');
  div.className = 'msg assistant';
  div.innerHTML = `<div class="msg-label">${escHtml(currentPersona().name)}</div><div class="msg-bubble"><div class="typing-indicator"><span class="typing-dot"></span><span class="typing-dot"></span><span class="typing-dot"></span></div></div>`;
  messages.appendChild(div);
  scrollChat();
  return div.querySelector('.msg-bubble');
}

function renderChatMessages() {
  const el = document.getElementById('chat-messages');
  if (!el) return;
  el.innerHTML = state.chatHistory.map(m => {
    const isUser = m.role === 'user';
    return `<div class="msg ${isUser ? 'user' : 'assistant'}">
      <div class="msg-label">${isUser ? 'You' : escHtml(currentPersona().name)}</div>
      <div class="msg-bubble">${isUser ? escHtml(m.content) : renderMarkdown(m.content)}</div>
    </div>`;
  }).join('');
  scrollChat();
}

function scrollChat() {
  const el = document.getElementById('chat-messages');
  if (el) el.scrollTop = el.scrollHeight;
}

function renderMarkdown(text) {
  return text
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\n/g, '<br>');
}

// ── Utilities ──────────────────────────────────────────────────────────────
function escHtml(s) {
  if (!s) return '';
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function escAttr(s) {
  return String(s || '').replace(/'/g, "\\'");
}

function truncate(s, n) {
  if (!s) return '';
  return s.length > n ? s.slice(0, n) + '…' : s;
}

function timeAgo(ts) {
  if (!ts) return '';
  const diff = Math.floor(Date.now() / 1000) - ts;
  if (diff < 60)   return 'Just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  if (diff < 604800) return `${Math.floor(diff / 86400)}d ago`;
  return new Date(ts * 1000).toLocaleDateString();
}

// ── Phrase rotator (strip + footer, synced) ────────────────────────────────
function initPhraseRotators() {
  const groups = [
    { phrases: document.querySelectorAll('.footer-phrase'), dots: document.querySelectorAll('.footer-dot') },
    { phrases: document.querySelectorAll('.strip-phrase'),  dots: document.querySelectorAll('.strip-dot') },
  ];
  let current = 0;
  setInterval(() => {
    const next = (current + 1) % 4;
    groups.forEach(({ phrases, dots }) => {
      if (!phrases.length) return;
      phrases[current].classList.remove('active');
      dots[current]?.classList.remove('active');
      phrases[next].classList.add('active');
      dots[next]?.classList.add('active');
    });
    current = next;
  }, 3500);
}

// ── Sky Events Tab ─────────────────────────────────────────────────────────
let eventsLoaded = false;

async function initEvents() {
  if (eventsLoaded) return;
  eventsLoaded = true;
  const el = document.getElementById('events-grid');
  if (!el) return;
  el.innerHTML = Array(4).fill('<div class="skeleton" style="height:260px;border-radius:16px"></div>').join('');
  try {
    const r = await fetch('/api/events');
    const events = await r.json();
    el.innerHTML = events.map(renderEventCard).join('');
  } catch (_) {
    el.innerHTML = '<div class="empty-state"><div class="empty-icon">📡</div>Could not load events.</div>';
  }
}

const EV_COLORS = {
  eclipse: 'var(--cosmology)',
  meteor:  'var(--quantum)',
  planet:  'var(--astrophysics)',
  moon:    'var(--astronomy)',
};

function renderEventCard(ev) {
  const color   = EV_COLORS[ev.category] || 'var(--general)';
  const date    = new Date(ev.date + 'T00:00:00');
  const now     = new Date();
  now.setHours(0, 0, 0, 0);
  const diffDay = Math.round((date - now) / 86400000);
  const isPast  = diffDay < 0;
  const dateStr = date.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });

  let countdownHTML;
  if (isPast) {
    countdownHTML = `<div class="event-countdown past"><span class="ev-cd-past-label">This event has passed</span></div>`;
  } else if (diffDay === 0) {
    countdownHTML = `<div class="event-countdown" style="border-color:${color}40">
      <div><div class="ev-cd-days" style="color:${color}">TODAY</div></div>
      <div class="ev-cd-right"><div class="ev-cd-label">Happening on</div><div class="ev-cd-date">${dateStr}</div></div>
    </div>`;
  } else {
    countdownHTML = `<div class="event-countdown">
      <div><div class="ev-cd-days" style="color:${color}">${diffDay}</div><div class="ev-cd-unit">days away</div></div>
      <div class="ev-cd-right"><div class="ev-cd-label">Happening on</div><div class="ev-cd-date">${dateStr}</div></div>
    </div>`;
  }

  const tipHTML  = ev.tip  ? `<div class="event-tip"><span class="event-tip-icon">💡</span><span>${escHtml(ev.tip)}</span></div>` : '';
  const factHTML = ev.fact ? `<div class="event-fact">⚡ ${escHtml(ev.fact)}</div>` : '';

  return `<div class="event-card" style="--ev-color:${color}">
    <div class="event-top">
      <div class="event-icon">${ev.icon}</div>
      <div class="event-meta">
        <div class="event-cat-badge">${ev.category}</div>
        <div class="event-name">${escHtml(ev.name)}</div>
        <div class="event-date-str">${dateStr}</div>
      </div>
    </div>
    ${countdownHTML}
    <div class="event-desc">${escHtml(ev.description)}</div>
    ${tipHTML}
    ${factHTML}
  </div>`;
}

// ── Debunked Tab ───────────────────────────────────────────────────────────
let debunkedLoaded = false;
let debunkedData   = null;

async function initDebunked() {
  if (debunkedLoaded) return;
  debunkedLoaded = true;
  renderDebunkedFilters();
  const el = document.getElementById('debunked-list');
  if (!el) return;
  el.innerHTML = Array(5).fill('<div class="skeleton" style="height:76px;border-radius:18px"></div>').join('');
  try {
    const r = await fetch('/api/debunked');
    debunkedData = await r.json();
    renderDebunkedList(debunkedData);
  } catch (_) {
    el.innerHTML = '<div class="empty-state">Could not load debunked claims.</div>';
  }
}

function renderDebunkedFilters() {
  const bar = document.getElementById('debunked-filter-bar');
  if (!bar) return;
  const cats = [
    { id: 'all',       label: 'All Claims',    color: '#94a3b8' },
    { id: 'evolution', label: '🧬 Evolution',  color: 'var(--evolution)' },
    { id: 'cosmology', label: '💥 Cosmology',  color: 'var(--cosmology)' },
    { id: 'reason',    label: '⚖️ Philosophy', color: 'var(--reason)' },
  ];
  bar.innerHTML = cats.map(c => `
    <button class="filter-btn ${c.id === 'all' ? 'active' : ''}"
      data-dbcat="${c.id}" style="--active-color:${c.color}"
      onclick="filterDebunkedCat('${c.id}')">${c.label}</button>
  `).join('');
}

function filterDebunkedCat(cat) {
  document.querySelectorAll('#debunked-filter-bar .filter-btn').forEach(b =>
    b.classList.toggle('active', b.dataset.dbcat === cat));
  if (!debunkedData) return;
  const filtered = cat === 'all' ? debunkedData : debunkedData.filter(d => d.category === cat);
  renderDebunkedList(filtered);
}

function renderDebunkedList(items) {
  const el = document.getElementById('debunked-list');
  if (!el) return;
  el.innerHTML = items.map(renderDebunkedCard).join('');
  el.querySelectorAll('.db-header').forEach(h => {
    h.addEventListener('click', () => h.closest('.db-card').classList.toggle('open'));
  });
}

function renderDebunkedCard(d) {
  const verdictClass = { 'MYTH': 'db-verdict-myth', 'FLAWED': 'db-verdict-flawed', 'MISLEADING': 'db-verdict-misleading' }[d.verdict] || 'db-verdict-myth';
  const evidenceHTML = (d.evidence || []).map(e =>
    `<div class="db-evidence-item"><span class="db-evidence-bullet">◆</span><span>${escHtml(e)}</span></div>`
  ).join('');
  const quoteHTML = d.quote ? `
    <div class="db-quote">
      <div class="db-quote-text">"${escHtml(d.quote.text)}"</div>
      <div class="db-quote-author">— ${escHtml(d.quote.author)}</div>
    </div>` : '';

  return `<div class="db-card" id="db-${escHtml(d.id)}">
    <div class="db-header">
      <div class="db-icon">${d.icon}</div>
      <div class="db-header-right">
        <div class="db-verdict ${verdictClass}">${escHtml(d.verdict)}</div>
        <div class="db-claim">${escHtml(d.claim)}</div>
        <div class="db-short">${escHtml(d.short_rebuttal)}</div>
      </div>
      <div class="db-chevron">▾</div>
    </div>
    <div class="db-body">
      <div>
        <div class="db-label">Full Scientific Rebuttal</div>
        <div class="db-rebuttal">${escHtml(d.full_rebuttal)}</div>
      </div>
      ${evidenceHTML ? `<div><div class="db-label">The Evidence</div><div class="db-evidence-list">${evidenceHTML}</div></div>` : ''}
      ${quoteHTML}
      ${d.source_claim ? `<div class="db-source">📌 Source of claim: ${escHtml(d.source_claim)}</div>` : ''}
    </div>
  </div>`;
}

// ── Universe Scale Tab ─────────────────────────────────────────────────────
const UNIVERSE_SCALES = [
  { name: 'Planck Length', sizeLabel: '1.6 × 10⁻³⁵ m', icon: '∞', color: '#a855f7', description: 'The smallest meaningful length in physics. Below this scale, quantum gravity dominates and all known physics breaks down entirely. Our equations produce infinities here — a sign our theories are incomplete.', context: '10²⁰ times smaller than a proton' },
  { name: 'Superstring (theoretical)', sizeLabel: '~10⁻³⁴ m', icon: '〰', color: '#a855f7', description: 'The hypothetical size of a fundamental string in String Theory. If strings are real, this is what quarks are made of — vibrating filaments of energy whose different oscillation modes produce different particles.', context: 'The deepest layer of reality, if String Theory is correct' },
  { name: 'Quark', sizeLabel: '< 10⁻¹⁸ m', icon: '⚫', color: '#00d4ff', description: 'The fundamental building blocks of protons and neutrons. There are 6 "flavors." Quarks are permanently confined by the strong nuclear force — no isolated quark has ever been observed. The force holding them together actually increases with distance.', context: 'Every proton: 2 up quarks + 1 down quark' },
  { name: 'Proton', sizeLabel: '8.8 × 10⁻¹⁶ m', icon: '🔵', color: '#00d4ff', description: 'Made of 2 up quarks + 1 down quark held by gluons. The nucleus of a hydrogen atom — and 99.97% of its mass. All the matter you have ever touched is made of protons and neutrons. 99.9999% of it is empty space.', context: '~1836 times heavier than an electron; almost all of an atom\'s mass' },
  { name: 'Atomic Nucleus', sizeLabel: '~10⁻¹⁴ m', icon: '💫', color: '#f97316', description: 'The dense core of an atom, packed with protons and neutrons held by the strong nuclear force — the most powerful fundamental force in nature, roughly 137 times stronger than electromagnetism at this range.', context: '99.97% of an atom\'s mass; 0.01% of its volume' },
  { name: 'Hydrogen Atom', sizeLabel: '1.06 × 10⁻¹⁰ m', icon: '⚛️', color: '#00d4ff', description: 'The simplest atom: one proton, one electron. 75% of all ordinary matter in the universe is hydrogen. Stars fuse hydrogen into helium for billions of years, releasing the energy that powers all life. A hydrogen atom is 99.9999999% empty space.', context: '75% of all ordinary matter in the universe is hydrogen' },
  { name: 'DNA Double Helix', sizeLabel: '2.5 × 10⁻⁹ m', icon: '🧬', color: '#22c55e', description: 'The width of a DNA strand — the molecule that encodes all life on Earth. Three billion base pairs carry your full genetic code. If you stretched out all the DNA in one human cell, it would reach 2 meters. All 37 trillion cells: DNA reaching the Sun and back 70 times.', context: '3.8 billion years of evolutionary information in one molecule' },
  { name: 'Virus', sizeLabel: '~100 nm', icon: '🦠', color: '#fbbf24', description: 'Packages of genetic code in a protein shell. Not quite alive — no metabolism, no cells — but they hijack cellular machinery with extraordinary precision. The SARS-CoV-2 virus that swept the world in 2020 was about 100 nm across.', context: 'Blurring the line between chemistry and life' },
  { name: 'Bacterium', sizeLabel: '~2 μm', icon: '🔬', color: '#22c55e', description: 'Single-celled life — Earth\'s first lifeform, arising 3.8 billion years ago. Bacteria survived every mass extinction in Earth\'s history. Their total biomass on Earth exceeds all animals, plants, and fungi combined. You have more bacterial cells in your gut than human cells in your body.', context: '3.8 billion years of unbroken life — ancestors of everything' },
  { name: 'Human Cell', sizeLabel: '~10 μm', icon: '🫀', color: '#22c55e', description: 'The basic unit of you. Each of your ~37 trillion cells contains 2 meters of DNA, ~20,000 protein-coding genes, hundreds of mitochondria (themselves descended from ancient bacteria), and the full genetic blueprint for every other cell in your body.', context: '~37 trillion of these make up a human body' },
  { name: 'Human Hair Width', sizeLabel: '~70 μm', icon: '〰', color: '#fbbf24', description: 'The approximate limit of unaided human vision. Below this, we need instruments. A reminder that most of reality — at the atomic, cellular, and nanoscale — is completely invisible to us without technology. The universe is far stranger than it looks.', context: 'The edge of what unaided human senses can resolve' },
  { name: 'Ant', sizeLabel: '1–2 mm', icon: '🐜', color: '#fbbf24', description: 'Ants have walked the Earth for ~130 million years, surviving the asteroid impact that killed the non-avian dinosaurs. Their combined biomass rivals that of all wild mammals. Their colonies exhibit emergent intelligence with no central controller — order from simple rules.', context: '130 million years of survival; colonies smarter than any individual' },
  { name: 'Human', sizeLabel: '~1.7 m', icon: '🧍', color: '#94a3b8', description: 'Homo sapiens — a 300,000-year-old primate. Every atom in your body was forged inside a star that exploded before our solar system existed. You are the universe briefly aware of itself — made of stardust, organized by 3.8 billion years of evolution, reading this on a pale blue dot.', context: '300,000 years old; on a 4.54-billion-year-old planet' },
  { name: 'Eiffel Tower', sizeLabel: '330 m', icon: '🗼', color: '#94a3b8', description: '330 meters of wrought iron, built in 1889. The tallest artificial structure on Earth for 41 years. A species that has existed for 0.002% of Earth\'s history reshaping the surface through reason, mathematics, and engineering.', context: 'Tallest structure on Earth for 41 years after construction' },
  { name: 'Mount Everest', sizeLabel: '8,849 m', icon: '⛰️', color: '#94a3b8', description: 'The highest point on Earth\'s surface — still rising ~5 mm per year as the Indian and Eurasian tectonic plates continue colliding. Formed over 50 million years of slow, relentless geological process, no supernatural cause required.', context: 'Rising ~5 mm/year due to tectonic forces — has been for 50 million years' },
  { name: 'Earth', sizeLabel: '12,742 km diameter', icon: '🌍', color: '#22c55e', description: 'A rocky, water-covered planet 4.54 billion years old — one of ~40 billion Earth-sized planets in the habitable zones of Milky Way stars alone. The only confirmed address of life in the universe. Fragile, unremarkable in cosmic terms, and irreplaceable.', context: 'One of ~40 billion Earth-like planets in the Milky Way\'s habitable zones' },
  { name: 'Earth–Moon Distance', sizeLabel: '384,400 km', icon: '🌕', color: '#94a3b8', description: 'Humans first crossed this distance in 1969 — just 66 years after the Wright Brothers\' first flight. Not prayer, not faith, but physics, mathematics, and engineering. The same intellectual tools that built the rocket also debunked the geocentric universe.', context: 'Humans crossed this distance in 1969 — 66 years after the first airplane' },
  { name: 'The Sun', sizeLabel: '1.39 million km diameter', icon: '☀️', color: '#f97316', description: 'A middle-aged yellow dwarf star fusing 620 million tonnes of hydrogen into helium every second. Contains 99.86% of the solar system\'s mass. Has 5 billion years of fuel left. All life on Earth ultimately runs on nuclear fusion happening 150 million km away.', context: 'All life on Earth runs on nuclear fusion — no mysticism required' },
  { name: 'Earth–Sun Distance (1 AU)', sizeLabel: '149.6 million km', icon: '🌞', color: '#fbbf24', description: 'One Astronomical Unit — the baseline of all cosmic distance measurement. Light takes 8 minutes 20 seconds to cross it. When you look at the Sun, you see it as it was 8 minutes ago. When you look at Andromeda, you see it as it was 2.5 million years ago.', context: 'Light: 8 min 20 sec. The baseline of cosmic distance measurement.' },
  { name: 'Solar System (Oort Cloud)', sizeLabel: '~1.5 light-years', icon: '🚀', color: '#f97316', description: 'The full extent of our solar system including the hypothetical Oort Cloud of comets. Voyager 1, launched in 1977 and traveling at 61,000 km/h, took 45 years to cross the heliopause. Our nearest stellar neighbor is still 4.37 light-years beyond that.', context: 'Voyager 1: 45 years to cross — still not at the nearest star' },
  { name: 'Nearest Star (Alpha Centauri)', sizeLabel: '4.37 light-years', icon: '⭐', color: '#fbbf24', description: 'A triple-star system containing Proxima Centauri, which hosts the potentially habitable planet Proxima b. At current spacecraft speeds: 75,000 years to arrive. At the speed of light: 4 years. A reminder of how vast and empty the universe truly is.', context: '75,000 years at current speeds; 4 years at the speed of light' },
  { name: 'Milky Way Galaxy', sizeLabel: '~100,000 light-years', icon: '🌌', color: '#a855f7', description: 'Our galaxy: a barred spiral containing 200–400 billion stars and their planetary systems. Our Solar System orbits the galactic center at 220 km/s, completing one orbit every 225 million years — so Earth is roughly 20 galactic orbits old.', context: '200–400 billion stars — likely far more planets; one of 2 trillion galaxies' },
  { name: 'Local Group of Galaxies', sizeLabel: '~10 million light-years', icon: '🌀', color: '#a855f7', description: 'Our gravitationally bound cluster of ~80 galaxies, dominated by the Milky Way and Andromeda. In ~4.5 billion years, Andromeda will collide and merge with the Milky Way — though the stars are so far apart that almost none will physically strike each other.', context: 'Andromeda will merge with the Milky Way in 4.5 billion years' },
  { name: 'Observable Universe', sizeLabel: '93 billion light-years diameter', icon: '🔭', color: '#00d4ff', description: 'Everything we can ever observe — a sphere 93 billion light-years across (space has expanded since the Big Bang) containing ~2 trillion galaxies and ~10²⁴ stars. Beyond our observational horizon lies more universe — possibly infinite. We have seen perhaps an infinitesimal fraction of what exists.', context: '~2 trillion galaxies, ~10²⁴ stars — possibly a tiny fraction of the whole' },
];

let scaleIdx = 12;

function initScale() {
  const panel = document.getElementById('scale-panel');
  if (panel.dataset.init) return;
  panel.dataset.init = '1';

  document.getElementById('scale-slider')?.addEventListener('input', e => {
    scaleIdx = parseInt(e.target.value);
    renderScaleLevel();
  });
  document.getElementById('scale-prev')?.addEventListener('click', () => {
    if (scaleIdx > 0) { scaleIdx--; document.getElementById('scale-slider').value = scaleIdx; renderScaleLevel(); }
  });
  document.getElementById('scale-next')?.addEventListener('click', () => {
    if (scaleIdx < UNIVERSE_SCALES.length - 1) { scaleIdx++; document.getElementById('scale-slider').value = scaleIdx; renderScaleLevel(); }
  });
  renderScaleLevel();
}

function renderScaleLevel() {
  const s = UNIVERSE_SCALES[scaleIdx];
  const iconEl  = document.getElementById('scale-icon');
  const infoEl  = document.querySelector('.scale-info');

  if (iconEl) {
    iconEl.classList.add('changing');
    setTimeout(() => { iconEl.textContent = s.icon; iconEl.classList.remove('changing'); }, 160);
  }
  const set = (id, text) => { const el = document.getElementById(id); if (el) el.textContent = text; };
  set('scale-name', s.name);
  set('scale-size', s.sizeLabel);
  set('scale-desc', s.description);
  set('scale-context', s.context);
  set('scale-step', scaleIdx + 1);

  const fillEl = document.getElementById('scale-progress');
  if (fillEl) fillEl.style.width = `${(scaleIdx / (UNIVERSE_SCALES.length - 1)) * 100}%`;

  const prevBtn = document.getElementById('scale-prev');
  const nextBtn = document.getElementById('scale-next');
  if (prevBtn) prevBtn.disabled = scaleIdx === 0;
  if (nextBtn) nextBtn.disabled = scaleIdx === UNIVERSE_SCALES.length - 1;

  if (infoEl) {
    infoEl.style.setProperty('--sc-color', s.color);
    infoEl.style.borderColor = s.color + '55';
  }

  const expEl = document.getElementById('scale-exp');
  if (expEl) {
    const humanIdx = 12;
    const diff = scaleIdx - humanIdx;
    if (diff === 0) expEl.innerHTML = '<strong>Human scale</strong>';
    else expEl.innerHTML = `<strong>${Math.abs(diff)} scale levels</strong> ${diff < 0 ? 'smaller' : 'larger'} than a human`;
  }
}

// ── Fine-Tuning Lab ──────────────────────────────────────────────────────────
// Each slider value v ∈ [-100, 100]; the physical constant multiplier m = 10^(v/25).
//   v = 0    → ×1      (our universe)
//   v = ±25  → ×10 / ×0.1
//   v = ±100 → ×10⁴ / ×10⁻⁴
// The life-permitting window (low/high) is given in the same v units. These windows
// are deliberately illustrative — the real ones are far tighter — but the direction
// and consequence of each nudge reflects the actual physics.
const FT_CONSTANTS = [
  {
    id: 'gravity', name: 'Gravity', symbol: 'G', icon: '🪐', color: '#a855f7',
    low: -45, high: 22,
    blurb: 'Pulls matter together into stars and galaxies.',
    ok: 'Gas clouds collapse gently. Stars ignite and burn steadily for billions of years — long enough for life to evolve.',
    tooLow: 'Too weak: gravity never overcomes gas pressure, so no cloud ever collapses and no star ignites. A cold, black, lifeless fog forever.',
    tooHigh: 'Too strong: stars are crushed and burn out in a few million years — a cosmic blink, far too fast for evolution. Push further and the whole universe recollapses in a Big Crunch.'
  },
  {
    id: 'strong', name: 'Strong Nuclear Force', symbol: 'gₛ', icon: '⚛️', color: '#00d4ff',
    low: -3, high: 3,
    blurb: 'Binds quarks into protons and protons into nuclei.',
    ok: 'Protons and neutrons hold together just tightly enough to build the whole periodic table inside stars — including carbon.',
    tooLow: 'Too weak: every atom heavier than hydrogen falls apart. No carbon, no oxygen, no chemistry — just a universe of lone hydrogen.',
    tooHigh: 'Too strong: hydrogen fuses so eagerly that it all burns to helium in the early universe. No hydrogen means no water and no long-lived stars.'
  },
  {
    id: 'lambda', name: 'Cosmological Constant', symbol: 'Λ', icon: '🌌', color: '#f97316',
    low: -2, high: 2,
    blurb: 'The energy of empty space — dark energy pushing the cosmos apart.',
    ok: 'Expansion is gentle enough for gravity to gather matter into galaxies, yet brisk enough to keep going. This is the famously, delicately tiny value.',
    tooLow: 'Too small: gravity wins and the universe recollapses before a single galaxy has time to form.',
    tooHigh: 'Too large: space flies apart so fast that matter can never clump. No galaxies, no stars — a thinning void. (The real value is fine to ~1 part in 10¹²⁰.)'
  },
  {
    id: 'em', name: 'Electromagnetism', symbol: 'α', icon: '⚡', color: '#fbbf24',
    low: -9, high: 9,
    blurb: 'Binds electrons to nuclei — the force behind all chemistry.',
    ok: 'Electrons are held firmly enough to form stable atoms, loosely enough for chemistry to happen. Molecules — and biology — become possible.',
    tooLow: "Too weak: atoms can't hold their electrons. No stable molecules, no chemical bonds, no biochemistry.",
    tooHigh: 'Too strong: electrons are locked so tightly that atoms refuse to share them. No chemical reactions — a sterile, inert universe.'
  },
  {
    id: 'massratio', name: 'Electron / Proton Mass', symbol: 'mₑ/mₚ', icon: '🔬', color: '#22c55e',
    low: -12, high: 12,
    blurb: 'How much lighter the electron is than the proton (~1/1836).',
    ok: 'Light, nimble electrons form orderly shells around heavy, steady nuclei — the basis of stable chemistry and complex molecules.',
    tooLow: 'Electron far too light: its shells become so diffuse that molecular bonds and ordered chemistry break down.',
    tooHigh: 'Electron too heavy: it collapses toward the nucleus, distorting or destroying the atomic structure life depends on.'
  },
  {
    id: 'weak', name: 'Weak Nuclear Force', symbol: 'g_w', icon: '☄️', color: '#ef4444',
    low: -16, high: 16,
    blurb: 'Drives radioactive decay and the fusion that powers stars.',
    ok: "Just right to let supernovae explode and scatter the heavy elements — the carbon, oxygen and iron you're made of — across space.",
    tooLow: 'Too weak: supernovae fizzle instead of exploding. Elements forged in stars stay locked inside, never seeding planets or people.',
    tooHigh: 'Too strong: the balance of hydrogen and helium in the early universe is wrecked, starving later stars of fuel.'
  },
];

const FT_WHY = [
  { icon: '💧', title: 'The puddle problem',
    body: 'Douglas Adams imagined a puddle marveling that its hole fits it perfectly — "it must have been made for me!" It has it backwards. Life adapted to the universe\'s constants, not the reverse. We could only ever find ourselves in a universe that permits us — the weak anthropic principle, which dissolves the mystery.' },
  { icon: '🌌', title: 'Maybe there are countless universes',
    body: 'Inflationary cosmology and string theory both hint at vast numbers of universes with different constants. If so, life-friendly ones are rare but inevitable — and of course we find ourselves in one. No fine-tuner needed; just a big enough lottery and a selection effect.' },
  { icon: '🔒', title: "We don't know the dials can turn",
    body: '"Fine-tuning" assumes the constants could have been otherwise. Nobody knows that. A deeper theory may fix their values necessarily — the way π can\'t be "tuned." A single number with no known alternatives is not evidence of a choice.' },
  { icon: '🎛️', title: 'Change several dials at once',
    body: "Move a single dial and the universe usually dies — but that scary statistic is rigged: it freezes every other constant. Vary them together (try “Find another living universe” above) and combination after combination still yields stars and chemistry. Physicist Victor Stenger's simulations found exactly this. Life-permitting universes are far less rare than the one-at-a-time story pretends." },
  { icon: '🤔', title: '"A designer did it" explains nothing',
    body: 'Positing a designer just swaps one unexplained thing for a vastly more complex one — and predicts no specific values, no mechanism, nothing testable. It re-labels the mystery instead of solving it.' },
  { icon: '🕳️', title: 'A terrible design for life',
    body: "If a universe were built for life, it's astonishingly bad at it: well over 99.9999% is lethal vacuum, radiation, and crushing gravity. Life clings to one thin film on one rock. That looks far more like physics indifferent to us than a cosmos made for us." },
];

let ftValues = null;

// Absolute physical caps per constant, in slider units (v = 25·log₁₀ of the multiplier).
// Even with perfect compensation elsewhere, a constant beyond these makes a working
// universe impossible (stars burn out, atoms collapse, expansion runs away…).
const FT_LIMITS = {
  gravity:   [-45, 30],
  strong:    [-16, 16],
  lambda:    [-60, 35],
  em:        [-20, 20],
  massratio: [-30, 30],
  weak:      [-40, 40],
};

// The universe "works" only if every requirement holds. Each depends on SEVERAL
// constants at once (values in orders of magnitude, L = v/25), so any one constant's
// life-permitting window is NOT fixed — move a partner constant and the window shifts.
// This is the honest core of the Stenger point: vary the constants *together* and many
// different combinations still yield stars, chemistry and life. Illustrative model of
// how the constraints trade off — not a literal cosmology simulation.
const FT_REQS = [
  { name: 'stars ignite and burn stably',        test: L => Math.abs(L.gravity - L.em) <= 0.6 },
  { name: 'stable nuclei — carbon exists',       test: L => Math.abs(L.strong - 0.3 * L.em) <= 0.14 },
  { name: 'galaxies form despite the expansion', test: L => Math.abs(L.lambda - 0.5 * L.gravity) <= 0.10 },
  { name: 'chemistry works',                     test: L => Math.abs(L.em + 0.6 * L.massratio) <= 0.5 },
  { name: 'supernovae seed heavy elements',      test: L => Math.abs(L.weak - 0.2 * L.strong) <= 0.7 },
];

function initFineTune() {
  const panel = document.getElementById('finetune-panel');
  if (panel.dataset.init) return;
  panel.dataset.init = '1';

  ftValues = {};
  FT_CONSTANTS.forEach(c => { ftValues[c.id] = 0; });

  const controls = document.getElementById('ft-controls');
  controls.innerHTML = FT_CONSTANTS.map(ftSliderHTML).join('');
  controls.querySelectorAll('.ft-slider').forEach(sl => {
    sl.addEventListener('input', e => {
      ftValues[e.target.dataset.id] = parseInt(e.target.value);
      renderFtAll();          // windows are interdependent — re-render every dial
    });
  });

  document.getElementById('ft-reset').addEventListener('click', () => ftSetAll(() => 0));
  document.getElementById('ft-random').addEventListener('click',
    () => ftSetAll(() => Math.round((Math.random() * 2 - 1) * 100)));
  document.getElementById('ft-living')?.addEventListener('click', ftFindLiving);

  document.getElementById('ft-why-grid').innerHTML = FT_WHY.map(w => `
    <div class="ft-why-card">
      <div class="ft-why-icon">${w.icon}</div>
      <h4>${w.title}</h4>
      <p>${w.body}</p>
    </div>`).join('');

  renderFtAll();
}

function ftSliderHTML(c) {
  return `
    <div class="ft-const" data-id="${c.id}" style="--ft-color:${c.color}">
      <div class="ft-const-head">
        <span class="ft-const-icon">${c.icon}</span>
        <div class="ft-const-title">
          <span class="ft-const-name">${c.name} <em>${c.symbol}</em></span>
          <span class="ft-const-blurb">${c.blurb}</span>
        </div>
        <span class="ft-const-val" id="ft-val-${c.id}">×1.0</span>
      </div>
      <div class="ft-track">
        <div class="ft-window" id="ft-window-${c.id}"></div>
        <input type="range" class="ft-slider" data-id="${c.id}" min="-100" max="100" step="1" value="0">
      </div>
      <div class="ft-status" id="ft-status-${c.id}"></div>
    </div>`;
}

function ftMultiplier(v) { return Math.pow(10, v / 25); }

function ftFormatMult(v) {
  if (Math.abs(v) < 0.5) return '×1.0';
  const m = ftMultiplier(v);
  if (m >= 100)   return '×' + Math.round(m).toLocaleString();
  if (m >= 10)    return '×' + m.toFixed(0);
  if (m >= 1)     return '×' + m.toFixed(2);
  if (m >= 0.01)  return '×' + m.toFixed(3).replace(/0+$/, '');
  return '×' + m.toExponential(1);
}

// L map (orders of magnitude), optionally overriding one constant's value.
function ftLMap(overrideId, overrideV) {
  const L = {};
  FT_CONSTANTS.forEach(c => {
    L[c.id] = (c.id === overrideId ? overrideV : ftValues[c.id]) / 25;
  });
  return L;
}
function ftLFrom(v) { const L = {}; FT_CONSTANTS.forEach(c => { L[c.id] = v[c.id] / 25; }); return L; }
function ftReqsPass(L) { return FT_REQS.every(r => r.test(L)); }
function ftInCap(id, v) { const [lo, hi] = FT_LIMITS[id]; return v >= lo && v <= hi; }

// Contiguous life-permitting range for one constant, holding the others fixed.
function ftWindow(id) {
  let min = null, max = null;
  for (let v = -100; v <= 100; v++) {
    if (!ftInCap(id, v)) continue;
    if (ftReqsPass(ftLMap(id, v))) { if (min === null) min = v; max = v; }
  }
  return { min, max };
}

function renderFtConstant(id) {
  const c = FT_CONSTANTS.find(x => x.id === id);
  const v = ftValues[id];
  const win = ftWindow(id);
  const inWin = win.min !== null && v >= win.min && v <= win.max;

  const row = document.querySelector(`.ft-const[data-id="${id}"]`);
  const valEl = document.getElementById('ft-val-' + id);
  const winEl = document.getElementById('ft-window-' + id);
  const statusEl = document.getElementById('ft-status-' + id);

  if (valEl) valEl.textContent = ftFormatMult(v);
  if (row) row.classList.toggle('broken', !inWin);

  if (winEl) {
    if (win.min === null) { winEl.style.width = '0'; }
    else {
      winEl.style.left  = ((win.min + 100) / 2) + '%';
      winEl.style.width = ((win.max - win.min) / 2) + '%';
    }
  }

  if (statusEl) {
    let msg;
    if (inWin) msg = c.ok;
    else if (win.min === null) msg = 'No value for this constant can rescue the universe until you bring its partner constants back into balance.';
    else msg = v < win.min ? c.tooLow : c.tooHigh;
    statusEl.textContent = msg;
    statusEl.className = 'ft-status ' + (inWin ? 'ok' : 'broken');
  }
}

function renderFtAll() {
  FT_CONSTANTS.forEach(c => renderFtConstant(c.id));
  renderFtVerdict();
}

function ftSetAll(fn) {
  FT_CONSTANTS.forEach(c => {
    ftValues[c.id] = fn(c);
    const sl = document.querySelector(`.ft-slider[data-id="${c.id}"]`);
    if (sl) sl.value = ftValues[c.id];
  });
  renderFtAll();
}

// Build a genuinely different set of constants that still permits life, by choosing
// free parameters and letting the partner constants follow the constraints.
function ftFindLiving() {
  const rnd = (a, b) => a + Math.random() * (b - a);
  for (let t = 0; t < 400; t++) {
    const e = rnd(-0.5, 0.5);                 // electromagnetism, chosen freely
    const L = {
      em:        e,
      gravity:   e + rnd(-0.4, 0.4),
      strong:    0.3 * e + rnd(-0.10, 0.10),
      massratio: -e / 0.6 + rnd(-0.6, 0.6),
    };
    L.lambda = 0.5 * L.gravity + rnd(-0.07, 0.07);
    L.weak   = 0.2 * L.strong + rnd(-0.5, 0.5);

    const v = {};
    let capOk = true;
    FT_CONSTANTS.forEach(c => {
      v[c.id] = Math.round(L[c.id] * 25);
      if (!ftInCap(c.id, v[c.id])) capOk = false;
    });
    if (!capOk || !ftReqsPass(ftLFrom(v))) continue;
    const dist = FT_CONSTANTS.reduce((s, c) => s + Math.abs(v[c.id]), 0);
    if (dist < 18) continue;                  // must be clearly different from our universe
    ftSetAll(c => v[c.id]);
    return;
  }
  ftSetAll(() => 0);                          // fallback (should not happen)
}

function renderFtVerdict() {
  const el = document.getElementById('ft-verdict');
  if (!el) return;
  const L = ftLMap();
  const capOk  = FT_CONSTANTS.every(c => ftInCap(c.id, ftValues[c.id]));
  const failed = FT_REQS.filter(r => !r.test(L)).map(r => r.name);
  const alive  = capOk && failed.length === 0;

  if (alive) {
    const isOurs = FT_CONSTANTS.every(c => ftValues[c.id] === 0);
    el.className = 'ft-verdict alive';
    el.innerHTML = `
      <div class="ft-verdict-icon">🌍</div>
      <div class="ft-verdict-title">A universe that works</div>
      <p>${isOurs
        ? 'Stars ignite, atoms bond into molecules, heavy elements are forged and scattered — and after billions of years, life. This is roughly our universe.'
        : 'These constants are <strong>different from ours</strong>, yet the requirements still line up: stars, chemistry, heavy elements, life. A living universe with another set of numbers — no fine-tuner required.'}</p>`;
  } else {
    const reasons = failed.length ? failed.join('; ') : 'a constant is pushed past any workable value';
    el.className = 'ft-verdict dead';
    el.innerHTML = `
      <div class="ft-verdict-icon">💀</div>
      <div class="ft-verdict-title">A dead universe</div>
      <p>This universe can't: <strong>${reasons}</strong>. Nothing here can support life — but the windows aren't fixed: nudge the <em>partner</em> constants (or hit "Find another living universe") to bring them back into line.</p>`;
  }
}

// ── Media Tab ──────────────────────────────────────────────────────────────
let mediaData = null;
let mediaType = 'podcasts';

async function initMedia() {
  const panel = document.getElementById('media-panel');
  if (panel && !panel.dataset.init) {
    panel.dataset.init = '1';
    panel.querySelectorAll('.media-type-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        panel.querySelectorAll('.media-type-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        mediaType = btn.dataset.type;
        renderMediaGrid();
      });
    });
  }
  if (mediaData) { renderMediaGrid(); return; }
  const el = document.getElementById('media-grid');
  if (!el) return;
  el.innerHTML = Array(4).fill('<div class="skeleton" style="height:160px;border-radius:18px"></div>').join('');
  try {
    const r = await fetch('/api/media');
    mediaData = await r.json();
    renderMediaGrid();
  } catch (_) {
    el.innerHTML = '<div class="empty-state">Could not load media picks.</div>';
  }
}

function renderMediaGrid() {
  const el = document.getElementById('media-grid');
  if (!el || !mediaData) return;
  const items = mediaData[mediaType] || [];
  const typeLabel = { podcasts: 'Podcast', youtube: 'YouTube Channel', documentaries: 'Documentary' }[mediaType];
  el.innerHTML = items.map(item => {
    const host  = item.host || item.creator || '';
    const year  = item.year ? ` · ${item.year}` : '';
    const tags  = (item.tags || []).map(t => `<span class="media-tag">${escHtml(t)}</span>`).join('');
    return `<div class="media-card">
      <div class="media-card-top">
        <div class="media-card-icon">${item.icon}</div>
        <div class="media-card-meta">
          <div class="media-card-type">${typeLabel}</div>
          <div class="media-card-name">${escHtml(item.name)}</div>
          <div class="media-card-host">${escHtml(host)}${year}</div>
        </div>
      </div>
      <div class="media-card-desc">${escHtml(item.description)}</div>
      <div class="media-card-tags">${tags}</div>
    </div>`;
  }).join('');
}

// ── Random Quote Button ────────────────────────────────────────────────────
const STATIC_QUOTES = [
  { text: 'I regard the brain as a computer which will stop working when its components fail. There is no heaven or afterlife for broken-down computers.', author: 'Stephen Hawking' },
  { text: 'Forget Jesus. The stars died so that you could be here today.', author: 'Lawrence Krauss' },
  { text: 'If we are honest — and scientists have to be — we must admit that religion is a jumble of false assertions, with no basis in reality.', author: 'Paul Dirac' },
  { text: 'I would rather have questions that can\'t be answered than answers that can\'t be questioned.', author: 'Richard Feynman' },
  { text: 'The cosmos is all that is, or ever was, or ever will be.', author: 'Carl Sagan' },
  { text: 'That which can be asserted without evidence can be dismissed without evidence.', author: 'Christopher Hitchens' },
  { text: 'We are a way for the cosmos to know itself.', author: 'Carl Sagan' },
  { text: 'The word God is for me nothing more than the expression and product of human weaknesses.', author: 'Albert Einstein, 1954' },
  { text: 'We are all atheists about most of the gods humanity has ever believed in. Some of us just go one god further.', author: 'Richard Dawkins' },
  { text: 'Nothing in biology makes sense except in the light of evolution.', author: 'Theodosius Dobzhansky' },
  { text: 'The universe is under no obligation to make sense to you.', author: 'Neil deGrasse Tyson' },
  { text: 'Science is not only compatible with spirituality; it is a profound source of spirituality.', author: 'Carl Sagan' },
  { text: 'We have fossils. We win.', author: 'Richard Dawkins' },
  { text: 'The more I study science, the more I believe in God — this quote was NEVER said by Einstein. His actual view: God is a human weakness.', author: 'Fact-check note' },
  { text: 'Religion is an insult to human dignity. For good people to do evil things, that takes religion.', author: 'Steven Weinberg, Nobel Laureate' },
  { text: 'I cannot imagine a God who rewards and punishes the objects of his creation.', author: 'Albert Einstein' },
  { text: 'Doubt is not the opposite of faith. Credulity is.', author: 'Paul Tillich' },
  { text: 'The fact that a believer is happier than a skeptic is no more to the point than the fact that a drunk is happier than a sober man.', author: 'George Bernard Shaw' },
  { text: 'Man is descended from a hairy-tailed quadruped, probably arboreal in habits. If Darwin had known what we know now, he would have been even more confident.', author: 'Richard Dawkins' },
  { text: 'Where knowledge ends, religion begins.', author: 'Benjamin Disraeli' },
];

let currentQuoteIdx = -1;

function showRandomQuote() {
  const toast = document.getElementById('quote-toast');
  if (!toast) return;

  let pool = [...STATIC_QUOTES];
  if (ftData) pool.push(...ftData.map(s => ({ text: s.quote, author: s.name })));

  let idx;
  do { idx = Math.floor(Math.random() * pool.length); } while (idx === currentQuoteIdx && pool.length > 1);
  currentQuoteIdx = idx;
  const q = pool[idx];

  const qEl = document.getElementById('qt-quote-text');
  const aEl = document.getElementById('qt-author-text');
  if (qEl) qEl.textContent = `"${q.text}"`;
  if (aEl) aEl.textContent = `— ${q.author}`;

  toast.classList.add('open');
}

function closeQuoteToast() {
  document.getElementById('quote-toast')?.classList.remove('open');
}

function shareCurrentQuote() {
  const qText = document.getElementById('qt-quote-text')?.textContent || '';
  const aText = document.getElementById('qt-author-text')?.textContent || '';
  copyToClipboard(`${qText}\n${aText}`, document.querySelector('.qt-share'));
}

// ── Share / Copy utilities ─────────────────────────────────────────────────
function copyQuote(btn) {
  const card   = btn.closest('.mq-card');
  if (!card) return;
  const quote  = card.querySelector('.mq-quote')?.textContent?.trim() || '';
  const author = card.querySelector('.mq-author')?.textContent?.trim() || '';
  copyToClipboard(`"${quote}"\n— ${author}`, btn);
}

function copyToClipboard(text, btn) {
  const finish = () => {
    showCopyToast();
    if (btn) {
      const orig = btn.textContent;
      btn.textContent = '✓ Copied';
      btn.classList.add('copied');
      setTimeout(() => { btn.textContent = orig; btn.classList.remove('copied'); }, 2200);
    }
  };
  if (navigator.clipboard) {
    navigator.clipboard.writeText(text).then(finish).catch(() => fallbackCopy(text, finish));
  } else {
    fallbackCopy(text, finish);
  }
}

function fallbackCopy(text, cb) {
  const ta = document.createElement('textarea');
  ta.value = text; ta.style.cssText = 'position:fixed;opacity:0;top:-9999px';
  document.body.appendChild(ta); ta.focus(); ta.select();
  try { document.execCommand('copy'); } catch (_) {}
  document.body.removeChild(ta);
  if (cb) cb();
}

function showCopyToast() {
  const el = document.createElement('div');
  el.className = 'copy-toast';
  el.textContent = '✓ Copied to clipboard';
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 2400);
}

// ── Hero Search ────────────────────────────────────────────────────────────
let heroSearchData = null;

async function initHeroSearch() {
  const input   = document.getElementById('hero-search');
  const results = document.getElementById('hero-search-results');
  if (!input || !results || input.dataset.wired) return;
  input.dataset.wired = '1';

  async function ensureData() {
    if (heroSearchData) return;
    const [topicsR, sciR] = await Promise.all([
      fetch('/api/topics').then(r => r.json()).catch(() => []),
      fetch('/api/scientists').then(r => r.json()).catch(() => []),
    ]);
    heroSearchData = [
      ...topicsR.map(t => ({ type: 'topic',     icon: t.icon || '🔬',  name: t.title, sub: t.subtitle || t.category, slug: t.slug })),
      ...sciR.map(s    => ({ type: 'scientist',  icon: s.emoji || '🧑‍🔬', name: s.name,  sub: s.field,                  id:   s.id   })),
    ];
  }

  input.addEventListener('focus', ensureData);
  input.addEventListener('input', async () => {
    const q = input.value.trim().toLowerCase();
    if (!q) { results.classList.remove('open'); return; }
    await ensureData();
    const matches = heroSearchData.filter(item =>
      item.name.toLowerCase().includes(q) || (item.sub || '').toLowerCase().includes(q)
    ).slice(0, 8);
    if (!matches.length) { results.classList.remove('open'); return; }
    results.innerHTML = matches.map(item => `
      <div class="hsr-item" data-type="${item.type}" data-slug="${escAttr(item.slug || item.id || '')}">
        <div class="hsr-icon">${item.icon}</div>
        <div><div class="hsr-name">${escHtml(item.name)}</div><div class="hsr-sub">${escHtml(item.sub || '')}</div></div>
        <div class="hsr-type">${item.type}</div>
      </div>`).join('');
    results.classList.add('open');
    results.querySelectorAll('.hsr-item').forEach(el => {
      el.addEventListener('click', () => {
        results.classList.remove('open'); input.value = '';
        if (el.dataset.type === 'topic') openTopic(el.dataset.slug);
        else switchTab('freethinkers');
      });
    });
  });

  document.addEventListener('click', e => {
    if (!input.contains(e.target) && !results.contains(e.target)) results.classList.remove('open');
  });
}

// ── Universe Composition Bars ──────────────────────────────────────────────
function initCompositionBars() {
  const el = document.getElementById('composition-section');
  if (!el || el.dataset.init) return;
  el.dataset.init = '1';

  const bars = [
    { label: 'Dark Energy',     pct: 68.3, color: '#a855f7', note: 'Accelerating the expansion of the universe' },
    { label: 'Dark Matter',     pct: 26.8, color: '#00d4ff', note: 'Invisible — inferred from gravity alone' },
    { label: 'Ordinary Matter', pct: 4.9,  color: '#f97316', note: 'All atoms, stars, planets, life — everything you\'ve ever seen' },
    { label: 'Stars & Gas',     pct: 0.5,  color: '#fbbf24', note: 'Of that 4.9%, only ~0.5% is in luminous stars' },
  ];

  el.innerHTML = `
    <div class="comp-title">What the Universe Is Actually Made Of</div>
    <div class="comp-bars">
      ${bars.map(b => `
        <div class="comp-bar-row">
          <div class="comp-bar-label" style="color:${b.color}">${b.label}</div>
          <div class="comp-bar-track"><div class="comp-bar-fill" style="background:${b.color}" data-pct="${b.pct}"></div></div>
          <div class="comp-bar-pct">${b.pct}%</div>
          <div class="comp-bar-note">${b.note}</div>
        </div>`).join('')}
    </div>
    <p class="comp-note">Source: Planck Collaboration 2018. Everything humanity has ever directly observed — atoms, stars, galaxies — is less than 5% of the universe. The other 95% is dark matter and dark energy: real, confirmed by multiple independent measurements, and completely unexplained. Science is honest about this. Religion isn't honest about anything it doesn't know.</p>`;

  requestAnimationFrame(() => {
    el.querySelectorAll('.comp-bar-fill').forEach(bar => { bar.style.width = bar.dataset.pct + '%'; });
  });
}

// ── Modal Reading Progress Bar ─────────────────────────────────────────────
function initModalProgress() {
  const overlay = document.getElementById('modal-overlay');
  const bar     = document.getElementById('modal-scroll-progress');
  if (!overlay || !bar) return;

  bar.style.width = '0%';

  function onScroll() {
    const sh = overlay.scrollHeight - overlay.clientHeight;
    bar.style.width = (sh > 0 ? (overlay.scrollTop / sh) * 100 : 0) + '%';
  }

  overlay._progressHandler && overlay.removeEventListener('scroll', overlay._progressHandler);
  overlay._progressHandler = onScroll;
  overlay.addEventListener('scroll', onScroll);
}

// ── Articles Tab ───────────────────────────────────────────────────────────
let articlesLoaded = false;

async function initArticles() {
  if (articlesLoaded) return;
  articlesLoaded = true;
  const el = document.getElementById('articles-grid');
  if (!el) return;
  el.innerHTML = Array(4).fill('<div class="skeleton" style="height:260px;border-radius:20px"></div>').join('');
  try {
    const r = await fetch('/api/articles');
    const data = await r.json();
    el.innerHTML = data.map(a => `
      <div class="art-card" style="--art-color:${escAttr(a.color)}" onclick="openArticle('${escAttr(a.id)}')">
        <div class="art-card-top">
          <div class="art-icon">${a.icon}</div>
          <div class="art-read-time">⏱ ${a.read_time} min read</div>
        </div>
        <div class="art-cat">${CAT_LABELS[a.category] || a.category}</div>
        <div class="art-title">${escHtml(a.title)}</div>
        <div class="art-subtitle">${escHtml(a.subtitle)}</div>
        <div class="art-intro">${escHtml(a.intro.slice(0, 160))}…</div>
        <div class="art-cta">Read article →</div>
      </div>`).join('');
  } catch (_) {
    el.innerHTML = '<div class="empty-state">Could not load articles.</div>';
  }
}

async function openArticle(id) {
  const overlay = document.getElementById('modal-overlay');
  const body    = document.getElementById('modal-inner');
  overlay.classList.add('open');
  document.body.style.overflow = 'hidden';
  setTimeout(initModalProgress, 80);
  body.innerHTML = `<div class="modal-hero" style="padding:60px"><div class="skeleton" style="height:200px;border-radius:12px"></div></div>`;
  try {
    const r = await fetch('/api/article/' + id);
    const a = await r.json();
    body.innerHTML = renderArticleModal(a);
  } catch (_) {
    body.innerHTML = `<div style="padding:40px;color:var(--tx2)">Failed to load article.</div>`;
  }
}

function renderArticleModal(a) {
  const color = CAT_COLORS[a.category] || '#94a3b8';
  const sectionsHTML = (a.sections || []).map(s => `
    <div class="art-section">
      <div class="art-section-heading">${escHtml(s.heading)}</div>
      <div class="art-section-body">${escHtml(s.body)}</div>
    </div>`).join('');

  const takeawaysHTML = (a.key_takeaways || []).map(t => `
    <div class="fact-item">
      <span class="fact-bullet">◆</span>
      <span>${escHtml(t)}</span>
    </div>`).join('');

  const quoteHTML = a.quote ? `
    <div class="art-quote">
      <div class="art-quote-mark">"</div>
      <blockquote class="art-quote-text">${escHtml(a.quote.text)}</blockquote>
      <div class="art-quote-author">— ${escHtml(a.quote.author)}</div>
    </div>` : '';

  return `
    <div class="modal-hero" style="--modal-color:${color}">
      <span class="modal-icon">${a.icon || '📰'}</span>
      <div class="modal-cat-badge">${CAT_LABELS[a.category] || a.category} · ⏱ ${a.read_time} min read</div>
      <div class="modal-title">${escHtml(a.title)}</div>
      <div class="modal-subtitle">${escHtml(a.subtitle || '')}</div>
    </div>
    <div class="modal-body" style="--modal-color:${color}">
      <div class="modal-section">
        <div class="art-intro-full">${escHtml(a.intro)}</div>
      </div>
      ${sectionsHTML}
      ${takeawaysHTML ? `
      <div class="modal-section">
        <div class="modal-section-title">Key Takeaways</div>
        <div class="facts-list">${takeawaysHTML}</div>
      </div>` : ''}
      ${quoteHTML}
    </div>`;
}

// ── Fallacy Spotter ────────────────────────────────────────────────────────
let fallaciesLoaded = false;

async function initFallacies() {
  if (fallaciesLoaded) return;
  fallaciesLoaded = true;
  const el = document.getElementById('fallacies-grid');
  if (!el) return;
  el.innerHTML = Array(4).fill('<div class="skeleton" style="height:320px;border-radius:20px"></div>').join('');
  try {
    const r = await fetch('/api/fallacies');
    const data = await r.json();
    el.innerHTML = data.map(f => `
      <div class="fallacy-card" style="--fc-color:${escAttr(f.color)}">
        <div class="fallacy-top">
          <div class="fallacy-icon">${f.icon}</div>
          <div>
            <div class="fallacy-name">${escHtml(f.name)}</div>
            <div class="fallacy-aka">${escHtml(f.also_known_as || '')}</div>
          </div>
        </div>
        <div class="fallacy-def">${escHtml(f.definition)}</div>
        <div class="fallacy-why">${escHtml(f.why_wrong)}</div>
        <div class="fallacy-section-label">Classic example</div>
        <div class="fallacy-example">${escHtml(f.example)}</div>
        <div class="fallacy-section-label">How to respond</div>
        <div class="fallacy-rebuttal">${escHtml(f.rebuttal)}</div>
      </div>`).join('');
  } catch (_) {
    el.innerHTML = '<div class="empty-state">Could not load fallacies.</div>';
  }
}

// ── vs Scripture Tab ────────────────────────────────────────────────────────
let vsscriptLoaded = false;
let vsscriptData = null;

let vsscriptFilter = 'all';

async function initVsScript() {
  const panel = document.getElementById('vsscript-panel');
  if (panel && !panel.dataset.init) {
    panel.dataset.init = '1';
    panel.querySelectorAll('.vsscript-sub-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        panel.querySelectorAll('.vsscript-sub-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        const type = btn.dataset.vstype;
        const filterBar = document.getElementById('vsscript-filter-bar');
        if (filterBar) filterBar.style.display = type === 'scripture' ? 'flex' : 'none';
        renderVsScriptContent(type);
      });
    });
    const filterBar = document.getElementById('vsscript-filter-bar');
    if (filterBar) {
      filterBar.style.display = 'flex';
      filterBar.querySelectorAll('.vsscript-filter-btn').forEach(btn => {
        btn.addEventListener('click', () => {
          filterBar.querySelectorAll('.vsscript-filter-btn').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          vsscriptFilter = btn.dataset.vsfilter;
          renderVsScriptContent('scripture');
        });
      });
    }
  }
  if (vsscriptLoaded) { renderVsScriptContent('scripture'); return; }
  vsscriptLoaded = true;
  const el = document.getElementById('vsscript-content');
  if (!el) return;
  el.innerHTML = Array(4).fill('<div class="skeleton" style="height:100px;border-radius:18px;margin-bottom:16px"></div>').join('');
  try {
    const [scrR, dvaR] = await Promise.all([
      fetch('/api/scripture_vs_science').then(r => r.json()),
      fetch('/api/designed_vs_actual').then(r => r.json()),
    ]);
    vsscriptData = { scripture: scrR, design: dvaR };
    renderVsScriptContent('scripture');
  } catch (_) {
    el.innerHTML = '<div class="empty-state">Could not load data.</div>';
  }
}

function renderVsScriptContent(type) {
  const el = document.getElementById('vsscript-content');
  if (!el || !vsscriptData) return;
  if (type === 'scripture') {
    const rows = vsscriptFilter === 'all'
      ? vsscriptData.scripture
      : vsscriptData.scripture.filter(s => (s.scripture || 'Bible') === vsscriptFilter);
    el.innerHTML = `<div class="vsscript-list">${rows.map(s => {
      const isQuran = s.scripture === 'Quran';
      const badgeColor = isQuran ? '#1e8a4c' : '#7c3aed';
      const badgeLabel = isQuran ? '☪️ Quran' : '✝️ Bible';
      // First sentence of the claim for the compact header
      const claimShort = s.claim.split('.')[0].replace(/^Quran \S+ — /, '').replace(/^Genesis \S+ — /, '').replace(/^[A-Za-z]+ \S+ — /, '');
      return `<div class="vsscript-row">
        <div class="vsscript-row-header">
          <div class="vsscript-icon">${s.icon}</div>
          <div class="vsscript-header-text">
            <div class="vsscript-header-top">
              <span class="vsscript-scripture-badge" style="background:${badgeColor}">${badgeLabel}</span>
              <span class="vsscript-error-badge-sm">${escHtml(s.error)}</span>
            </div>
            <div class="vsscript-claim-short">${escHtml(claimShort)}</div>
          </div>
          <div class="vsscript-chevron">▾</div>
        </div>
        <div class="vsscript-row-body">
          <div class="vsscript-body-section">
            <div class="vsscript-body-label">📖 Religious Claim</div>
            <div class="vsscript-body-text">${escHtml(s.claim)}</div>
          </div>
          <div class="vsscript-body-section vsscript-science-section">
            <div class="vsscript-body-label">🔬 What Science Found</div>
            <div class="vsscript-body-text">${escHtml(s.what_science_says)}</div>
            ${s.sources ? `<div class="vsscript-sources">Sources: ${escHtml(s.sources)}</div>` : ''}
          </div>
        </div>
      </div>`;
    }).join('')}</div>`;
    el.querySelectorAll('.vsscript-row').forEach(row => {
      row.addEventListener('click', () => row.classList.toggle('open'));
    });
  } else {
    el.innerHTML = `<div class="dva-list">${vsscriptData.design.map(d => `
      <div class="dva-row">
        <div class="dva-aspect">${escHtml(d.aspect)}</div>
        <div class="dva-cols">
          <div class="dva-designed">
            <div class="dva-col-label">If Designed for Us</div>
            <div class="dva-col-text">${escHtml(d.designed)}</div>
          </div>
          <div class="dva-actual">
            <div class="dva-col-label">What We Actually Find</div>
            <div class="dva-col-text">${escHtml(d.actual)}</div>
          </div>
        </div>
        <div class="dva-verdict">⚡ ${escHtml(d.verdict)}</div>
      </div>`).join('')}</div>`;
  }
}

// ── Philosophy Tree ─────────────────────────────────────────────────────────
let argsLoaded = false;

async function initArgs() {
  if (argsLoaded) return;
  argsLoaded = true;
  const el = document.getElementById('args-list');
  if (!el) return;
  el.innerHTML = Array(3).fill('<div class="skeleton" style="height:76px;border-radius:20px"></div>').join('');
  try {
    const r = await fetch('/api/philosophy_tree');
    const data = await r.json();
    el.innerHTML = data.map(a => `
      <div class="arg-card" style="--arg-color:${escAttr(a.color)}">
        <div class="arg-header" onclick="this.closest('.arg-card').classList.toggle('open')">
          <div class="arg-icon">${a.icon}</div>
          <div class="arg-header-right">
            <div class="arg-name">${escHtml(a.name)}</div>
            <div class="arg-premise">${escHtml(a.premise)}</div>
          </div>
          <div class="arg-chevron">▾</div>
        </div>
        <div class="arg-body">
          <div class="arg-best">
            <div class="arg-best-label">Strongest Version of the Argument</div>
            <div class="arg-best-text">${escHtml(a.best_version)}</div>
          </div>
          <div class="arg-rebuttals-label">Complete Refutations</div>
          <div class="args-rebuttals">
            ${(a.rebuttals || []).map(rb => `
              <div class="arg-rebuttal">
                <div class="arg-rebuttal-title">✗ ${escHtml(rb.title)}</div>
                <div class="arg-rebuttal-body">${escHtml(rb.body)}</div>
              </div>`).join('')}
          </div>
        </div>
      </div>`).join('');
  } catch (_) {
    el.innerHTML = '<div class="empty-state">Could not load arguments.</div>';
  }
}

// ── Debate Mode ─────────────────────────────────────────────────────────────
let debateMode = 'atheist';
let debateHistory = [];

function setDebateMode(mode) {
  debateMode = mode;
  document.querySelectorAll('.debate-mode-btn').forEach(b =>
    b.classList.toggle('active', b.dataset.dmode === mode));
  debateHistory = [];
  const el = document.getElementById('debate-messages');
  if (el) el.innerHTML = `<div class="debate-empty"><div class="debate-empty-icon">⚔️</div>Choose an argument above or type your opening statement.</div>`;
}

const DEBATE_STARTERS = {
  'cosmological': 'Everything that begins to exist has a cause. The universe began to exist. Therefore, the universe has a cause — and that cause must be God.',
  'fine-tuning':  'The physical constants of the universe are so precisely calibrated for life that the probability of this occurring by chance is essentially zero. This demands a designer.',
  'morality':     'Without God, there is no objective morality — only subjective personal preference. But we all act as though some things are genuinely wrong. Objective morality requires a moral lawgiver: God.',
  'consciousness':'Science has no explanation for subjective consciousness — the "hard problem." The existence of inner experience is best explained by God or an immaterial soul.',
  'evil':         'If God is all-powerful and all-knowing, He could create free beings who always freely choose good. He chose not to. This means either He is not all-good, not all-powerful, or does not exist.',
  'experience':   'I have had a direct personal experience of God — a profound sense of presence and communication. This is the most direct evidence available. You cannot dismiss what I have personally experienced.',
};

async function startDebate(topic) {
  const opening = DEBATE_STARTERS[topic];
  if (!opening) return;
  debateHistory = [];
  const el = document.getElementById('debate-messages');
  if (el) el.innerHTML = '';
  if (debateMode === 'atheist') {
    appendDebateMsg('ai', opening);
    debateHistory.push({ role: 'assistant', content: opening });
  } else {
    appendDebateMsg('user', opening);
    debateHistory.push({ role: 'user', content: opening });
    await sendDebateToAI();
  }
}

async function sendDebateMessage() {
  const input = document.getElementById('debate-input');
  if (!input) return;
  const text = input.value.trim();
  if (!text) return;
  input.value = '';
  appendDebateMsg('user', text);
  debateHistory.push({ role: 'user', content: text });
  await sendDebateToAI();
}

async function sendDebateToAI() {
  const systemCtx = debateMode === 'atheist'
    ? 'You are a skilled religious apologist making the strongest possible case for theism (Kalam, fine-tuning, moral argument, Plantinga-style). You are confident, sophisticated, and press back on every concession. 2-3 paragraphs max.'
    : 'You are an expert atheist scientist-philosopher. You identify the logical fallacy, cite specific scientific evidence, and propose the naturalistic explanation. Cite scientists, experiments, numbers. Devastating but precise. 2-3 paragraphs max.';

  const typingEl = appendDebateMsg('ai', '…', true);
  try {
    // Gemini requires messages to strictly alternate user/model and start with user.
    // Pass systemCtx as 'system' field so we don't need to prepend fake messages.
    const apiMsgs = [...debateHistory];
    if (!apiMsgs.length || apiMsgs[0].role !== 'user') {
      apiMsgs.unshift({ role: 'user', content: 'The debate begins.' });
    }

    const res = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ system: systemCtx, messages: apiMsgs }),
    });
    if (!res.ok) throw new Error('API error');
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let full = '';
    typingEl.classList.remove('typing');
    const bubble = typingEl.querySelector('.debate-bubble');
    bubble.innerHTML = '';
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      dec.decode(value).split('\n').forEach(line => {
        if (!line.startsWith('data: ')) return;
        const d = line.slice(6).trim();
        if (d === '[DONE]') return;
        try {
          const { delta } = JSON.parse(d);
          if (delta) { full += delta; bubble.innerHTML = renderMarkdown(full); }
        } catch (_) {}
      });
      const msgBox = document.getElementById('debate-messages');
      if (msgBox) msgBox.scrollTop = msgBox.scrollHeight;
    }
    debateHistory.push({ role: 'assistant', content: full });
  } catch (_) {
    const bubble = typingEl.querySelector('.debate-bubble');
    if (bubble) bubble.textContent = 'Could not reach AI. Check your API key in .env.';
    typingEl.classList.remove('typing');
  }
}

function appendDebateMsg(role, text, typing = false) {
  const el = document.getElementById('debate-messages');
  if (!el) return null;
  const emptyEl = el.querySelector('.debate-empty');
  if (emptyEl) emptyEl.remove();
  const div = document.createElement('div');
  div.className = `debate-msg ${role}${typing ? ' typing' : ''}`;
  const avatar = role === 'ai' ? (debateMode === 'atheist' ? '✝️' : '⚛️') : '🧑';
  div.innerHTML = `<div class="debate-avatar">${avatar}</div><div class="debate-bubble">${escHtml(text)}</div>`;
  el.appendChild(div);
  el.scrollTop = el.scrollHeight;
  return div;
}

function initDebatePanel() {
  const panel = document.getElementById('debate-panel');
  if (!panel || panel.dataset.init) return;
  panel.dataset.init = '1';
  const el = document.getElementById('debate-messages');
  if (el && !el.children.length) {
    el.innerHTML = `<div class="debate-empty"><div class="debate-empty-icon">⚔️</div>Choose an argument above or type your opening statement.</div>`;
  }
  const input = document.getElementById('debate-input');
  if (input) {
    input.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendDebateMessage(); }
    });
  }
}

// ── Bootstrap ──────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Tab nav wiring
  document.querySelectorAll('.nav-btn[data-tab]').forEach(btn => {
    btn.addEventListener('click', () => switchTab(btn.dataset.tab));
  });

  // Mobile hamburger menu
  const navToggle = document.getElementById('nav-toggle');
  const headerEl = document.querySelector('header');
  if (navToggle && headerEl) {
    navToggle.addEventListener('click', () => {
      const open = headerEl.classList.toggle('nav-open');
      navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    // Close the menu when tapping outside it
    document.addEventListener('click', e => {
      if (headerEl.classList.contains('nav-open') && !headerEl.contains(e.target)) {
        headerEl.classList.remove('nav-open');
        navToggle.setAttribute('aria-expanded', 'false');
      }
    });
  }

  // Modal close
  document.getElementById('modal-overlay')?.addEventListener('click', e => {
    if (e.target === document.getElementById('modal-overlay')) closeModal();
  });
  document.getElementById('modal-close')?.addEventListener('click', closeModal);

  // Quiz modal close
  document.getElementById('quiz-overlay')?.addEventListener('click', e => {
    if (e.target === document.getElementById('quiz-overlay')) closeQuiz();
  });
  document.getElementById('quiz-close')?.addEventListener('click', closeQuiz);

  // Chat input
  const chatInput = document.getElementById('chat-input');
  if (chatInput) {
    chatInput.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
    });
    chatInput.addEventListener('input', () => {
      chatInput.style.height = 'auto';
      chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + 'px';
    });
  }
  document.getElementById('chat-send')?.addEventListener('click', sendMessage);

  // Phrase rotators (hero + footer synced)
  initPhraseRotators();

  // Boot into home
  switchTab('home');
});

// ══════════════════════════════════════════════════════════════════════════
// BK357 ROBOTS — live exoplanet habitability search
// Data: /api/exo/scan (NASA Exoplanet Archive, analysed server-side by
// exoplanet_scan.py). Sky photos: real Digitized Sky Survey (DSS2) plates
// served by CDS hips2fits at each host star's coordinates.
// ══════════════════════════════════════════════════════════════════════════
const EXO_ROBOTS = [
  { id: 'BK-01', name: 'ARCHIVIST', icon: '🗄️', job: 'Pulls every confirmed exoplanet from the NASA Exoplanet Archive' },
  { id: 'BK-02', name: 'SENTINEL',  icon: '🛰️', job: 'Pulls unconfirmed TESS transit candidates (TOIs)' },
  { id: 'BK-03', name: 'THERMO',    icon: '🌡️', job: 'Computes each star\'s habitable zone (Kopparapu et al. 2014)' },
  { id: 'BK-04', name: 'GEOLOGIST', icon: '🪨', job: 'Classifies rock vs gas from planet radius (Rogers 2015; Fulton 2017)' },
  { id: 'BK-05', name: 'SPECTRO',   icon: '🌈', job: 'Ranks targets JWST could probe for air (Kempton et al. 2018)' },
  { id: 'BK-06', name: 'OPTIC',     icon: '🔭', job: 'Fetches real sky-survey photographs of every host star' },
];

const EXO_ZONE = {
  conservative: { label: 'Conservative HZ', cls: 'z-cons' },
  optimistic:   { label: 'Optimistic HZ',   cls: 'z-opt' },
  hot:  { label: 'Too hot',  cls: 'z-hot' },
  cold: { label: 'Too cold', cls: 'z-cold' },
};
const EXO_SIZE = {
  rocky: 'Probably rocky', transitional: 'Radius valley', 'sub-neptune': 'Sub-Neptune',
  neptune: 'Neptune-like', giant: 'Gas giant', unknown: 'Size unknown',
};
const EXO_PAGE = 24;
let exo = { data: null, gallery: [], view: 'confirmed', shown: EXO_PAGE, galKind: 'all' };

function exoSky(p, px, fovDeg) {
  if (p.ra == null || p.dec == null) return '';
  return 'https://alasky.cds.unistra.fr/hips-image-services/hips2fits?hips=CDS%2FP%2FDSS2%2Fcolor'
    + `&width=${px}&height=${px}&fov=${fovDeg}&projection=TAN&coordsys=icrs`
    + `&ra=${p.ra}&dec=${p.dec}&format=jpg`;
}
function exoNum(x, d = 2) {
  if (x == null || !isFinite(x)) return '—';
  return Number(x).toLocaleString(undefined, { maximumFractionDigits: d, minimumFractionDigits: 0 });
}
function exoC(k) { return k == null ? '—' : `${Math.round(k)} K (${Math.round(k - 273.15)} °C)`; }
function exoSleep(ms) { return new Promise(r => setTimeout(r, ms)); }

function initExo() {
  const panel = document.getElementById('exo-panel');
  if (panel.dataset.init) return;
  panel.dataset.init = '1';

  document.getElementById('exo-crew').innerHTML = EXO_ROBOTS.map(r => `
    <div class="exo-bot" id="bot-${r.id}">
      <div class="exo-bot-top">
        <span class="exo-bot-icon">${r.icon}</span>
        <span class="exo-bot-light" title="status"></span>
      </div>
      <div class="exo-bot-id">${r.id} · ${r.name}</div>
      <div class="exo-bot-job">${r.job}</div>
      <div class="exo-bot-status">standby</div>
    </div>`).join('');

  document.getElementById('exo-methods').innerHTML = exoMethodsHTML();
  bindExoControls();
  runExoMission();
  loadExoGallery();
}

function exoBot(id, state, text) {
  const el = document.getElementById('bot-' + id);
  if (!el) return;
  el.dataset.state = state;
  el.querySelector('.exo-bot-status').textContent = text;
}

function exoLog(html, cls = '') {
  const log = document.getElementById('exo-log');
  const t = new Date().toISOString().slice(11, 19);
  const line = document.createElement('div');
  line.className = 'exo-log-line ' + cls;
  line.innerHTML = `<span class="exo-log-t">${t}</span> ${html}`;
  log.appendChild(line);
  log.scrollTop = log.scrollHeight;
}

async function runExoMission() {
  exoLog('<b>BK357</b> mission start: search for potentially habitable worlds beyond the Solar System.');
  exoBot('BK-01', 'run', 'querying…'); exoBot('BK-02', 'run', 'querying…');
  exoLog('<b>BK-01</b> → NASA Exoplanet Archive TAP · table <code>pscomppars</code>');
  exoLog('<b>BK-02</b> → NASA Exoplanet Archive TAP · table <code>toi</code> (dispositions PC, APC)');

  let d;
  try {
    const res = await fetch('/api/exo/scan');
    d = await res.json();
    if (!res.ok) throw new Error(d.error || res.status);
  } catch (err) {
    exoBot('BK-01', 'err', 'offline'); exoBot('BK-02', 'err', 'offline');
    exoLog(`<b>ERROR</b> archive unreachable (${escHtml(String(err.message || err))}). Try again in a minute.`, 'err');
    return;
  }
  exo.data = d;
  const c = d.stats.confirmed, k = d.stats.candidates;
  document.getElementById('exo-log-time').textContent = 'data: ' + d.generated_utc;

  const steps = [
    () => { exoBot('BK-01', 'ok', `${exoNum(c.scanned)} planets`);
            exoLog(`<b>BK-01</b> received <b>${exoNum(c.scanned)}</b> confirmed exoplanets; ${exoNum(c.usable)} have enough star + orbit data to analyse.`); },
    () => { exoBot('BK-02', 'ok', `${exoNum(k.scanned)} signals`);
            exoLog(`<b>BK-02</b> received <b>${exoNum(k.scanned)}</b> unconfirmed TESS candidates; ${exoNum(k.usable)} analysable.`); },
    () => { exoBot('BK-03', 'run', 'computing…');
            exoLog('<b>BK-03</b> computing habitable-zone flux limits for every host star: S<sub>eff</sub>(T<sub>eff</sub>) polynomials, 1 M⊕ case.'); },
    () => { exoBot('BK-03', 'ok', `${c.hz_optimistic + k.hz_optimistic} in zone`);
            exoLog(`<b>BK-03</b> <b>${c.hz_optimistic}</b> confirmed planets and <b>${k.hz_optimistic}</b> candidates receive habitable-zone starlight (${c.hz_conservative} + ${k.hz_conservative} in the stricter conservative zone).`); },
    () => { exoBot('BK-04', 'run', 'classifying…');
            exoLog('<b>BK-04</b> applying size cuts: &lt;1.6 R⊕ likely rocky · 1.6–2.0 radius valley · &gt;2 gas-enveloped.'); },
    () => { exoBot('BK-04', 'ok', `${c.hz_small + k.hz_small} small`);
            exoLog(`<b>BK-04</b> of those, <b>${c.hz_small + k.hz_small}</b> are small enough to plausibly be rocky. Tier A (best case): <b class="ok">${c.tier_a}</b> confirmed, <b class="ok">${k.tier_a}</b> candidate.`); },
    () => { exoBot('BK-05', 'ok', 'TSM ranked');
            exoLog('<b>BK-05</b> transmission-spectroscopy metric computed for transiting worlds (needs radius, mass, star size, J magnitude).'); },
    () => { exoBot('BK-06', 'ok', 'DSS2 linked');
            exoLog('<b>BK-06</b> linking real Digitized Sky Survey photographs at each host star\'s coordinates.');
            exoLog('<b>BK357</b> scan complete. Reminder: <i>habitable ≠ inhabited</i>. No biosignature has been confirmed on any exoplanet.', 'ok'); },
  ];
  for (const s of steps) { s(); await exoSleep(420); }

  renderExoFunnel();
  document.getElementById('exo-results').hidden = false;
  renderExoGrid();
}

function renderExoFunnel() {
  const c = exo.data.stats.confirmed, k = exo.data.stats.candidates;
  const rows = [
    ['Scanned', c.scanned, k.scanned],
    ['Enough data', c.usable, k.usable],
    ['Habitable zone (optimistic)', c.hz_optimistic, k.hz_optimistic],
    ['Habitable zone (conservative)', c.hz_conservative, k.hz_conservative],
    ['In zone and small (<2 R⊕)', c.hz_small, k.hz_small],
    ['Tier A', c.tier_a, k.tier_a],
  ];
  const max = Math.max(c.scanned, k.scanned);
  const w = n => Math.max(1.5, Math.sqrt(n / max) * 82);   // sqrt scale: small counts stay visible
  document.getElementById('exo-funnel').innerHTML = `
    <div class="exo-funnel-head"><span>Pipeline</span><span class="fc">Confirmed</span><span class="ft">TESS candidates</span></div>
    ${rows.map(([lab, a, b]) => `
      <div class="exo-frow">
        <div class="exo-flab">${lab}</div>
        <div class="exo-fbars">
          <div class="exo-fbar fc" style="width:${w(a)}%"><span>${exoNum(a)}</span></div>
          <div class="exo-fbar ft" style="width:${w(b)}%"><span>${exoNum(b)}</span></div>
        </div>
      </div>`).join('')}
    <div class="exo-fnote">Bar widths use a square-root scale so the small final counts stay visible.</div>`;
}

function bindExoControls() {
  document.querySelectorAll('.exo-seg-btn').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('.exo-seg-btn').forEach(x => x.classList.toggle('active', x === b));
    exo.view = b.dataset.view; exo.shown = EXO_PAGE; renderExoGrid();
  }));
  ['exo-search', 'exo-tier', 'exo-sort'].forEach(id =>
    document.getElementById(id).addEventListener('input', () => { exo.shown = EXO_PAGE; renderExoGrid(); }));
  document.getElementById('exo-more').addEventListener('click', () => { exo.shown += EXO_PAGE; renderExoGrid(); });

  document.getElementById('exo-grid').addEventListener('click', e => {
    const card = e.target.closest('.exo-card');
    if (card) openExoReport(card.dataset.name);
  });
  document.getElementById('exo-grid').addEventListener('keydown', e => {
    const card = e.target.closest('.exo-card');
    if (card && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); openExoReport(card.dataset.name); }
  });

  const ov = document.getElementById('exo-overlay');
  ov.addEventListener('click', e => { if (e.target === ov) closeExoReport(); });
  document.getElementById('exo-close').addEventListener('click', closeExoReport);
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && ov.classList.contains('open')) closeExoReport(); });

  document.querySelectorAll('.exo-chip').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('.exo-chip').forEach(x => x.classList.toggle('active', x === b));
    exo.galKind = b.dataset.kind; renderExoGallery();
  }));
}

function exoList() {
  const d = exo.data;
  let list;
  if (exo.view === 'confirmed') list = d.confirmed;
  else if (exo.view === 'candidates') list = d.candidates;
  else list = [...d.new_candidates, ...d.new_confirmed];

  const tiers = document.getElementById('exo-tier').value;
  const q = document.getElementById('exo-search').value.trim().toLowerCase();
  const sort = document.getElementById('exo-sort').value;
  list = list.filter(p => tiers.includes(p.tier) &&
    (!q || p.name.toLowerCase().includes(q) || (p.host || '').toLowerCase().includes(q)));

  const by = {
    esi:  (a, b) => (b.esi ?? -1) - (a.esi ?? -1),
    dist: (a, b) => (a.dist_ly ?? 1e9) - (b.dist_ly ?? 1e9),
    tsm:  (a, b) => (b.tsm ?? -1) - (a.tsm ?? -1),
  }[sort];
  return by ? [...list].sort(by) : list;
}

function renderExoGrid() {
  if (!exo.data) return;
  const d = exo.data, list = exoList();
  const note = document.getElementById('exo-view-note');
  if (exo.view === 'confirmed') {
    note.innerHTML = `<b>${list.length}</b> confirmed planets match. These are real, peer-reviewed planets. "Potentially habitable" means the right
      starlight and size for surface liquid water <i>if</i> the planet has a suitable atmosphere, which no one has yet measured for any of them.`;
  } else if (exo.view === 'candidates') {
    note.innerHTML = `<span class="exo-warn">⚠ Not confirmed planets.</span> <b>${list.length}</b> TESS signals would sit in their star's habitable zone
      <i>if they are real</i>. This is the robots' own shortlist. Real discoveries start the same way: a candidate gets follow-up observations
      (ground photometry, spectroscopy, radial velocity) until it is confirmed or rejected.`;
  } else {
    note.innerHTML = `The most recently flagged TESS candidates in a habitable zone, plus habitable-zone planets confirmed in
      ${d.stats.latest_disc_year - 1}–${d.stats.latest_disc_year}. These are the newest worlds on the robots' radar.`;
  }

  const grid = document.getElementById('exo-grid');
  if (!list.length) {
    grid.innerHTML = '<div class="exo-empty">No worlds match these filters.</div>';
    document.getElementById('exo-more').hidden = true;
    return;
  }
  grid.innerHTML = list.slice(0, exo.shown).map(exoCardHTML).join('');
  document.getElementById('exo-more').hidden = list.length <= exo.shown;
}

function exoCardHTML(p) {
  const z = EXO_ZONE[p.zone] || {};
  const img = exoSky(p, 320, 0.1);
  const meta = p.kind === 'candidate'
    ? `${p.disposition === 'APC' ? 'Ambiguous candidate' : 'Planet candidate'} · flagged ${escHtml(p.toi_created || '?')}`
    : `Found ${p.disc_year || '?'} · ${escHtml(p.disc_method || '')}`;
  return `
    <div class="exo-card ${p.kind === 'candidate' ? 'is-cand' : ''}" data-name="${escHtml(p.name)}" tabindex="0" role="button"
         aria-label="Robot report for ${escHtml(p.name)}">
      <div class="exo-card-img">
        ${img ? `<img src="${img}" alt="Real sky-survey photograph of the field around ${escHtml(p.host || p.name)}" loading="lazy"
             onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'exo-img-fail',textContent:'sky image unavailable'}))">` : ''}
        <div class="exo-reticle"></div>
        <span class="exo-tier exo-tier-${p.tier}">${p.tier}</span>
        ${p.kind === 'candidate' ? '<span class="exo-cand-flag">UNCONFIRMED</span>' : ''}
        <span class="exo-img-cap">DSS2 photo · host star at centre</span>
      </div>
      <div class="exo-card-body">
        <div class="exo-card-name">${escHtml(p.name)}</div>
        <div class="exo-card-host">${escHtml(p.host || '')}${p.dist_ly ? ` · ${exoNum(p.dist_ly, 1)} ly` : ''}</div>
        <div class="exo-badges">
          <span class="exo-zone ${z.cls}">${z.label}</span>
          <span class="exo-size">${EXO_SIZE[p.size_class]}</span>
        </div>
        <div class="exo-stats">
          <div><b>${exoNum(p.radius, 2)}</b><span>R⊕</span></div>
          <div><b>${exoNum(p.insol, 2)}</b><span>Earth flux</span></div>
          <div><b>${p.teq_a03 != null ? Math.round(p.teq_a03) : '—'}</b><span>Teq K</span></div>
          <div><b>${exoNum(p.esi, 2)}</b><span>ESI</span></div>
        </div>
        <div class="exo-card-meta">${meta}</div>
      </div>
    </div>`;
}

function exoFind(name) {
  const d = exo.data;
  return [...d.confirmed, ...d.candidates].find(p => p.name === name);
}

function exoHzDiagram(p) {
  // Flux axis, log scale, hot (left) → cold (right)
  const SMAX = 4, SMIN = 0.1;
  const x = s => {
    const v = (Math.log10(SMAX) - Math.log10(Math.min(SMAX, Math.max(SMIN, s)))) / (Math.log10(SMAX) - Math.log10(SMIN));
    return (v * 100).toFixed(2);
  };
  const h = p.hz;
  const ticks = [4, 2, 1, 0.5, 0.25, 0.1];
  return `
    <div class="exo-hz">
      <div class="exo-hz-title">Where this planet sits in its star's habitable zone <small>(starlight received, Earth = 1)</small></div>
      <div class="exo-hz-track">
        <div class="exo-hz-band opt" style="left:${x(h.recent_venus)}%;width:${x(h.early_mars) - x(h.recent_venus)}%"></div>
        <div class="exo-hz-band cons" style="left:${x(h.runaway)}%;width:${x(h.max_greenhouse) - x(h.runaway)}%"></div>
        <div class="exo-hz-earth" style="left:${x(1)}%"><span>Earth's flux</span></div>
        <div class="exo-hz-planet" style="left:${x(p.insol)}%"><span>${escHtml(p.name)}${p.insol > SMAX || p.insol < SMIN ? ' (off scale)' : ''}</span></div>
      </div>
      <div class="exo-hz-axis">${ticks.map(t => `<span style="left:${x(t)}%">${t}</span>`).join('')}</div>
      <div class="exo-hz-key">
        <span><i class="cons"></i>Conservative: runaway greenhouse ${exoNum(h.runaway, 3)} → maximum greenhouse ${exoNum(h.max_greenhouse, 3)} S⊕</span>
        <span><i class="opt"></i>Optimistic: recent Venus ${exoNum(h.recent_venus, 3)} → early Mars ${exoNum(h.early_mars, 3)} S⊕</span>
      </div>
    </div>`;
}

function openExoReport(name) {
  const p = exoFind(name);
  if (!p) return;
  const z = EXO_ZONE[p.zone] || {};
  const rows = [
    ['Status', p.kind === 'candidate' ? `TESS ${p.disposition === 'APC' ? 'ambiguous planet candidate' : 'planet candidate'} (unconfirmed)` : 'Confirmed exoplanet'],
    ['Host star', `${escHtml(p.host || '—')}${p.spectype ? ` · ${escHtml(p.spectype)}` : ''}`],
    ['Distance', p.dist_ly ? `${exoNum(p.dist_ly, 1)} light-years (${exoNum(p.dist_pc, 2)} pc)` : '—'],
    ['Star temperature', p.teff ? `${exoNum(p.teff, 0)} K (Sun: 5772 K)` : '—'],
    ['Star radius / luminosity', `${exoNum(p.rstar, 3)} R☉ · ${p.lum != null ? exoNum(p.lum, 5) + ' L☉' : '—'}`],
    ['Planet radius', p.radius != null ? `${exoNum(p.radius, 3)} R⊕ (${EXO_SIZE[p.size_class].toLowerCase()})` : '—'],
    ['Planet mass', p.mass != null ? `${exoNum(p.mass, 3)} M⊕${p.mass_kind ? ` <small>(${escHtml(p.mass_kind)})</small>` : ''}` : '—'],
    ['Orbital period', p.period != null ? `${exoNum(p.period, 3)} days` : '—'],
    ['Orbit size', p.a != null ? `${exoNum(p.a, 4)} AU` : '—'],
    ['Eccentricity', p.ecc != null ? exoNum(p.ecc, 3) : '—'],
    ['Starlight received', `${exoNum(p.insol, 3)} × Earth's${p.insol_derived ? ' <small>(computed by robots)</small>' : ''}`],
    ['Equilibrium temp. (albedo 0.3)', exoC(p.teq_a03) + ' <small>· Earth: 255 K, actual surface 288 K thanks to greenhouse warming</small>'],
    ['Earth Similarity Index', p.esi != null ? `${exoNum(p.esi, 3)} <small>(Earth = 1.000)</small>` : '—'],
  ];
  if (p.kind === 'confirmed') {
    rows.push(['Discovered', `${p.disc_year || '—'} · ${escHtml(p.disc_method || '')}${p.disc_facility ? ` · ${escHtml(p.disc_facility)}` : ''}`]);
    rows.push(['Transits its star?', p.transits ? 'Yes, so its atmosphere can be probed by transmission spectroscopy' : 'No, so transmission spectroscopy is impossible']);
    rows.push(['JWST transmission metric', p.tsm != null
      ? `${exoNum(p.tsm, 1)} <small>(${p.radius < 1.5 ? (p.tsm >= 10 ? 'above' : 'below') + ' the Kempton et al. threshold of 10 for terrestrial planets' : (p.tsm >= 90 ? 'above' : 'below') + ' the Kempton et al. threshold of 90 for this size'})</small>`
      : '—']);
    if (p.n_planets) rows.push(['Planets in system', p.n_planets]);
  } else {
    rows.push(['TESS magnitude', exoNum(p.tmag, 2)]);
  }

  const next = p.kind === 'candidate'
    ? 'Next steps to confirm: ground-based photometry to rule out nearby eclipsing binaries, high-resolution imaging, reconnaissance spectroscopy of the star, and a radial-velocity mass measurement.'
    : p.transits
      ? 'Next step: JWST transmission or thermal-emission observations to test whether it has an atmosphere at all, then look for gases like CO₂, H₂O, CH₄ and O₃.'
      : 'It does not transit, so its atmosphere cannot be probed by transmission. Future reflected-light missions (e.g. ELT instruments, NASA\'s Habitable Worlds Observatory) aim to image planets like this directly.';

  document.getElementById('exo-modal-inner').innerHTML = `
    <div class="exo-rep">
      <div class="exo-rep-head">
        <figure class="exo-rep-img">
          <div class="exo-rep-frame">
            <img src="${exoSky(p, 560, 0.1)}" alt="Real Digitized Sky Survey photograph centred on ${escHtml(p.host || p.name)}">
            <div class="exo-reticle"></div>
          </div>
          <figcaption>Real photograph: Digitized Sky Survey (DSS2, colour), 6′ × 6′ field centred on the host star. The planet
            itself is far too faint and too close to its star to see. Survey plates date from the 1980s–90s, so fast-moving
            nearby stars can appear slightly off-centre. Credit: STScI / Palomar / UK Schmidt, via CDS hips2fits.</figcaption>
        </figure>
        <div class="exo-rep-title">
          <div class="exo-rep-kicker">BK357 ROBOT REPORT</div>
          <h2>${escHtml(p.name)}</h2>
          <div class="exo-badges">
            <span class="exo-tier exo-tier-${p.tier}">Tier ${p.tier}</span>
            <span class="exo-zone ${z.cls}">${z.label}</span>
            <span class="exo-size">${EXO_SIZE[p.size_class]}</span>
            ${p.kind === 'candidate' ? '<span class="exo-cand-flag inline">UNCONFIRMED</span>' : ''}
          </div>
          ${p.esi != null ? `<div class="exo-esi"><div class="exo-esi-bar"><i style="width:${p.esi * 100}%"></i></div>
            <span>Earth Similarity ${exoNum(p.esi, 3)}</span></div>` : ''}
          <p class="exo-next">${next}</p>
          ${p.archive_url ? `<a class="exo-link" href="${p.archive_url}" target="_blank" rel="noopener">
            ${p.kind === 'candidate' ? 'Open on ExoFOP-TESS ↗' : 'Open on NASA Exoplanet Archive ↗'}</a>` : ''}
        </div>
      </div>
      ${exoHzDiagram(p)}
      <table class="exo-table">${rows.map(([k, v]) => `<tr><th>${k}</th><td>${v}</td></tr>`).join('')}</table>
      ${p.caveats.length ? `<div class="exo-caveats"><h4>⚠ Robot caveats</h4><ul>${p.caveats.map(c => `<li>${escHtml(c)}</li>`).join('')}</ul></div>` : ''}
    </div>`;
  document.getElementById('exo-overlay').classList.add('open');
  document.body.style.overflow = 'hidden';
}

function closeExoReport() {
  document.getElementById('exo-overlay').classList.remove('open');
  document.body.style.overflow = '';
}

async function loadExoGallery() {
  try {
    exo.gallery = await (await fetch('/api/exo/gallery')).json();
    renderExoGallery();
  } catch {
    document.getElementById('exo-gallery').innerHTML = '<div class="exo-empty">Gallery unavailable.</div>';
  }
}

function renderExoGallery() {
  const items = exo.gallery.filter(g => exo.galKind === 'all' || g.kind === exo.galKind);
  document.getElementById('exo-gallery').innerHTML = items.map(g => `
    <figure class="exo-gal-item">
      <a href="${g.page}" target="_blank" rel="noopener" class="exo-gal-img">
        <img src="${g.src}" alt="${escHtml(g.title)}: ${escHtml(g.kind)}, ${escHtml(g.telescope)}" loading="lazy">
        <span class="exo-gal-kind">${escHtml(g.kind)}</span>
      </a>
      <figcaption>
        <div class="exo-gal-title">${escHtml(g.title)}</div>
        <div class="exo-gal-scope">${escHtml(g.telescope)} · ${g.year}</div>
        <p>${escHtml(g.caption)}</p>
        <p class="exo-gal-life"><b>For life:</b> ${escHtml(g.life)}</p>
        <div class="exo-gal-credit">Credit: ${escHtml(g.credit)} · <a href="${g.page}" target="_blank" rel="noopener">source ↗</a></div>
      </figcaption>
    </figure>`).join('');
}

function exoMethodsHTML() {
  const M = [
    { t: 'Habitable zone', b: `The range of starlight in which a rocky planet with an Earth-like atmosphere could keep surface liquid water.
        Limits are polynomials in stellar temperature from 1-D climate models: <b>runaway greenhouse → maximum greenhouse</b> (conservative) and
        <b>recent Venus → early Mars</b> (optimistic, based on evidence that early Mars and Venus once had water).`,
      c: 'Kopparapu et al. 2014, ApJL 787 L29' },
    { t: 'Starlight received', b: `Taken from the archive when available. Otherwise S = L / (a²√(1−e²)), where L comes from the star's radius and
        temperature and <i>a</i> from Kepler's third law. The √(1−e²) term averages the flux over an eccentric orbit.`,
      c: 'Stefan–Boltzmann law; Kepler III' },
    { t: 'Rock or gas?', b: `Few planets above ~1.6 Earth radii are pure rock. Between 1.5 and 2.0 R⊕ the population thins out (the "radius valley"),
        and larger planets mostly hold thick H/He envelopes. When only a mass is known, radius is estimated with a mass–radius relation and flagged.`,
      c: 'Rogers 2015; Fulton et al. 2017; Chen & Kipping 2017' },
    { t: 'Earth Similarity Index', b: `ESI = 1 − √(½[((S−1)/(S+1))² + ((R−1)/(R+1))²]), using starlight S and radius R relative to Earth.
        It measures similarity, <b>not</b> the probability of life. Venus-like and Earth-like worlds can score alike.`,
      c: 'Schulze-Makuch et al. 2011; PHL @ UPR Arecibo' },
    { t: 'Equilibrium temperature', b: `T<sub>eq</sub> = 278.6 K · S<sup>¼</sup> · (1−A)<sup>¼</sup> with Bond albedo A = 0.3 and heat spread over the whole planet.
        Earth's is 255 K, yet its real surface averages 288 K because of the greenhouse effect. T<sub>eq</sub> is never the surface temperature.`,
      c: 'Radiative balance' },
    { t: 'JWST observability', b: `The Transmission Spectroscopy Metric estimates the signal-to-noise JWST would get from a planet's atmosphere during transit.
        Suggested cut-offs: >10 for terrestrial planets, >90 for larger ones. It applies only to planets that transit.`,
      c: 'Kempton et al. 2018, PASP 130, 114401' },
    { t: 'Red-dwarf caveats', b: `Most habitable-zone planets found so far orbit M dwarfs. Their zones lie so close in that planets are probably tidally
        locked, and young M dwarfs flare violently. JWST has not yet confirmed an atmosphere on any TRAPPIST-1 planet: b and c look bare or
        nearly so, and for habitable-zone e only a thick hydrogen-rich envelope has been ruled out.`,
      c: 'Barnes 2017; Greene et al. 2023; Zieba et al. 2023; JWST TRAPPIST-1 e results 2025' },
    { t: 'Habitable ≠ inhabited', b: `Every claim of a biosignature on an exoplanet so far (e.g. DMS on K2-18 b) remains unconfirmed or disputed. The robots find
        <i>places worth looking</i>, not life. A confirmed detection would need several independent gases out of chemical equilibrium,
        replicated by separate teams.`,
      c: 'Scientific consensus as of 2026' },
  ];
  return M.map(m => `
    <div class="exo-method"><h4>${m.t}</h4><p>${m.b}</p><div class="exo-cite">${m.c}</div></div>`).join('');
}

// ══════════════════════════════════════════════════════════════════════════
// BK357 SKY SCANNER — live ZTF transients (ALeRCE) · VSX vetting · TNS check
// ══════════════════════════════════════════════════════════════════════════
let sky = { data: null, filter: 'all' };

function initSky() {
  const panel = document.getElementById('sky-panel');
  if (panel.dataset.init) return;
  panel.dataset.init = '1';
  document.getElementById('sky-grid').addEventListener('click', e => {
    const b = e.target.closest('.sky-track-btn');
    if (!b) return;
    const o = sky.data.objects.find(x => x.oid === b.dataset.oid);
    if (o) { skyTrack(o); document.querySelector('.sky-window').scrollIntoView({ behavior: 'smooth', block: 'center' }); }
  });
  document.getElementById('sky-filters').addEventListener('click', e => {
    const b = e.target.closest('.exo-chip');
    if (!b) return;
    sky.filter = b.dataset.hunt;
    document.querySelectorAll('#sky-filters .exo-chip').forEach(x => x.classList.toggle('active', x === b));
    renderSkyGrid();
  });
  loadSky();
}

async function loadSky() {
  try {
    const res = await fetch('/api/sky/scan');
    const d = await res.json();
    if (!res.ok) throw new Error(d.error || res.status);
    sky.data = d;
  } catch (err) {
    document.getElementById('sky-grid').innerHTML =
      `<div class="exo-empty">Scanner offline: ${escHtml(String(err.message || err))}. The public alert services may be busy. Try again shortly.</div>`;
    return;
  }
  renderSkyStatus();
  renderSkyFilters();
  renderSkyGrid();
  initSkyWindow();
  startSkyLive();
}

// Say plainly whether this list was scanned just now or is the robots' saved hourly scan, and how old it is.
function skyScanLabel(d) {
  const made = d.generated_iso ? new Date(d.generated_iso) : null;
  if (!made || isNaN(made)) return `Scan ${escHtml(d.generated_utc)}`;
  const min = Math.max(0, Math.round((Date.now() - made) / 60000));
  const ago = min < 1 ? 'just now' : min < 90 ? `${min} min ago` : `${(min / 60).toFixed(1)} h ago`;
  const when = `${escHtml(d.generated_utc)} (${ago})`;
  return d.source === 'snapshot'
    ? `<span title="The robots rescan the sky every hour; the newest ZTF alerts below update live">Saved scan ${when} · rescanned hourly</span>`
    : `Live scan ${when}`;
}

function renderSkyStatus() {
  const d = sky.data;
  const ok = (on, label, note) => `<span class="sky-src ${on ? 'on' : 'off'}"><i></i>${label}<small>${note}</small></span>`;
  document.getElementById('sky-status').innerHTML = `
    <div class="sky-src-row">
      ${ok(true, 'ZTF via ALeRCE', 'live alerts + ML classes')}
      ${ok(true, 'AAVSO VSX', 'known-variable check')}
      ${ok(d.tns_connected, 'IAU TNS', d.tns_connected ? `${d.tns_count} recent transients cross-checked` : 'not connected yet (site owner: set TNS_ID and TNS_NAME)')}
    </div>
    <div class="sky-meta">${skyScanLabel(d)} · MJD ${d.mjd} · ${d.objects.length} objects on the robots' list
      ${d.errors.length ? `· <span class="exo-warn">${d.errors.map(escHtml).join(', ')}</span>` : ''}</div>`;
}

function renderSkyFilters() {
  const counts = {};
  sky.data.objects.forEach(o => { counts[o.hunt] = (counts[o.hunt] || 0) + 1; });
  document.getElementById('sky-filters').innerHTML =
    `<button class="exo-chip active" data-hunt="all">All (${sky.data.objects.length})</button>` +
    sky.data.hunts.filter(h => counts[h.key]).map(h =>
      `<button class="exo-chip" data-hunt="${h.key}" title="${escHtml(h.why)}">${escHtml(h.label)} (${counts[h.key]})</button>`).join('');
}

function skyLightcurve(lc) {
  if (!lc || lc.length < 2) return '<div class="sky-lc-empty">Light curve: too few detections yet</div>';
  const W = 300, H = 90, P = 6;
  const t0 = Math.min(...lc.map(p => p[0])), t1 = Math.max(...lc.map(p => p[0]));
  const m0 = Math.min(...lc.map(p => p[1])) - 0.15, m1 = Math.max(...lc.map(p => p[1])) + 0.15;
  const x = t => P + (t1 === t0 ? 0.5 : (t - t0) / (t1 - t0)) * (W - 2 * P);
  const y = m => P + (m - m0) / (m1 - m0) * (H - 2 * P);          // magnitudes: brighter = up
  const col = { g: '#4ade80', r: '#f87171', i: '#fbbf24' };
  const pts = lc.map(p => `<circle cx="${x(p[0]).toFixed(1)}" cy="${y(p[1]).toFixed(1)}" r="2.6" fill="${col[p[3]] || '#9ba8c8'}">
      <title>${p[3]} = ${p[1]} ± ${p[2]} mag · MJD ${p[0]}</title></circle>`).join('');
  return `<svg class="sky-lc" viewBox="0 0 ${W} ${H}" role="img" aria-label="Light curve: brightness over ${(t1 - t0).toFixed(1)} days">
      <text x="${W - P}" y="12" text-anchor="end">${(t1 - t0).toFixed(1)} d · ${m0 + 0.15 < 99 ? (m0 + 0.15).toFixed(1) : ''}–${(m1 - 0.15).toFixed(1)} mag</text>${pts}</svg>
    <div class="sky-lc-key"><span style="color:#4ade80">● g</span> <span style="color:#f87171">● r</span> <span>brighter ↑</span></div>`;
}

function skyCardHTML(o) {
  const st = o.stamps || {};
  const stamp = (t, label) => st[t]
    ? `<figure><img src="${st[t]}" alt="ZTF ${label} image of ${escHtml(o.oid)}" loading="lazy"
         onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'exo-img-fail',textContent:'n/a'}))"><figcaption>${label}</figcaption></figure>`
    : '';
  const trend = o.trend_mag_per_day == null ? '—'
    : o.trend_mag_per_day < -0.02 ? `brightening ${Math.abs(o.trend_mag_per_day).toFixed(2)} mag/day`
    : o.trend_mag_per_day > 0.02 ? `fading ${o.trend_mag_per_day.toFixed(2)} mag/day` : 'steady';
  const v = o.vsx || {};
  const vsx = !v.checked ? '<span class="sky-chk unk">VSX: not checked</span>'
    : v.match ? `<span class="sky-chk bad">VSX: known variable ${escHtml(v.name)} (${escHtml(v.type)}, ${v.sep_arcsec}″)</span>`
    : '<span class="sky-chk good">VSX: no known variable within 5″</span>';
  const t = o.tns;
  const tns = t == null ? `<a class="sky-chk unk" href="${o.tns_search_url}" target="_blank" rel="noopener">TNS: check manually ↗</a>`
    : t.match ? `<span class="sky-chk info">TNS: ${escHtml(t.name)}${t.type ? ' · ' + escHtml(t.type) : ' · unclassified'}${t.redshift ? ' · z=' + escHtml(t.redshift) : ''}</span>`
    : '<span class="sky-chk good">TNS: not yet reported</span>';
  return `
    <article class="sky-card" data-oid="${escHtml(o.oid)}">
      <div class="sky-stamps">${stamp('science', 'New image')}${stamp('template', 'Reference')}${stamp('difference', 'Difference')}</div>
      <div class="sky-body">
        <div class="sky-top">
          <div>
            <div class="sky-oid">${escHtml(o.oid)}</div>
            <div class="sky-hunt">${escHtml(o.hunt_label)}</div>
          </div>
          <div class="sky-score" title="${escHtml(o.score_why.join(' · '))}">${o.score.toFixed(1)}<small>BK357</small></div>
        </div>
        <div class="exo-badges">
          ${o.tns_class ? `<span class="exo-zone z-cons" title="Official classification from the IAU Transient Name Server">TNS: ${escHtml(o.tns_class)}</span>
            <span class="exo-size" title="Machine-learning guess, superseded by TNS">ML guess ${escHtml(o.cls)}</span>`
            : `<span class="exo-zone z-cons">${escHtml(o.cls)} · ${(o.prob * 100).toFixed(0)}%</span>`}
          ${o.moving ? `<span class="sky-chk bad" title="${escHtml(o.moving)}">☄️ likely asteroid</span>` : ''}
          <span class="exo-size">${o.age_days < 1 ? (o.age_days * 24).toFixed(0) + ' h' : o.age_days.toFixed(1) + ' d'} old</span>
          <span class="exo-size">${o.ndet} detections</span>
          ${o.pending ? '<span class="exo-cand-flag inline" title="Brightness and VSX check arrive on the next refresh">details pending</span>' : ''}
        </div>
        <div class="exo-stats sky-stats">
          <div><b>${o.peak_mag ?? '—'}</b><span>peak ${o.peak_band || ''} mag</span></div>
          <div><b>${o.last_mag ?? '—'}</b><span>latest ${o.last_band || ''}</span></div>
          <div class="sky-trend"><b>${trend}</b><span>trend</span></div>
        </div>
        ${skyLightcurve(o.lightcurve)}
        <div class="sky-checks">${vsx}${tns}</div>
        <details class="sky-why"><summary>Why the robots ranked it</summary>
          <p>${escHtml(o.hunt_why)}</p><ul>${o.score_why.map(w => `<li>${escHtml(w)}</li>`).join('')}</ul>
          <p class="sky-coord">RA ${o.ra.toFixed(5)}° · Dec ${o.dec.toFixed(5)}° · classifier ${escHtml(o.classifier)}</p></details>
        <div class="sky-links">
          <button class="sky-track-btn" data-oid="${escHtml(o.oid)}">🎯 Track in sky</button>
          <a class="exo-link" href="${o.alerce_url}" target="_blank" rel="noopener">ALeRCE explorer ↗</a>
          <a class="exo-link" href="${o.tns_search_url}" target="_blank" rel="noopener">TNS ↗</a>
        </div>
      </div>
    </article>`;
}

function renderSkyGrid() {
  const list = sky.data.objects.filter(o => sky.filter === 'all' || o.hunt === sky.filter);
  document.getElementById('sky-grid').innerHTML = list.length
    ? list.map(skyCardHTML).join('')
    : '<div class="exo-empty">Nothing in this category tonight.</div>';
}

// ── Sky window: Aladin Lite (CDS) with live targets ─────────────────────────
const SKY_COLORS = { young_sn: '#4ade80', tde: '#f472b6', slsn: '#a78bfa', nova: '#fbbf24', microlens: '#38bdf8' };
let skyMap = { aladin: null, tourTimer: null, touring: true, idx: 0 };

async function loadAladin() {
  if (window.A) return;
  // Aladin Lite v3.8 ships as an ES module (default export = the A namespace).
  // Two CDNs: a failed dynamic import is cached by the browser, so the retry must use a different URL.
  const urls = ['https://cdn.jsdelivr.net/npm/aladin-lite@3.8.2/dist/aladin.js',
                'https://unpkg.com/aladin-lite@3.8.2/dist/aladin.js'];
  let lastErr;
  for (const u of urls) {
    try { window.A = (await import(u)).default; return; } catch (e) { lastErr = e; }
  }
  throw lastErr;
}

async function initSkyWindow() {
  try {
    await loadAladin();
    await A.init;
  } catch {
    document.getElementById('sky-hud-target').textContent = 'Sky window unavailable (could not load Aladin Lite)';
    return;
  }
  const al = A.aladin('#sky-aladin', {
    survey: 'P/DSS2/color', projection: 'AIT', cooFrame: 'equatorial', fov: 220, target: '0 +20',
    showReticle: true, showZoomControl: true, showFullscreenControl: false, showLayersControl: true,
    showGotoControl: false, showProjectionControl: false, showCooGridControl: true, showFrame: true,
  });
  skyMap.aladin = al;
  // one catalogue layer per hunt type, coloured like the legend; plus one for the newest raw alerts
  skyMap.layers = {};
  sky.data.hunts.forEach(h => {
    skyMap.layers[h.key] = A.catalog({ name: h.label, color: SKY_COLORS[h.key] || '#fff', sourceSize: 16, shape: 'circle' });
    al.addCatalog(skyMap.layers[h.key]);
  });
  skyMap.liveLayer = A.catalog({ name: 'Newest ZTF alerts', color: '#ffffff', sourceSize: 9, shape: 'plus' });
  al.addCatalog(skyMap.liveLayer);
  drawTargetMarkers();
  document.getElementById('sky-tour').addEventListener('click', () => {
    const on = !skyMap.touring; skyMap.userPaused = !on; setSkyTour(on);
  });
  document.getElementById('sky-allsky').addEventListener('click', () => {
    setSkyTour(false); al.gotoRaDec(0, 20); al.setFoV(220);
    setHud('Whole sky', `${sky.data.objects.length} live targets marked · drag to explore, scroll to zoom`);
  });
  document.getElementById('sky-aladin').addEventListener('pointerdown', () => { skyMap.userPaused = true; setSkyTour(false); });
  setHud('Whole sky', `${sky.data.objects.length} live targets from tonight's ZTF alerts`);
  initSkyExtras();
  setTimeout(() => { if (!skyMap.userPaused) setSkyTour(true); }, 3000);
}

function setHud(target, detail) {
  document.getElementById('sky-hud-target').textContent = target;
  document.getElementById('sky-hud-detail').innerHTML = detail;
}

function skyTrack(o, fromTour = false) {
  if (!skyMap.aladin) return;
  if (!fromTour) setSkyTour(false);
  const al = skyMap.aladin;
  if (typeof al.animateToRaDec === 'function') {
    al.setFoV(6);                               // pull back, slew like a telescope, then zoom in
    al.animateToRaDec(o.ra, o.dec, 2.5);
    setTimeout(() => (al.zoomToFoV ? al.zoomToFoV(0.25, null, null) : al.setFoV(0.25)), 2700);
  } else {
    al.gotoRaDec(o.ra, o.dec); al.setFoV(0.25);
  }
  setHud(`${o.oid} · ${o.cls}`,
    `${escHtml(o.hunt_label)} · ${(o.prob * 100).toFixed(0)}% · first seen ${o.age_days < 1 ? (o.age_days * 24).toFixed(0) + ' h' : o.age_days.toFixed(1) + ' d'} ago` +
    (o.peak_mag ? ` · peak ${o.peak_mag} mag` : '') +
    `<br><span class="sky-hud-coord">RA ${o.ra.toFixed(5)}° · Dec ${o.dec >= 0 ? '+' : ''}${o.dec.toFixed(5)}° · BK357 score ${o.score.toFixed(1)}</span>` +
    skyGeoLine(o));
  document.querySelectorAll('.sky-card').forEach(c => c.classList.toggle('tracked', c.dataset.oid === o.oid));
}

function setSkyTour(on) {
  skyMap.touring = on;
  clearInterval(skyMap.tourTimer);
  if (on) skyMap.userPaused = false;
  const btn = document.getElementById('sky-tour');
  if (btn) btn.textContent = on ? '⏸ Pause tour' : '▶ Resume tour';
  if (!on) return;
  const step = () => {
    const fresh = (skyMap.newQueue || []).shift();          // a brand-new alert jumps the queue
    if (fresh) { skyTrackAlert(fresh); return; }
    const all = sky.data.objects;
    skyTrack(all[skyMap.idx % all.length], true); skyMap.idx++;
  };
  step();
  skyMap.tourTimer = setInterval(step, 14000);   // time for the survey tiles to stream in
}


// ── BK357 TESS Discoveries ──────────────────────────────────────────────────
const TESS_STATUS = {
  accepted:        { label: '✅ Accepted by AAVSO VSX', cls: 'good' },
  submitted:       { label: '📨 Submitted to VSX', cls: 'info' },
  checked:         { label: '🔎 Checked by BK357', cls: 'info' },
  robot_candidate: { label: '🤖 Robot candidate', cls: 'unk' },
  rejected:        { label: '✖ Rejected after checks', cls: 'bad' },
};
let tess = { data: null, filter: 'all' };

function initTess() {
  const panel = document.getElementById('tess-panel');
  if (panel.dataset.init) return;
  panel.dataset.init = '1';
  document.getElementById('tess-filters').addEventListener('click', e => {
    const b = e.target.closest('.exo-chip');
    if (!b) return;
    tess.filter = b.dataset.status;
    document.querySelectorAll('#tess-filters .exo-chip').forEach(x => x.classList.toggle('active', x === b));
    renderTessGrid();
  });
  loadTess();
}

async function loadTess() {
  try {
    const res = await fetch('/api/tess/discoveries');
    const d = await res.json();
    if (!res.ok) throw new Error(d.error || res.status);
    tess.data = d;
  } catch (err) {
    document.getElementById('tess-grid').innerHTML =
      `<div class="exo-empty">Could not load the finds: ${escHtml(String(err.message || err))}</div>`;
    return;
  }
  const d = tess.data, runs = d.runs || [], last = runs[runs.length - 1];
  document.getElementById('tess-status').innerHTML = `
    <div class="sky-meta">${d.finds.length} stars on the list · updated ${escHtml(d.updated_utc || '')}
      ${last ? `· last robot run: TESS Sector ${last.sector} on ${escHtml(last.utc)} UTC: ${last.stars_searched} stars searched, ${last.eclipse_hits} eclipse hits, ${last.not_in_catalogues} not in any catalogue, ${last.added} added` : '· robots run automatically every few days'}</div>`;
  const counts = {};
  d.finds.forEach(f => { counts[f.status] = (counts[f.status] || 0) + 1; });
  document.getElementById('tess-filters').innerHTML =
    `<button class="exo-chip active" data-status="all">All (${d.finds.length})</button>` +
    Object.keys(TESS_STATUS).filter(k => counts[k]).map(k =>
      `<button class="exo-chip" data-status="${k}">${TESS_STATUS[k].label} (${counts[k]})</button>`).join('');
  renderTessGrid();
}

function tessCardHTML(f) {
  const st = TESS_STATUS[f.status] || { label: f.status, cls: 'unk' };
  const num = (v, unit, dig = 2) => v == null ? '—' : `${Number(v).toFixed(dig)}${unit}`;
  const imgs = (f.images || []).map(u =>
    `<a href="${escHtml(u)}" target="_blank" rel="noopener"><img src="${escHtml(u)}" alt="TESS data for ${escHtml(f.name)}" loading="lazy"></a>`).join('');
  const coord = `${f.ra.toFixed(5)} ${f.dec >= 0 ? '+' : ''}${f.dec.toFixed(5)}`;
  return `
    <article class="sky-card tess-card ${f.status === 'robot_candidate' ? 'is-cand' : ''}">
      <div class="tess-imgs">${imgs}</div>
      <div class="sky-body">
        <div class="sky-top">
          <div>
            <div class="sky-oid">${escHtml(f.name)}${f.nickname ? ` <span class="tess-nick">“${escHtml(f.nickname)}”</span>` : ''}</div>
            <div class="sky-hunt">${escHtml(f.kind)}</div>
          </div>
        </div>
        <div class="exo-badges">
          <span class="sky-chk ${st.cls}">${st.label}</span>
          ${f.found_utc ? `<span class="exo-size">flagged ${escHtml(f.found_utc)}</span>` : ''}
        </div>
        <div class="exo-stats sky-stats">
          <div><b>${num(f.period_d, ' d', 4)}</b><span>period</span></div>
          <div><b>${f.depth_pct != null ? f.depth_pct + '%' : '—'}</b><span>dip depth</span></div>
          <div><b>${num(f.tmag, '', 1)}</b><span>TESS mag</span></div>
          <div><b>${f.distance_pc ? Math.round(f.distance_pc) + ' pc' : '—'}</b><span>distance</span></div>
        </div>
        <p class="tess-summary">${escHtml(f.summary || '')}</p>
        <div class="sky-checks">
          <span class="sky-chk good">Pixel check: ${escHtml(f.pixel_check || 'pending')}</span>
          <span class="sky-chk info">Catalogues: ${escHtml(f.catalogues || 'pending')}</span>
          ${f.status_note ? `<span class="sky-chk unk">Next step: ${escHtml(f.status_note)}</span>` : ''}
        </div>
        <details class="sky-why"><summary>IDs and position</summary>
          <p class="sky-coord">RA/Dec ${coord}° (J2000)${(f.other_ids || []).length ? ' · ' + f.other_ids.map(escHtml).join(' · ') : ''}
          ${(f.sectors || []).length ? '<br>TESS sectors: ' + f.sectors.join(', ') : ''}</p></details>
        <div class="sky-links">
          <a class="exo-link" href="https://exofop.ipac.caltech.edu/tess/target.php?id=${f.tic}" target="_blank" rel="noopener">ExoFOP ↗</a>
          <a class="exo-link" href="https://vsx.aavso.org/index.php?view=results.get&coords=${encodeURIComponent(coord)}&format=d&size=30&unit=3" target="_blank" rel="noopener">VSX ↗</a>
          <a class="exo-link" href="https://simbad.cds.unistra.fr/simbad/sim-coo?Coord=${encodeURIComponent(coord)}&Radius=10&Radius.unit=arcsec" target="_blank" rel="noopener">SIMBAD ↗</a>
          <a class="exo-link" href="https://mast.stsci.edu/portal/Mashup/Clients/Mast/Portal.html?searchQuery=${encodeURIComponent('TIC ' + f.tic)}" target="_blank" rel="noopener">MAST ↗</a>
          ${['checked', 'robot_candidate'].includes(f.status) ? `<a class="sky-track-btn" href="/submit/vsx/${f.tic}">Submit to VSX ↗</a>
          <a class="sky-track-btn" href="/submit/zenodo/tess/${f.tic}">Zenodo record ↗</a>` : ''}
        </div>
      </div>
    </article>`;
}

function renderTessGrid() {
  const list = tess.data.finds.filter(f => tess.filter === 'all' || f.status === tess.filter);
  document.getElementById('tess-grid').innerHTML = list.length
    ? list.map(tessCardHTML).join('')
    : '<div class="exo-empty">Nothing here yet.</div>';
}

// ── Sky window: galactic geometry, Milky Way centre, click-to-identify ──────
const SGR_A = { ra: 266.41683, dec: -29.00781 };      // Sagittarius A*, the Milky Way's central black hole
const GC_DIST_LY = 26670;                              // 8.178 kpc, GRAVITY Collaboration 2019

function toGalactic(ra, dec) {
  // IAU J2000 equatorial → galactic rotation
  const r = Math.PI / 180, a = ra * r, d = dec * r;
  const x = Math.cos(d) * Math.cos(a), y = Math.cos(d) * Math.sin(a), z = Math.sin(d);
  const M = [[-0.0548755604, -0.8734370902, -0.4838350155],
             [ 0.4941094279, -0.4448296300,  0.7469822445],
             [-0.8676661490, -0.1980763734,  0.4559837762]];
  const gx = M[0][0] * x + M[0][1] * y + M[0][2] * z;
  const gy = M[1][0] * x + M[1][1] * y + M[1][2] * z;
  const gz = M[2][0] * x + M[2][1] * y + M[2][2] * z;
  let l = Math.atan2(gy, gx) / r; if (l < 0) l += 360;
  return { l, b: Math.asin(gz) / r };
}

function angSep(ra1, de1, ra2, de2) {
  const r = Math.PI / 180;
  const c = Math.sin(de1 * r) * Math.sin(de2 * r) + Math.cos(de1 * r) * Math.cos(de2 * r) * Math.cos((ra1 - ra2) * r);
  return Math.acos(Math.min(1, Math.max(-1, c))) / r;
}

// Where is each kind of object, physically? (what can honestly be said without a redshift)
const SKY_WHERE = {
  SN: 'In another galaxy, typically hundreds of millions of light-years away (exact distance needs a redshift)',
  SNIa: 'In another galaxy', SNII: 'In another galaxy', SNIbc: 'In another galaxy',
  TDE: 'In the core of another galaxy, typically hundreds of millions to billions of light-years away',
  SLSN: 'In a distant (often small) galaxy, typically billions of light-years away',
  'CV/Nova': 'Inside our Milky Way, typically hundreds to tens of thousands of light-years away',
  Microlensing: 'Inside our Milky Way: a lens star (or planet) passing in front of a background star',
};

function skyGeoLine(o) {
  const g = toGalactic(o.ra, o.dec);
  const sep = angSep(o.ra, o.dec, SGR_A.ra, SGR_A.dec);
  return `<br><span class="sky-hud-coord">Galactic l ${g.l.toFixed(2)}° · b ${g.b >= 0 ? '+' : ''}${g.b.toFixed(2)}° ·
    ${sep.toFixed(1)}° from the Milky Way centre on the sky</span>
    <br><span class="sky-hud-where">${escHtml(SKY_WHERE[o.cls] || '')}</span>`;
}

function initSkyExtras() {
  const al = skyMap.aladin;
  if (!al || skyMap.extras) return;
  skyMap.extras = true;

  const win = document.querySelector('.sky-window');
  document.getElementById('sky-fullscreen').addEventListener('click', () => {
    const req = win.requestFullscreen || win.webkitRequestFullscreen;
    if (req) req.call(win);
  });
  const onFs = () => {
    const fs = (document.fullscreenElement || document.webkitFullscreenElement) === win;
    win.classList.toggle('is-fullscreen', fs);
    document.getElementById('sky-info').hidden = true;
    window.dispatchEvent(new Event('resize'));        // let Aladin re-measure the canvas
    if (fs && !skyMap.touring) { skyMap.userPaused = false; setSkyTour(true); }   // keep tracking live
  };
  document.addEventListener('fullscreenchange', onFs);
  document.addEventListener('webkitfullscreenchange', onFs);

  document.getElementById('sky-tess').addEventListener('click', showTessNow);

  document.getElementById('sky-milkyway').addEventListener('click', () => {
    skyMap.userPaused = true; setSkyTour(false);
    if (al.animateToRaDec) { al.setFoV(120); al.animateToRaDec(SGR_A.ra, SGR_A.dec, 2.5); setTimeout(() => al.setFoV(40), 2700); }
    else { al.gotoRaDec(SGR_A.ra, SGR_A.dec); al.setFoV(40); }
    const inside = sky.data.objects.filter(o => ['CV/Nova', 'Microlensing'].includes(o.cls)).length;
    setHud('Sagittarius A* · centre of the Milky Way',
      `A black hole of 4.3 million Suns, about <b>${GC_DIST_LY.toLocaleString()} light-years</b> from Earth
       (8.18 kpc, GRAVITY Collaboration 2019). The ZTF camera that detects the robots' targets is here on Earth, at Palomar.
       <br>${inside} of tonight's ${sky.data.objects.length} targets are inside our galaxy (novae, microlensing);
       the supernovae and black-hole events are in other galaxies, far beyond this centre.
       <br><span class="sky-hud-coord">Galactic l 0° · b 0° · the dust lane hides it from visible-light surveys</span>`);
  });

  al.on('click', e => {
    if (!e || e.isDragging) return;
    let ra = e.ra, dec = e.dec;
    if ((ra == null || dec == null) && e.x != null && al.pix2world) [ra, dec] = al.pix2world(e.x, e.y);
    if (ra == null || dec == null) return;
    skyMap.userPaused = true; setSkyTour(false);
    identifySky(ra, dec);
  });
}

async function identifySky(ra, dec) {
  const box = document.getElementById('sky-info');
  const g = toGalactic(ra, dec);
  box.hidden = false;
  box.innerHTML = `<div class="sky-info-head">Identifying RA ${ra.toFixed(4)}° · Dec ${dec >= 0 ? '+' : ''}${dec.toFixed(4)}°…</div>`;
  let d;
  try {
    d = await (await fetch(`/api/sky/whatis?ra=${ra.toFixed(5)}&dec=${dec.toFixed(5)}`)).json();
  } catch { box.innerHTML += '<div>Lookup failed: try again.</div>'; return; }
  const s = d.sources || {}, ga = s.gaia || {}, si = s.simbad || {}, vx = s.vsx || {};
  const rows = [];
  if (si.found) rows.push(`<b>${escHtml(si.name)}</b> · ${escHtml(si.type || '')}${si.sp_type ? ' · ' + escHtml(si.sp_type) : ''} <small>(SIMBAD)</small>`);
  else if (si.error) rows.push('<small>SIMBAD: service unavailable right now</small>');
  if (ga.found) {
    rows.push(`<b>${escHtml(ga.id)}</b> <small>${ga.sep_arcsec}″ from click</small>`);
    rows.push(`Brightness G = ${ga.G_mag?.toFixed(2)} mag${ga.teff_K ? ` · surface ≈ ${Math.round(ga.teff_K).toLocaleString()} K` : ''}`);
    rows.push(ga.distance ? `Distance <b>${ga.distance.ly.toLocaleString()} light-years</b> (${ga.distance.pc} pc, Gaia parallax)`
                          : `<small>${escHtml(ga.note || '')}</small>`);
    if (ga.rv_kms != null) rows.push(`Moving ${ga.rv_kms > 0 ? 'away at' : 'towards us at'} ${Math.abs(ga.rv_kms).toFixed(1)} km/s`);
  } else if (ga.error) rows.push('<small>Gaia: service unavailable right now</small>');
  else rows.push('<small>No Gaia star within 10″. The brightest stars saturate Gaia, and faint galaxies are not in it.</small>');
  if (vx.match) rows.push(`<span class="sky-chk bad">Known variable: ${escHtml(vx.name)} (${escHtml(vx.type)}${vx.period_d ? ', P = ' + parseFloat(vx.period_d) + ' d' : ''})</span>`);
  else if (vx.checked) rows.push('<span class="sky-chk good">Not a known variable star (VSX)</span>');
  const near = sky.data.objects.find(o => angSep(o.ra, o.dec, ra, dec) * 3600 < 15);
  if (near) rows.push(`<span class="sky-chk info">BK357 target: ${escHtml(near.oid)} (${escHtml(near.cls)})</span>`);
  box.innerHTML = `
    <button class="sky-info-close" aria-label="Close">✕</button>
    <div class="sky-info-head">RA ${ra.toFixed(4)}° · Dec ${dec >= 0 ? '+' : ''}${dec.toFixed(4)}° · l ${g.l.toFixed(2)}° b ${g.b >= 0 ? '+' : ''}${g.b.toFixed(2)}°</div>
    ${rows.map(r => `<div>${r}</div>`).join('')}
    <div class="sky-info-src">Gaia DR3 (ESA) · SIMBAD (CDS) · AAVSO VSX</div>`;
  box.querySelector('.sky-info-close').onclick = () => { box.hidden = true; };
}

// ══════════════════════════════════════════════════════════════════════════
// BK-08 DISCOVERY HUNTER — results committed by the GitHub Actions worker
// ══════════════════════════════════════════════════════════════════════════
const HUNT_RAW = 'https://raw.githubusercontent.com/basselkanso2412-source/cosmosdesk/master';
const HUNT_CLASSES = ['Independent Unverified Candidate', 'Requires Follow-up', 'Published Candidate', 'Confirmed Exoplanet', 'False Positive'];
const HUNT_CLS = { 'Independent Unverified Candidate': 'iuc', 'Requires Follow-up': 'rfu', 'Published Candidate': 'pub', 'Confirmed Exoplanet': 'conf', 'False Positive': 'fp' };
let hunt = { sum: null, sigs: [], filter: 'all' };

async function initHunter() {
  const el = document.getElementById('hunt-status');
  if (!el || el.dataset.init) return;
  el.dataset.init = '1';
  document.getElementById('hunt-json').href = HUNT_RAW + '/data/hunter/signals.json';
  document.getElementById('hunt-csv').onclick = huntCsv;
  document.getElementById('hunt-filter').addEventListener('click', e => {
    const b = e.target.closest('.exo-chip'); if (!b) return;
    hunt.filter = b.dataset.c;
    document.querySelectorAll('#hunt-filter .exo-chip').forEach(x => x.classList.toggle('active', x === b));
    renderHuntGrid();
  });
  try {
    const bust = '?t=' + Math.floor(Date.now() / 300000);           // refresh at most every 5 min
    const [s, g] = await Promise.all([fetch(HUNT_RAW + '/data/hunter/summary.json' + bust), fetch(HUNT_RAW + '/data/hunter/signals.json' + bust)]);
    if (!s.ok) throw new Error('no results published yet');
    hunt.sum = await s.json(); hunt.sigs = g.ok ? await g.json() : [];
  } catch (e) {
    el.innerHTML = `<span class="exo-warn">Hunter offline or no run published yet</span> (${escHtml(String(e.message || e))}).`;
    document.getElementById('hunt-dot').style.background = 'var(--astronomy)';
    return;
  }
  const S = hunt.sum, last = S.last_run || {};
  const ageH = (Date.now() - Date.parse(S.updated_utc)) / 3.6e6;
  const live = ageH < 6;                                            // green only if a scan actually finished recently
  document.getElementById('hunt-dot').style.background = live ? 'var(--evolution)' : 'var(--astronomy)';
  const c = S.signals_by_class || {};
  el.innerHTML = `
    <div class="hunt-stats">
      <div><b>${S.stars_searched.toLocaleString()}</b><span>stars searched</span></div>
      <div><b>${S.targets_total.toLocaleString()}</b><span>on the list (≤ 30 pc)</span></div>
      <div><b>${(S.stars_no_data || 0).toLocaleString()}</b><span>no 2-min TESS data</span></div>
      <div class="iuc"><b>${c['Independent Unverified Candidate'] || 0}</b><span>unverified candidates</span></div>
      <div><b>${c['Confirmed Exoplanet'] || 0}</b><span>known planets recovered</span></div>
      <div><b>${c['False Positive'] || 0}</b><span>false positives rejected</span></div>
    </div>
    <div class="sky-meta">${live ? 'Worker active' : 'Waiting for the next scheduled scan'} · last scan finished ${escHtml(S.updated_utc)}
      (${ageH < 1 ? Math.round(ageH * 60) + ' min' : ageH.toFixed(1) + ' h'} ago) · ${last.stars ?? 0} stars that run, ${last.errors ?? 0} errors ·
      ${escHtml(S.version)} · commit ${escHtml(last.commit || '')}</div>`;
  const counts = {}; hunt.sigs.forEach(x => { counts[x.class] = (counts[x.class] || 0) + 1; });
  document.getElementById('hunt-filter').innerHTML = `<button class="exo-chip active" data-c="all">All (${hunt.sigs.length})</button>` +
    HUNT_CLASSES.filter(k => counts[k]).map(k => `<button class="exo-chip" data-c="${k}">${k} (${counts[k]})</button>`).join('');
  renderHuntGrid();
}

function renderHuntGrid() {
  const order = k => HUNT_CLASSES.indexOf(k);
  const list = hunt.sigs.filter(x => hunt.filter === 'all' || x.class === hunt.filter)
    .sort((a, b) => order(a.class) - order(b.class) || (b.hz_priority ? 1 : 0) - (a.hz_priority ? 1 : 0) || b.sde - a.sde);
  document.getElementById('hunt-grid').innerHTML = list.length ? list.map(huntCard).join('')
    : '<div class="exo-empty">No signals yet in this class. The hunter keeps searching every 4 hours.</div>';
}

function huntCard(g) {
  const st = g.star || {}, m = g.match || {};
  const dv = g.deep_vetting;
  const iuc = g.class === 'Independent Unverified Candidate' && !!(dv && dv.passed === true);
  const btjd = r => r ? `${new Date((r + 2457000 - 2440587.5) * 864e5).toISOString().slice(0, 10)}` : '?';
  const dr = g.date_range_btjd || [];
  return `
    <article class="hunt-card ${HUNT_CLS[g.class] || ''}">
      ${g.figure ? `<a href="${HUNT_RAW + g.figure}" target="_blank" rel="noopener"><img src="${HUNT_RAW + g.figure}" alt="Raw, detrended and phase-folded TESS light curve of TIC ${g.tic}" loading="lazy"></a>` : ''}
      <div class="hunt-body">
        <div class="hunt-cls">${escHtml(g.class)}${g.requires_followup ? ' · Requires Follow-up' : ''}</div>
        ${g.hz_priority && g.class !== 'False Positive' ? '<div class="hunt-hz">★ Top priority: habitable-zone starlight (0.25–2 S⊕) and ≤ 2.5 R⊕</div>' : ''}
        <div class="sky-oid">TIC ${g.tic}</div>
        <div class="sky-hunt">${escHtml(g.gaia_id || '')} · ${g.dist_pc} pc (${(g.dist_pc * 3.2616).toFixed(1)} ly)</div>
        <table class="exo-table hunt-table">
          <tr><th>Position</th><td>RA ${g.ra.toFixed(5)}° · Dec ${g.dec >= 0 ? '+' : ''}${g.dec.toFixed(5)}°</td></tr>
          <tr><th>Star (TIC)</th><td>${st.teff ?? '?'} K · ${st.radius_rsun ?? '?'} R☉ · ${st.mass_msun ?? '?'} M☉ · T = ${st.tmag ?? '?'}</td></tr>
          <tr><th>TESS data</th><td>sectors ${(g.sectors || []).join(', ')} · ${btjd(dr[0])} → ${btjd(dr[1])} · ${(g.n_points || 0).toLocaleString()} pts · ${g.noise_ppm} ppm/2 min</td></tr>
          <tr><th>Signal</th><td>P ${g.period.toFixed(5)} d · depth ${Math.round(g.depth_ppm)} ± ${Math.round(g.depth_err_ppm)} ppm · ${g.duration_h} h</td></tr>
          <tr><th>Significance</th><td>SDE ${g.sde} · SNR ${g.snr} · ${g.n_transits} transits</td></tr>
          <tr><th>If a planet</th><td>${g.radius_earth ?? '?'} R⊕ · ${g.insolation_earth ?? '?'} × Earth's starlight</td></tr>
          <tr><th>FP checks</th><td>odd/even ${g.odd_even_sigma}σ · secondary ${g.secondary_sigma}σ${g.vetting_flags?.length ? ' · ' + g.vetting_flags.map(escHtml).join('; ') : ' · passed'}</td></tr>
          ${g.fp_reasons?.length ? `<tr><th>Why rejected</th><td class="hunt-why">${g.fp_reasons.map(escHtml).join('<br>')}</td></tr>` : ''}
          ${g.t14_max_h != null ? `<tr><th>Physics check</th><td>longest possible transit for this star ${g.t14_max_h} h · observed ${g.duration_h} h</td></tr>` : ''}
          ${g.out_of_transit_amp_ppm != null ? `<tr><th>Shape check</th><td>out-of-dip variation ±${Math.round(g.out_of_transit_amp_ppm)} ppm (vs ${Math.round(g.depth_ppm)} ppm depth)</td></tr>` : ''}
          ${dv ? huntDeepRow(dv) : ''}
          <tr><th>Not yet done</th><td>${(g.checks_not_done || []).map(escHtml).join(', ')}</td></tr>
          <tr><th>Catalogues</th><td>${escHtml(m.status || '')}${m.name ? ' · ' + escHtml(m.name) + ' (P ' + m.catalog_period + ' d)' : ''}</td></tr>
          <tr><th>Analysis</th><td>${escHtml(g.version || '')} · ${escHtml(g.analysed_utc || '')}</td></tr>
        </table>
        <div class="sky-links">
          <a class="exo-link" href="https://exofop.ipac.caltech.edu/tess/target.php?id=${g.tic}" target="_blank" rel="noopener">ExoFOP ↗</a>
          <a class="exo-link" href="https://mast.stsci.edu/portal/Mashup/Clients/Mast/Portal.html?searchQuery=TIC%20${g.tic}" target="_blank" rel="noopener">MAST data ↗</a>
          ${dv && dv.passed === true && g.class !== 'False Positive' && g.class !== 'Requires Follow-up'
            ? `<a class="sky-track-btn" href="/observe/${g.tic}/${g.period.toFixed(6)}">🔭 Plan iTelescope observation${iuc ? '' : ' (practice)'} ↗</a>` : ''}
          ${iuc ? `<a class="sky-track-btn" href="/submit/ctoi/${g.tic}/${g.period.toFixed(6)}">Prepare CTOI ↗</a>
          <a class="sky-track-btn" href="/submit/zenodo/hunter/${g.tic}/${g.period.toFixed(6)}">Zenodo record ↗</a>` : ''}
        </div>
      </div>
    </article>`;
}

function huntDeepRow(d) {
  const f = (v, s = '') => v == null ? '?' : v + s;
  const verdict = d.passed ? '<b class="ok">passed</b>' : d.fail?.length ? '<b class="hunt-why">failed</b>' : '<b>incomplete</b>';
  const e = d.ephemeris || {};
  return `<tr><th>Deep vetting</th><td>${verdict} on ${(d.sectors || []).length} sectors
      (${f(d.cadences_kept)} of ${f(d.cadences_raw)} cadences after QUALITY ≠ 0 and ±3 h edge/gap mask)<br>
      ${f(d.n_transits_measured)} transits measured one by one · PDCSAP ${f(d.pdc_depth_ppm)} ppm (${f(d.pdc_snr)}σ) ·
      without 2 deepest ${f(d.snr_without_2_deepest ?? d.snr_without_1_deepest, 'σ')}<br>
      raw SAP ${f(d.sap_depth_ppm)} ppm (${f(d.sap_snr)}σ, ratio ${f(d.sap_pdc_ratio)}) ·
      centroid ${f(d.centroid_cx_sigma, 'σ')} / ${f(d.centroid_cy_sigma, 'σ')} · background ${d.bkg_change_frac != null ? (d.bkg_change_frac * 100).toFixed(1) + ' %' : '?'}<br>
      dur/P ${f(d.dur_over_period)} · T14 central ${f(d.t14_central_h, ' h')} · phase-0.5 ${f(d.phase_half_sigma, 'σ')}
      ${e.period ? ` · all-sector P ${e.period} d` : ''}
      ${d.incomplete?.length ? `<br><span class="exo-warn">Not tested: ${d.incomplete.map(escHtml).join('; ')}</span>` : ''}
      ${d.figure ? `<br><a class="exo-link" href="${HUNT_RAW + d.figure}" target="_blank" rel="noopener">Vetting figure ↗</a>` : ''}</td></tr>`;
}

function huntCsv() {
  const cols = ['tic', 'gaia_id', 'class', 'ra', 'dec', 'dist_pc', 'period', 'epoch_bjd', 'depth_ppm', 'depth_err_ppm', 'duration_h',
                'sde', 'snr', 'n_transits', 'odd_even_sigma', 'secondary_sigma', 'radius_earth', 'insolation_earth', 'hz_priority', 'sectors', 'analysed_utc', 'version'];
  const q = v => `"${String(Array.isArray(v) ? v.join(' ') : v ?? '').replace(/"/g, '""')}"`;
  const csv = [cols.join(',')].concat(hunt.sigs.map(g => cols.map(c => q(g[c])).join(','))).join('\n');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
  a.download = 'bk357_hunter_signals.csv'; a.click();
}


// ── TESS now: the real field of view of NASA's TESS for the current sector ──
async function showTessNow() {
  const al = skyMap.aladin;
  if (!al) return;
  skyMap.userPaused = true; setSkyTour(false);
  let P = skyMap.tessPointing;
  if (!P) {
    try { P = skyMap.tessPointing = await (await fetch('/static/tess/pointing.json')).json(); }
    catch { setHud('TESS', 'Pointing data unavailable.'); return; }
  }
  const now = Date.now();
  const sec = P.sectors.find(x => Date.parse(x.start_utc + 'Z') <= now && now <= Date.parse(x.end_utc + 'Z'))
           || P.sectors.find(x => Date.parse(x.start_utc + 'Z') > now) || P.sectors[P.sectors.length - 1];
  if (!skyMap.tessOverlay) {
    skyMap.tessOverlay = A.graphicOverlay({ color: '#38bdf8', lineWidth: 1.5, name: 'TESS field of view' });
    al.addOverlay(skyMap.tessOverlay);
  }
  skyMap.tessOverlay.removeAll && skyMap.tessOverlay.removeAll();
  sec.ccds.forEach(c => skyMap.tessOverlay.add(A.polygon(c.corners)));
  // aim at the middle of the strip (cameras 2–3)
  const mid = sec.ccds.filter(c => c.camera === 2 || c.camera === 3).flatMap(c => c.corners);
  const vx = mid.reduce((s, [ra, de]) => { const r = Math.PI / 180;
    return [s[0] + Math.cos(de * r) * Math.cos(ra * r), s[1] + Math.cos(de * r) * Math.sin(ra * r), s[2] + Math.sin(de * r)]; }, [0, 0, 0]);
  const ra = ((Math.atan2(vx[1], vx[0]) * 180 / Math.PI) + 360) % 360, dec = Math.atan2(vx[2], Math.hypot(vx[0], vx[1])) * 180 / Math.PI;
  if (al.animateToRaDec) { al.setFoV(140); al.animateToRaDec(ra, dec, 2.5); setTimeout(() => al.setFoV(110), 2700); }
  else { al.gotoRaDec(ra, dec); al.setFoV(110); }
  const live = Date.parse(sec.start_utc + 'Z') <= now && now <= Date.parse(sec.end_utc + 'Z');
  const fmt = d => new Date(d + 'Z').toUTCString().slice(5, 16);
  setHud(`TESS Sector ${sec.sector}${live ? ' · observing now' : ' · next'}`,
    `${fmt(sec.start_utc)} → ${fmt(sec.end_utc)} · the blue squares are TESS's 16 CCDs (4 cameras, a 24° × 96° strip of sky).
     Every star inside is photographed every 200 s; selected targets every 2 min. The BK-08 hunter searches these light curves
     once NASA releases them (~1–2 months after the sector).
     <br><span class="sky-hud-coord">${escHtml(P.source)}</span>`);
}


// ══ LIVE: clock, Palomar night/day, newest-alert feed, auto-refresh ══════════
const PALOMAR = { lat: 33.3563, lon: -116.8650 };

function sunAltitude(date, lat, lon) {
  // low-precision solar position (≈0.1°), enough to know whether ZTF can observe
  const r = Math.PI / 180, d = date.getTime() / 864e5 + 2440587.5 - 2451545.0;
  const g = (357.529 + 0.98560028 * d) * r, q = 280.459 + 0.98564736 * d;
  const L = (q + 1.915 * Math.sin(g) + 0.020 * Math.sin(2 * g)) * r, e = (23.439 - 0.00000036 * d) * r;
  const ra = Math.atan2(Math.cos(e) * Math.sin(L), Math.cos(L)), dec = Math.asin(Math.sin(e) * Math.sin(L));
  const gmst = ((18.697374558 + 24.06570982441908 * d) % 24 + 24) % 24;
  const ha = (gmst * 15 + lon) * r - ra;
  return Math.asin(Math.sin(lat * r) * Math.sin(dec) + Math.cos(lat * r) * Math.cos(dec) * Math.cos(ha)) / r;
}

function palomarState(now) {
  const alt = sunAltitude(now, PALOMAR.lat, PALOMAR.lon);
  const night = alt < -12;                                   // ZTF observes from ~nautical twilight
  let t = new Date(now);
  for (let i = 0; i < 300; i++) {                            // find the next change, 5-min steps
    t = new Date(t.getTime() + 300000);
    if ((sunAltitude(t, PALOMAR.lat, PALOMAR.lon) < -12) !== night) break;
  }
  return { night, alt, next: t };
}

function agoText(hours) {
  if (hours < 1 / 60) return 'seconds ago';
  if (hours < 1) return `${Math.round(hours * 60)} min ago`;
  if (hours < 48) return `${hours.toFixed(1)} h ago`;
  return `${(hours / 24).toFixed(1)} days ago`;
}

function renderSkyLive() {
  const el = document.getElementById('sky-live-status');
  if (!el) return;
  const now = new Date(), P = palomarState(now), f = skyMap.feed;
  const dt = P.next - now, hh = Math.floor(dt / 3.6e6), mm = Math.round((dt % 3.6e6) / 6e4);
  const pal = now.toLocaleTimeString('en-US', { timeZone: 'America/Los_Angeles', hour: '2-digit', minute: '2-digit' });
  const bey = now.toLocaleTimeString('en-GB', { timeZone: 'Asia/Beirut', hour: '2-digit', minute: '2-digit', second: '2-digit' });
  const lastH = f && f.latest_mjd ? (Date.now() / 864e5 + 40587 - f.latest_mjd) * 24 : null;
  el.innerHTML = `
    <span class="sky-live-badge"><span class="exo-live-dot"></span> LIVE</span>
    <span>Beirut <b>${bey}</b></span>
    <span>UTC <b>${now.toISOString().slice(11, 19)}</b></span>
    <span>Palomar <b>${pal}</b></span>
    <span class="${P.night ? 'on' : 'off'}">ZTF ${P.night ? '<b>observing now</b>' : 'in daylight'} ·
      ${P.night ? 'dawn' : 'night begins'} in ${hh} h ${mm} min</span>
    <span>Newest alert <b>${lastH == null ? '…' : agoText(lastH)}</b>${!P.night && lastH != null ? ' (end of last night)' : ''}</span>
    <span>Feed checked ${skyMap.feedChecked ? agoText((Date.now() - skyMap.feedChecked) / 3.6e6) : '…'}</span>
    ${skyMap.multi ? `<span>24/7 network: <b>${skyMap.multiLive}</b> of ${skyMap.multiTotal} other sources live</span>` : ''}`;
  const fs = document.getElementById('sky-fs-live');
  if (fs) fs.textContent = `Beirut ${bey} · UTC ${now.toISOString().slice(11, 19)} · ZTF ${P.night ? 'observing now' : 'in daylight'} · newest alert ${lastH == null ? '…' : agoText(lastH)}`;
}

async function pollSkyFeed() {
  let f;
  try { f = await (await fetch('/api/sky/live')).json(); } catch { return; }
  if (!f || !f.alerts) return;
  skyMap.feedChecked = Date.now();
  const known = skyMap.feedSeen || null;
  skyMap.feedSeen = new Set([...(known || []), ...f.alerts.map(a => a.oid)]);
  const fresh = known ? f.alerts.filter(a => !known.has(a.oid)) : [];
  skyMap.feed = f;
  if (fresh.length) {
    skyMap.newQueue = (skyMap.newQueue || []).concat(fresh);
    fresh.forEach(a => { a.isNew = true; });
  }
  if (skyMap.liveLayer) {
    skyMap.liveLayer.removeAll && skyMap.liveLayer.removeAll();
    skyMap.liveLayer.addSources(f.alerts.map(a => A.marker(a.ra, a.dec,
      { popupTitle: a.oid, popupDesc: `${a.cls} ${(a.prob * 100).toFixed(0)}% · detected ${agoText((f.mjd_now - a.lastmjd) * 24)}` })));
  }
  const feed = document.getElementById('sky-feed');
  feed.innerHTML = `<div class="sky-feed-title">Newest ZTF detections <small>${escHtml(f.source)} · every 90 s</small></div>` +
    f.alerts.slice(0, 14).map(a => `
      <button class="sky-feed-item${a.isNew ? ' new' : ''}" data-oid="${escHtml(a.oid)}">
        ${a.isNew ? '<i>NEW</i>' : ''}<b>${escHtml(a.oid)}</b> <span>${escHtml(a.cls)} ${(a.prob * 100).toFixed(0)}%</span>
        <em>${agoText((Date.now() / 864e5 + 40587 - a.lastmjd) * 24)}</em></button>`).join('');
  renderSkyLive();
}

function skyTrackAlert(a) {
  const al = skyMap.aladin; if (!al) return;
  if (al.animateToRaDec) { al.setFoV(6); al.animateToRaDec(a.ra, a.dec, 2.5); setTimeout(() => al.setFoV(0.25), 2700); }
  else { al.gotoRaDec(a.ra, a.dec); al.setFoV(0.25); }
  const h = (Date.now() / 864e5 + 40587 - a.lastmjd) * 24;
  setHud(`${a.isNew ? '🆕 ' : ''}${a.oid} · ${a.cls}`,
    `Newest ZTF alert · detected ${agoText(h)} · ${a.ndet} detection${a.ndet > 1 ? 's' : ''} in its history ·
     stamp classifier ${(a.prob * 100).toFixed(0)}% ${escHtml(a.cls)} (VS = variable star, AGN = active galaxy, SN = supernova-like)
     <br><span class="sky-hud-coord">RA ${a.ra.toFixed(5)}° · Dec ${a.dec >= 0 ? '+' : ''}${a.dec.toFixed(5)}° ·
     <a href="${a.alerce_url}" target="_blank" rel="noopener">ALeRCE ↗</a></span>`);
}

async function refreshSkyScan() {
  try {
    const d = await (await fetch('/api/sky/scan')).json();
    if (!d.objects || d.generated_utc === sky.data.generated_utc) return;
    sky.data = d;
    renderSkyStatus(); renderSkyFilters(); renderSkyGrid(); drawTargetMarkers();
  } catch { /* keep the current list */ }
}

function drawTargetMarkers() {
  if (!skyMap.layers) return;
  Object.values(skyMap.layers).forEach(l => l.removeAll && l.removeAll());
  sky.data.objects.forEach(o => {
    const desc = `${o.cls} · ${(o.prob * 100).toFixed(0)}% · ${o.age_days.toFixed(1)} d old` +
      (o.peak_mag ? ` · peak ${o.peak_mag} mag` : '') + `<br><a href="${o.alerce_url}" target="_blank" rel="noopener">ALeRCE ↗</a>`;
    skyMap.layers[o.hunt]?.addSources([A.marker(o.ra, o.dec, { popupTitle: o.oid, popupDesc: desc })]);
  });
}

function startSkyLive() {
  if (skyMap.liveStarted) return;
  skyMap.liveStarted = true;
  document.getElementById('sky-feed').addEventListener('click', e => {
    const b = e.target.closest('.sky-feed-item'); if (!b || !skyMap.feed) return;
    const a = skyMap.feed.alerts.find(x => x.oid === b.dataset.oid);
    if (a) { skyMap.userPaused = true; setSkyTour(false); skyTrackAlert(a);
             document.querySelector('.sky-window').scrollIntoView({ behavior: 'smooth', block: 'center' }); }
  });
  renderSkyLive();
  setInterval(renderSkyLive, 1000);                 // clock + Palomar status
  pollSkyFeed();
  setInterval(pollSkyFeed, 90000);                  // newest alerts
  setInterval(refreshSkyScan, 600000);              // the robots' ranked list
  pollMulti();
  setInterval(pollMulti, 120000);                   // TESS, GCN, LVK, Sun, NEOs
  document.getElementById('obs-grid').addEventListener('click', e => {
    const b = e.target.closest('[data-ra]'); if (!b) return;
    e.preventDefault();
    skyMap.userPaused = true; setSkyTour(false);
    skyFly(parseFloat(b.dataset.ra), parseFloat(b.dataset.dec), 2, b.dataset.title, b.dataset.detail);
    document.querySelector('.sky-window').scrollIntoView({ behavior: 'smooth', block: 'center' });
  });
}


// ── 24/7 network: TESS, NASA GCN, LIGO-Virgo-KAGRA, NOAA SWPC, JPL ──────────
const OBS_ICON = { tess: '🛰️', gcn: '💥', lvk: '🌊', sun: '☀️', neo: '☄️' };
const OBS_COLOR = { tess: '#38bdf8', gcn: '#f472b6', lvk: '#a78bfa', sun: '#fbbf24', neo: '#fb923c' };

function skyFly(ra, dec, fov, title, detail) {
  const al = skyMap.aladin; if (!al) return;
  if (al.animateToRaDec) { al.setFoV(Math.max(fov * 4, 8)); al.animateToRaDec(ra, dec, 2.5); setTimeout(() => al.setFoV(fov), 2700); }
  else { al.gotoRaDec(ra, dec); al.setFoV(fov); }
  setHud(title, detail);
}

async function pollMulti() {
  let d;
  try { d = await (await fetch('/api/live/all')).json(); } catch { return; }
  const now = Date.now(), S = d.sources || {};
  const fresh = src => src.ok && src.latest_utc && (now - Date.parse(src.latest_utc)) < 36 * 3.6e6;
  skyMap.multi = d; skyMap.multiTotal = Object.keys(S).length;
  skyMap.multiLive = Object.values(S).filter(fresh).length;
  // markers for items that have sky positions (TESS TOIs, NEO candidates, GCN events with positions)
  if (skyMap.aladin && window.A) {
    skyMap.obsLayers = skyMap.obsLayers || {};
    for (const [k, src] of Object.entries(S)) {
      const pos = (src.items || []).filter(i => i.ra != null && i.dec != null);
      if (!pos.length) continue;
      if (!skyMap.obsLayers[k]) {
        skyMap.obsLayers[k] = A.catalog({ name: src.observatory || k, color: OBS_COLOR[k], sourceSize: 11, shape: 'triangle' });
        skyMap.aladin.addCatalog(skyMap.obsLayers[k]);
      }
      skyMap.obsLayers[k].removeAll && skyMap.obsLayers[k].removeAll();
      skyMap.obsLayers[k].addSources(pos.map(i => A.marker(i.ra, i.dec, { popupTitle: i.title, popupDesc: escHtml(i.detail || '') })));
    }
  }
  // brand-new positioned items join the tour queue
  const seen = skyMap.multiSeen;
  const all = Object.entries(S).flatMap(([k, src]) => (src.items || []).map(i => ({ ...i, src: k })));
  skyMap.multiSeen = new Set(all.map(i => i.src + ':' + i.id));
  if (seen) all.filter(i => !seen.has(i.src + ':' + i.id) && i.ra != null).forEach(i =>
    (skyMap.newQueue = skyMap.newQueue || []).push({ oid: i.title, cls: i.src.toUpperCase(), prob: 1, ndet: 1,
      lastmjd: Date.parse(i.time_utc) / 864e5 + 40587, ra: i.ra, dec: i.dec, alerce_url: i.url, isNew: true }));

  document.getElementById('obs-grid').innerHTML = Object.entries(S).map(([k, src]) => {
    const live = fresh(src);
    const ageH = src.latest_utc ? (now - Date.parse(src.latest_utc)) / 3.6e6 : null;
    const items = (src.items || []).slice(0, 3).map(i => {
      const pos = i.ra != null ? ` data-ra="${i.ra}" data-dec="${i.dec}" data-title="${escHtml(i.title)}" data-detail="${escHtml((i.detail || '') + ' · ' + (src.observatory || ''))}"` : '';
      return `<a class="obs-item" href="${escHtml(i.url || '#')}" target="_blank" rel="noopener"${pos}>
        <b>${escHtml(i.title)}</b>${i.detail ? `<span>${escHtml(i.detail)}</span>` : ''}
        <em>${i.time_utc ? agoText((now - Date.parse(i.time_utc)) / 3.6e6) : ''}${pos ? ' · 🎯 show on sky' : ''}</em></a>`;
    }).join('');
    return `<div class="obs-card ${live ? 'live' : src.ok ? 'quiet' : 'down'}" style="--obs:${OBS_COLOR[k]}">
      <div class="obs-top"><span class="obs-ico">${OBS_ICON[k] || '•'}</span>
        <div><div class="obs-name">${escHtml(src.observatory || src.name || k)}</div>
        <div class="obs-mode">${escHtml(src.mode || '')}</div></div>
        <span class="obs-light" title="${live ? 'new data in the last 36 h' : src.ok ? 'reachable, nothing new recently' : 'unreachable'}"></span></div>
      <div class="obs-status">${src.ok ? escHtml(src.status || '') : `<span class="exo-warn">Unreachable (${escHtml(src.error || '')})</span>`}
        ${src.stale ? ' <small>(showing last good data)</small>' : ''}</div>
      <div class="obs-latest">${ageH != null ? 'Latest: ' + agoText(ageH) : ''}</div>
      ${items}
      ${src.note ? `<div class="obs-note">${escHtml(src.note)}</div>` : ''}
    </div>`;
  }).join('');
  renderSkyLive();
}
