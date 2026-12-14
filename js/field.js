// Shared behavior for the Field guide pages: the homepage, artifact catalog, blog and posts.
// Theme, menu, site search, the promo video dialog and the back-to-top button.
// Bump the ?v= token on those four pages when this file or css/field.css changes.
(function () {
  'use strict';
  const API = 'https://leapps-api.4n6-198.workers.dev';
  const root = document.documentElement;
  const $ = (s, el) => (el || document).querySelector(s);
  const $$ = (s, el) => [...(el || document).querySelectorAll(s)];

  const TOOLS = [
    { id: 'ileapp', name: 'iLEAPP', repo: 'abrignoni/iLEAPP' },
    { id: 'aleapp', name: 'ALEAPP', repo: 'abrignoni/ALEAPP' },
    { id: 'rleapp', name: 'RLEAPP', repo: 'abrignoni/RLEAPP' },
    { id: 'vleapp', name: 'VLEAPP', repo: 'abrignoni/VLEAPP' },
    { id: 'dleapp', name: 'DLEAPP', repo: 'abrignoni/DLEAPP' },
  ];

  // Blog posts that explain an artifact module. Each line links both ways: the catalog record
  // points to the post, and the post points to the record. Key: tool id / module file name.
  const RESEARCH = {
    'ileapp/findMySearchpartyd': '2026-11-26-find-my-searchpartyd-in-ileapp',
    'ileapp/appSnapshots': '2026-11-25-tiled-app-snapshots-ios-26-27',
  };

  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  // Letters and digits plus the characters a file path is searched by.
  const norm = s => String(s).toLowerCase().replace(/[^\p{L}\p{N}.@/]+/gu, '');
  const terms = s => String(s).split(/\s+/).map(norm).filter(Boolean);
  // "sms.db" and "sms.py" both name the sms module.
  const stem = s => norm(s).replace(/\.(?:db|sqlite\w*|plist|json|xml|py|log|txt|csv|dat|pb|realm|segb|abx|storedata)$/, '');
  const postUrl = slug => '/blog-post?post=' + encodeURIComponent(slug);
  const moduleUrl = (tool, mod) => '/artifacts?tool=' + tool + '&module=' + encodeURIComponent(mod);
  const shortDate = iso => {
    const d = new Date(iso + 'T00:00:00');
    return isNaN(d) ? String(iso || '') : d.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
  };

  // Release lists arrive one at a time and push the page down. Keep the section named in the
  // address in place until they are all in, unless the reader has started moving around.
  function holdSection(done) {
    let hold = true;
    const release = () => { hold = false; };
    const jump = () => {
      let id = location.hash.slice(1);
      try { id = decodeURIComponent(id); } catch (e) { /* a stray % in the address: use it as typed */ }
      const el = hold && id && document.getElementById(id);
      if (el) el.scrollIntoView({ behavior: 'instant' });
    };
    const again = () => { hold = true; jump(); };
    const moves = ['wheel', 'touchmove', 'pointerdown', 'keydown'];
    moves.forEach(m => window.addEventListener(m, release, { passive: true }));
    window.addEventListener('hashchange', again);
    const size = new ResizeObserver(jump);
    size.observe(document.querySelector('main'));
    jump();
    done.then(() => setTimeout(() => {
      jump();
      size.disconnect();
      window.removeEventListener('hashchange', again);
      moves.forEach(m => window.removeEventListener(m, release));
    }, 3000)); // images and fonts can still move the page for a moment
  }

  window.Field = { API, TOOLS, RESEARCH, esc, norm, terms, stem, postUrl, moduleUrl, shortDate, holdSection };

  // ── Theme ────────────────────────────────────────────────────────────────
  // The head script sets data-theme before the first paint. This handles the switch.
  const themeBtn = $('.theme-switch');
  function showTheme() {
    const label = root.dataset.theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode';
    themeBtn.setAttribute('aria-label', label);
    themeBtn.title = label;
    const meta = $('meta[name="theme-color"]');
    if (meta) meta.content = root.dataset.theme === 'dark' ? '#11191F' : '#FAF9F4';
  }
  showTheme();
  themeBtn.addEventListener('click', () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem('lp-theme', root.dataset.theme); } catch (_) { /* this page only */ }
    showTheme();
  });

  // ── Menu ─────────────────────────────────────────────────────────────────
  const nav = $('#mainnav'), menu = $('.menu');
  function setMenu(open) {
    nav.classList.toggle('open', open);
    menu.setAttribute('aria-expanded', String(open));
    menu.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  }
  menu.addEventListener('click', () => setMenu(!nav.classList.contains('open')));
  nav.addEventListener('click', e => { if (e.target.closest('a')) setMenu(false); });
  document.addEventListener('click', e => { if (!menu.contains(e.target) && !nav.contains(e.target)) setMenu(false); });

  // ── Site search ──────────────────────────────────────────────────────────
  // Three sources: blog/posts/index.json, search-index.json and the parser file list of each
  // tool. The file lists carry names only, so a search inside file paths goes to the catalog.
  const dlg = $('#search'), field = $('#search input'), out = $('#search .matches'), status = $('#search .results p');
  let index = null;
  function loadIndex() {
    if (index) return index;
    const get = u => fetch(u).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(d => (Array.isArray(d) ? d : []));
    const missing = [];
    const part = (name, p) => p.catch(() => { missing.push(name); return []; });
    index = Promise.all([
      part('blog posts', get('/blog/posts/index.json')),
      part('site pages', get('/search-index.json')),
      ...TOOLS.map(t => part(t.name, get(`${API}/repos/${t.repo}/contents/scripts/artifacts`))),
    ]).then(([posts, pages, ...lists]) => {
      const modules = lists.flatMap((files, i) => files
        .filter(f => f.name.endsWith('.py') && f.name !== '__init__.py')
        .map(f => ({ name: f.name.slice(0, -3), tool: TOOLS[i], key: norm(f.name.slice(0, -3)) + ' ' + norm(TOOLS[i].name) })));
      posts.forEach(p => { p.key = [p.title, p.author, p.excerpt, ...(p.tags || [])].map(norm).join(' '); });
      pages.forEach(p => { p.key = [p.title, p.excerpt, p.page].map(norm).join(' '); });
      if (missing.length) index = null;       // try again on the next search
      return { posts, pages, modules, missing };
    });
    return index;
  }
  function moduleHits(list, q) {
    const words = [...new Set(terms(q).map(w => stem(w) || w))], whole = stem(q.replace(/\s+/g, ''));
    if (!words.length) return [];
    const rank = m => { const n = norm(m.name); return n === whole ? 0 : n.startsWith(whole) ? 1 : n.includes(whole) ? 2 : 3; };
    return list.filter(m => words.every(w => m.key.includes(w)))
      .sort((a, b) => rank(a) - rank(b) || a.name.length - b.name.length || a.name.localeCompare(b.name));
  }
  const textHits = (list, q) => {
    const words = terms(q), whole = norm(q);
    return words.length ? list.filter(p => words.every(w => p.key.includes(w)))
      .sort((a, b) => norm(b.title).includes(whole) - norm(a.title).includes(whole)) : [];
  };
  let turn = 0;
  async function search() {
    const q = field.value.trim(), mine = ++turn;
    $('#search .results').hidden = !q;
    if (!q) return;
    if (!out.children.length) status.textContent = 'Loading the index…';
    const data = await loadIndex();
    if (mine !== turn) return;                // a newer query is on its way
    const mods = moduleHits(data.modules, q), posts = textHits(data.posts, q), pages = textHits(data.pages, q);
    const link = (href, title, small) => `<a href="${esc(href)}"><b>${esc(title)}</b><small>${esc(small)}</small></a>`;
    const more = (n, cap) => (n > cap ? `, first ${cap} shown` : '');
    const group = (title, rows) => (rows.length ? `<h3>${title}</h3>${rows.join('')}` : '');
    const total = mods.length + posts.length + pages.length;
    status.textContent = (total ? [
      `${mods.length} parser${mods.length === 1 ? '' : 's'}${more(mods.length, 5)}`,
      `${posts.length} post${posts.length === 1 ? '' : 's'}${more(posts.length, 4)}`,
      `${pages.length} page${pages.length === 1 ? '' : 's'}${more(pages.length, 4)}`].join(' / ') : 'Nothing by that name.') +
      (data.missing.length ? ` Could not load: ${data.missing.join(', ')}.` : '');
    out.innerHTML =
      group('Artifacts', mods.slice(0, 5).map(m => link(moduleUrl(m.tool.id, m.name), m.name, `${m.tool.name} / ${m.name}.py`))) +
      group('Blog posts', posts.slice(0, 4).map(p => link(postUrl(p.slug), p.title, `${p.author} / ${p.date}`))) +
      group('Site pages', pages.slice(0, 4).map(p => link(p.url.replace(/^https:\/\/leapps\.org/, '') || '/', p.title, p.page)));
    const deeper = $('#search .deeper');
    deeper.href = '/artifacts?q=' + encodeURIComponent(q);
    deeper.textContent = `Search every artifact name, path and author for “${q}”`;
  }
  function openSearch() {
    if ($$('dialog').some(d => d.open)) return;
    setMenu(false);
    dlg.showModal();
    field.focus();
    field.select();
    loadIndex();
  }
  let wait;
  $('.find').addEventListener('click', openSearch);
  // A search field uses Escape to clear itself first, so close the window here.
  $('#search').addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); $('#search').close(); } });
  field.addEventListener('input', () => { clearTimeout(wait); wait = setTimeout(search, 120); });
  field.addEventListener('keydown', async e => {
    if (e.key !== 'Enter' || !field.value.trim()) return;
    e.preventDefault();
    clearTimeout(wait);
    const asked = field.value;
    await search();
    if (!dlg.open || field.value !== asked) return; // closed or changed while the index loaded
    const first = $('a', out) || $('#search .deeper');
    if (first) first.click();
  });
  dlg.addEventListener('keydown', e => {
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    const stops = [field, ...$$('.results:not([hidden]) a', dlg)], at = stops.indexOf(document.activeElement);
    if (at < 0) return;
    e.preventDefault();
    stops[(at + (e.key === 'ArrowDown' ? 1 : -1) + stops.length) % stops.length].focus();
  });
  $$('.examples button', dlg).forEach(b => b.addEventListener('click', () => { field.value = b.textContent; search(); field.focus(); }));
  // A result on the page already open changes only the address, so close the dialog first.
  dlg.addEventListener('click', e => { if (e.target === dlg || e.target.closest('a')) dlg.close(); });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && nav.classList.contains('open')) { setMenu(false); menu.focus(); }
    const typing = e.target.closest && e.target.closest('input, select, textarea, [contenteditable]');
    if (e.key === '/' && !typing && !e.metaKey && !e.ctrlKey && !e.altKey) { e.preventDefault(); openSearch(); }
  });

  // ── Promo videos ─────────────────────────────────────────────────────────
  // Without dialog support the links still open the MP4.
  const box = $('#lp-video-dialog');
  if (box && box.showModal) {
    const v = $('video', box);
    $$('.lp-video-open').forEach(a => a.addEventListener('click', e => {
      e.preventDefault();
      const k = a.dataset.video, ver = a.dataset.v || '20261015';
      $('#lp-video-dialog-title').textContent = a.dataset.title || '';
      v.poster = `/videos/${k}-intro.jpg?v=${ver}`;
      v.src = `/videos/${k}-intro.mp4?v=${ver}`;
      box.showModal();
      const p = v.play();
      if (p && p.catch) p.catch(() => {});
    }));
    box.addEventListener('close', () => { v.pause(); v.removeAttribute('src'); v.load(); });
    box.addEventListener('click', e => { if (e.target === box) box.close(); });
  }
  $$('dialog .close').forEach(b => b.addEventListener('click', () => b.closest('dialog').close()));

  // ── Wide tables ──────────────────────────────────────────────────────────
  // A table that scrolls sideways needs a tab stop, so a keyboard can scroll it.
  $$('.lp-table-scroll').forEach(box => {
    const sync = () => {
      if (box.scrollWidth > box.clientWidth + 1) box.tabIndex = 0;
      else box.removeAttribute('tabindex');
    };
    if (!window.ResizeObserver) { box.tabIndex = 0; return; }
    sync();
    const watch = new ResizeObserver(sync);
    watch.observe(box);
    watch.observe($('table', box));
  });

  // ── Printing ─────────────────────────────────────────────────────────────
  // Closed "Details and limits" blocks would not print: open them, then put back.
  let opened = [];
  window.addEventListener('beforeprint', () => {
    const shut = $$('.lp-more:not([open])');
    shut.forEach(d => { d.open = true; });
    opened = opened.concat(shut);
  });
  window.addEventListener('afterprint', () => { opened.forEach(d => { d.open = false; }); opened = []; });

  // ── Back to top ──────────────────────────────────────────────────────────
  const up = $('.totop');
  const onScroll = () => up.classList.toggle('on', window.scrollY > 600);
  window.addEventListener('scroll', onScroll, { passive: true });
  up.addEventListener('click', () => window.scrollTo({ top: 0 }));
  onScroll();
})();
