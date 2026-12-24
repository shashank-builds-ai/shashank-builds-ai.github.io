/* page.js: the header, getting around, sound, and Inspect. */
(function () {
  'use strict';
  const { $, el, copy, clamp, reduced } = Kit, root = document.documentElement, bar = $('bar');

  /* ---------- header: takes the surface under it, steps aside while you read down ---------- */
  const links = [...document.querySelectorAll('#nav a')], grounds = [...document.querySelectorAll('main>section')], NAV = { google: 'walmart', microsoft: 'walmart' }; let was = scrollY;
  function header() {
    const y = scrollY, open = $('nav').classList.contains('open'); if (Math.abs(y - was) > 6) { bar.classList.toggle('away', y > was && y > innerHeight * .6 && !open && !bar.contains(document.activeElement)); was = y; }
    const under = grounds.findLast(n => { const r = n.getBoundingClientRect(); return r.top <= 38 && r.bottom > 38; }), paper = !!under && under.classList.contains('paper'); bar.classList.toggle('paper', paper); bar.classList.toggle('night', !paper);
    const mid = grounds.findLast(n => { const r = n.getBoundingClientRect(); return r.top <= innerHeight * .5 && r.bottom > innerHeight * .5; }), id = mid ? NAV[mid.id] || mid.id : ''; links.forEach(a => a.hash === '#' + id ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
  }
  addEventListener('scroll', header, { passive: true }); addEventListener('resize', header); bar.addEventListener('focusin', () => bar.classList.remove('away'));
  const menu = $('menu'), nav = $('nav'), shut = () => { nav.classList.remove('open'); menu.setAttribute('aria-expanded', 'false'); menu.textContent = 'Menu'; root.style.overflow = ''; };
  menu.addEventListener('click', () => { const open = nav.classList.toggle('open'); menu.setAttribute('aria-expanded', String(open)); menu.textContent = open ? 'Close' : 'Menu'; root.style.overflow = open ? 'hidden' : ''; }); nav.addEventListener('click', shut); addEventListener('keydown', e => { if (e.key === 'Escape') shut(); });

  /* ---------- moving around: to a beat of the film, or to a section ---------- */
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#"]'); if (!a) return; const id = a.hash.slice(1), to = $(id); if (!to) return; e.preventDefault();
    if (!(Show.on && Show.to(id, true))) { const y = to.getBoundingClientRect().top + scrollY - (to.classList.contains('solid') ? 0 : 70), go = how => scrollTo({ top: y, behavior: how }); if (Show.on) Show.begin(); if (reduced || Math.abs(y - scrollY) < innerHeight * 3) go(reduced ? 'instant' : 'smooth'); else Show.leap(() => go('instant'), y > scrollY); to.setAttribute('tabindex', '-1'); to.focus({ preventScroll: true }); if (to.tagName === 'DETAILS') to.open = true; }
    try { history.replaceState(null, '', a.hash); } catch (err) { /* some viewers do not allow it */ }
  });
  $('open').addEventListener('click', () => Show.open()); $('copy-email').addEventListener('click', e => copy(e.currentTarget.dataset.copy, e.currentTarget));
  // arrow and page keys step through the film a beat at a time
  addEventListener('keydown', e => { if (!Show.on || e.target.closest('input,textarea,select,dialog,[role=tab],.hit,.scroll') || e.metaKey || e.ctrlKey || e.altKey) return; const k = { PageDown: 1, PageUp: -1, ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!k) return; if (!Show.opened) { e.preventDefault(); Show.open(); return; } const { beat: here, covered } = Show.locate(), beat = Show.aim && performance.now() < Show.aim.until ? Show.aim.beat : here; if (covered) return; const i = Show.beats.indexOf(beat) + k, next = Show.beats[i]; if (!next || !(beat.act.joined || next.act === beat.act || k < 0)) return; e.preventDefault(); Show.to(next.id, true); });

  /* ---------- headings of the ordinary sections widen into place ---------- */
  if (!reduced) { const open = new IntersectionObserver(list => list.forEach(e => { if (!e.isIntersecting) return; open.unobserve(e.target); const wide = getComputedStyle(e.target).fontStretch; e.target.animate([{ fontStretch: '78%', opacity: 0 }, { fontStretch: wide, opacity: 1 }], { duration: 1000, easing: 'cubic-bezier(.16,.84,.24,1)', fill: 'backwards' }); }), { rootMargin: '0px 0px -8% 0px' }); document.querySelectorAll('.solid .head').forEach(n => open.observe(n)); }

  /* ---------- sound: made here, off until asked for ---------- */
  const sound = $('sound'); let audio = null;
  function tune() {
    const A = new (window.AudioContext || window.webkitAudioContext)(), out = A.createGain(), low = A.createBiquadFilter(), echo = A.createConvolver(), n = A.sampleRate * 3.2, room = A.createBuffer(2, n, A.sampleRate);
    for (let c = 0; c < 2; c++) { const d = room.getChannelData(c); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, 2.6); } echo.buffer = room; low.type = 'lowpass'; low.frequency.value = 420; out.gain.value = 0; out.connect(A.destination); echo.connect(out); low.connect(out); low.connect(echo);
    for (const [f, g] of [[55, .20], [82.4, .13], [110.3, .09], [164.8, .05], [220.6, .028]]) { const o = A.createOscillator(), v = A.createGain(), l = A.createOscillator(), m = A.createGain(); o.type = f < 100 ? 'triangle' : 'sine'; o.frequency.value = f; v.gain.value = g; l.frequency.value = .04 + Math.random() * .07; m.gain.value = g * .6; l.connect(m); m.connect(v.gain); o.connect(v); v.connect(low); o.start(); l.start(); }
    const ping = (from, to, long, loud) => { const o = A.createOscillator(), v = A.createGain(), t = A.currentTime; o.frequency.setValueAtTime(from, t); o.frequency.exponentialRampToValueAtTime(to, t + long * .5); v.gain.setValueAtTime(0, t); v.gain.linearRampToValueAtTime(loud, t + .008); v.gain.exponentialRampToValueAtTime(.0004, t + long); o.connect(v); v.connect(echo); v.connect(out); o.start(t); o.stop(t + long + .1); };
    // something solid: a short burst of noise over a falling note
    const knock = (from, to, loud) => { const t = A.currentTime, n = A.sampleRate * .05 | 0, b = A.createBuffer(1, n, A.sampleRate), d = b.getChannelData(0), s = A.createBufferSource(), v = A.createGain(); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / (A.sampleRate * .004)); s.buffer = b; v.gain.value = loud * 1.6; s.connect(v); v.connect(out); v.connect(echo); s.start(t); ping(from, to, .22, loud * 2.4); };
    return { A, ping, knock, set(on) { out.gain.cancelScheduledValues(A.currentTime); out.gain.setTargetAtTime(on ? .55 : 0, A.currentTime, .5); if (on) A.resume(); else setTimeout(() => { if (sound.getAttribute('aria-pressed') !== 'true') A.suspend(); }, 2600); } };
  }
  const live = () => audio && sound.getAttribute('aria-pressed') === 'true';
  sound.addEventListener('click', () => { const on = sound.getAttribute('aria-pressed') !== 'true'; sound.setAttribute('aria-pressed', String(on)); try { audio = audio || tune(); audio.set(on); if (on) audio.ping(1180, 690, 1.1, .16); } catch (e) { sound.hidden = true; } });
  addEventListener('sound', e => { if (!live()) return; if (e.detail === 'open') { audio.knock(420, 260, .10); audio.ping(180, 420, 1.4, .12); } else if (e.detail === 'shut') audio.knock(170, 62, .30); else audio.ping(320, 190, .5, .10); }); addEventListener('beat', () => { if (live()) audio.ping(620, 410, .9, .05); });

  /* ---------- Inspect: what is being drawn, and the Python that wrote this section ---------- */
  const drawer = $('drawer'), button = $('inspect'); let frames = 0, from = 0, spin = 0;
  const cells = [['Frames a second', () => ''], ['Picture', () => Show.on ? `${Engine.w} × ${Engine.h} pixels` : 'flat page'], ['Scene', () => Show.now && Show.on ? Show.now.scene : 'none'], ['Shapes drawn', () => Show.on ? `${(Engine.stats.triangles / 1e3).toFixed(0)} thousand triangles` : 'none'], ['Draw calls', () => Show.on ? String(Engine.stats.calls) : 'none'], ['Python', () => Py.words(Py)]].map(([k, f]) => { const v = el('dd', {}, f()); return { v, f, n: el('div', {}, el('dt', {}, k), v) }; });
  const beat = now => { if (!drawer.open) return; frames++; if (now - from > 500) { cells[0].v.textContent = String(Math.round(frames * 1000 / (now - from))); cells.slice(1).forEach(c => { c.v.textContent = c.f(); }); frames = 0; from = now; } spin = requestAnimationFrame(beat); };
  function inspect() {
    if (drawer.open) { drawer.close(); return; } const mid = grounds.findLast(n => { const r = n.getBoundingClientRect(); return r.top <= innerHeight * .5 && r.bottom > innerHeight * .5; }) || grounds[0], code = document.querySelector(`template[data-source="${mid.id}"]`);
    drawer.replaceChildren(el('div', { class: 'top' }, el('h2', {}, 'How this section is built'), el('button', { type: 'button', class: 'tool text', onclick: () => drawer.close() }, 'Close')), el('dl', { class: 'live' }, cells.map(c => c.n)), el('div', { class: 'from' }, ...(code ? [...code.content.cloneNode(true).children] : []))); drawer.show(); button.setAttribute('aria-pressed', 'true'); frames = 0; from = performance.now(); cancelAnimationFrame(spin); requestAnimationFrame(beat);
  }
  drawer.addEventListener('close', () => { button.setAttribute('aria-pressed', 'false'); button.focus({ preventScroll: true }); }); button.addEventListener('click', inspect); addEventListener('keydown', e => { if (e.key === 'Escape' && drawer.open) drawer.close(); if ((e.key === 'x' || e.key === 'X') && !e.metaKey && !e.ctrlKey && !e.altKey && !e.target.closest('input,textarea')) inspect(); });

  // no 3D here: every project over a picture of its own, and the skills as a plain list
  addEventListener('nofilm', () => {
    document.querySelectorAll('.beat[data-scene]').forEach(b => { if (b.dataset.scene !== 'chip') b.style.backgroundImage = `url(img/${b.dataset.scene === 'cube' ? 'cube' : b.id}.jpg)`; }); document.querySelector('#about details').open = true; if (reduced) return;
    // the same change without the film: only the project in the middle of the screen is lit, and its name comes first
    root.classList.add('stepped'); const see = new IntersectionObserver(list => list.forEach(e => e.target.classList.toggle('lit', e.isIntersecting)), { rootMargin: '-36% 0px' }); document.querySelectorAll('#walmart .beat,#google .beat,#microsoft .beat').forEach(b => see.observe(b));
  });
  Show.boot(); header();
})();
