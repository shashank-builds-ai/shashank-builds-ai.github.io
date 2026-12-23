/* show.js: the page is a film, and the scroll bar is its timeline.
 *
 * Each .act is pinned while its beats play. A beat names the 3D scene behind it. This file works out which beat
 * you are in, changes one project for the next, builds what is coming before you get there, and lowers the
 * picture's resolution (never the page's text) when a machine cannot keep up.
 */
(function () {
  'use strict';
  const { $, el, clamp, lerp, smooth } = Kit, E = window.Engine, root = document.documentElement, scenes = E.scenes;
  const Show = window.Show = { on: false, beats: [], acts: [], now: null, hooks: {}, paused: false };
  const EDGE = .26;                                                          // half a fade, in screens of scrolling
  let vh = 1, last = 0, running = false, built = null, opened = false;

  /* ---------- the timeline ---------- */
  document.querySelectorAll('.act').forEach(node => {
    const act = { id: node.id, node, stick: node.querySelector('.stick'), beats: [] };
    node.querySelectorAll('.beat').forEach(b => { const beat = { id: b.id, node: b, act, scene: b.dataset.scene, long: +b.dataset.long || 1.5, index: act.beats.length, seen: -1, job: b.matches('.work,.opening') && node.id !== 'about', naming: b.querySelector('.naming>div'), bar: b.querySelector('.bars .now') }; act.beats.push(beat); Show.beats.push(beat); });
    act.long = act.beats.reduce((n, b) => n + b.long, 0); node.style.setProperty('--long', act.long); Show.acts.push(act);
  });
  function measure() {
    vh = Show.acts[0].stick.clientHeight || innerHeight;
    for (const act of Show.acts) {
      act.top = act.node.getBoundingClientRect().top + scrollY; act.end = act.top + act.long * vh; act.joined = !!(act.node.nextElementSibling && act.node.nextElementSibling.classList.contains('act'));
      let at = act.top; for (const b of act.beats) { b.from = at; at += b.long * vh; b.to = at; }
    }
  }
  /* which beat is on, and how far into it we are */
  function locate(y) {
    let here = Show.beats[0]; for (const b of Show.beats) if (y >= b.from - 1) here = b;
    const next = Show.beats[Show.beats.indexOf(here) + 1];
    if (y > here.act.end && !here.act.joined && next && next.act !== here.act && next.act.top - y < vh * .999 && next.act.top - y < y - here.act.end) here = next;
    const covered = !here.act.joined && y > here.act.end + vh * 1.02 || y < here.act.top - vh * 1.02; return { beat: here, p: clamp((y - here.from) / (here.to - here.from)), at: (y - here.from) / vh, covered };
  }
  Show.locate = () => locate(scrollY); Show.measure = measure;

  /* ---------- scenes: built when needed, and in quiet moments before that ---------- */
  const order = [...new Set(['laptop', 'melt', ...Show.beats.map(b => b.scene)])].filter(n => scenes[n]);
  const ready = name => { const S = scenes[name]; if (!S.ready) { S.build(); S.used = performance.now(); } return S; };
  const quiet = window.requestIdleCallback ? f => requestIdleCallback(f, { timeout: 1500 }) : f => setTimeout(f, 180);
  async function prepare() {
    for (const name of order) {
      await new Promise(quiet); while (Show.paused || document.hidden || cut.on || scenes.laptop.state === 'opening' || Show.speed > 2.5) await new Promise(r => setTimeout(r, 160));
      if (window.SMALL && Show.beats.findIndex(b => b.scene === name) > Show.beats.indexOf(Show.now) + 4) { await new Promise(r => { const wait = () => Show.beats.findIndex(b => b.scene === name) > Show.beats.indexOf(Show.now) + 4 ? setTimeout(wait, 500) : r(); wait(); }); }
      const S = ready(name); if (name !== 'melt' && !S.live) { if (S.update && name !== 'laptop') S.update(0, E.time); await E.warm(S); built = null; }
    }
  }
  /* on a phone, scenes a long way off give their memory back */
  function tidy() { if (!window.SMALL) return; const i = Show.beats.indexOf(Show.now), near = new Set(['laptop', 'melt', cut.on ? cut.from.scene : '']); for (let k = i - 2; k <= i + 3; k++) if (Show.beats[k]) near.add(Show.beats[k].scene); order.forEach(n => { if (scenes[n].live && !near.has(n)) E.sleep(scenes[n]); }); }

  /* ---------- the opening: click, name, gravity, liquid ---------- */
  const open = () => { if (scenes.laptop.state !== 'closed') return; if (E.reduced) { scenes.laptop.jump(); arrive(); return; } scenes.laptop.open(); root.classList.add('opening'); dispatchEvent(new CustomEvent('sound', { detail: 'open' })); };
  const arrive = () => { if (opened) return; opened = true; root.classList.add('opening', 'opened'); };
  Show.open = open; let loose = 0;
  function intro(p, dt) {
    const L = ready('laptop'), M = scenes.melt; L.unwind(); L.onarrive = arrive;
    if (L.state === 'closed' && p > .03) open(); if (L.state !== 'open' && p > .5) { L.jump(); arrive(); }
    if (L.state !== 'open' || !opened) { L.update(L.state === 'opening' ? Math.min(Show.gap || dt, .2) : dt, E.time); E.draw(L, null, 0, null, L.look); words(L); return; }
    const go = p > .14; if (E.reduced) { const S = ready('store'); S.update(dt, E.time); root.classList.toggle('loose', go); E.draw(S, null, 0, null, { ...S.look, dim: smooth(.4, 1.4, p) }); return; }
    if (go && !M.awake) { ready('melt').wake(); M.returning = M.reform = false; }
    if (M.awake) {
      if (go && !M.returning) M.fall(E.pointer.seen ? E.pointer.px : E.W * .5); loose = go || E.pointer.down ? 0 : loose + dt;
      const heat = smooth(.78, 1.35, p), was = M.heat; M.heat = heat; M.level = smooth(1.2, 2.3, p); if (heat === 0 && was > 0) M.reform = true; M.returning = !!M.reform || !go && loose > (M.dropped ? 5 : 0);
      M.hasNext = M.level > 0; const next = M.level > 0 ? ready('store') : null; if (next) next.update(dt, E.time); M.update(dt, E.time); root.classList.toggle('loose', M.awake);
      if (M.awake) { const calm = lerp(.0012, M.look.bloom, heat); E.draw(M, next, 0, 'liquid', next ? { ...M.look, bloom: lerp(calm, next.look.bloom, M.level), vignette: next.look.vignette * M.level, threshold: next.look.threshold } : { ...M.look, bloom: calm }); return; }
    }
    root.classList.remove('loose'); M.dropped = M.reform = false; blank();
  }
  /* what the laptop's screen says goes over the finished picture */
  const words = L => { if (!L.over || L.state === 'closed') return; const g = E.gl; g.setRenderTarget(null); g.autoClear = false; g.render(L.over, L.camera); g.autoClear = true; };
  const blank = () => { if (built === 'blank') return; built = 'blank'; E.gl.setRenderTarget(null); E.gl.setClearColor(0, 1); E.gl.clear(); };

  /* ---------- the words of each beat ---------- */
  function captions(y) {
    for (const b of Show.beats) {
      if (b.act.id === 'top') continue; let a = 1, z = 1;
      if (b.job) { const here = cut.on ? b === cut.to || b === cut.from && !cut.swapped : b === Show.now; a = !here ? 0 : b.act === Show.acts[1] && b.index === 0 && !cut.on ? smooth(b.from + vh * .06, b.from + vh * (EDGE + .06), y) : 1; }
      else {
        const first = b.index === 0, final = b.index === b.act.beats.length - 1, joined = b.act.joined || !final;
        a = b.act.id === 'contact' ? +(y >= b.from + vh * 1.12 - 1) : first ? +(y > b.act.top - vh) : smooth(b.from + vh * .06, b.from + vh * (EDGE + .06), y); z = joined ? 1 - smooth(b.to - vh * (EDGE + .06), b.to - vh * .05, y) : 1;
      }
      const o = Math.min(a, z); if (Math.abs(o - b.seen) < .002) continue; b.seen = o; const s = b.node.style; s.opacity = o.toFixed(3); s.setProperty('--shift', b.job && a === 1 ? '0px' : `${((1 - a) * 34 - (1 - z) * 34).toFixed(1)}px`); const on = o > .02; if (on !== b.node.classList.contains('on')) { b.node.classList.toggle('on', on); b.node.inert = !on; }
    }
  }

  /* ---------- from one project to the next ----------
   * Crossing the line between two projects starts a change that takes the same time however fast you scroll. Liquid
   * metal wipes the old picture off, the next name stands alone on black, and then the lights come up on its scene
   * while the name moves to its place. Two projects can share a scene: it is redrawn from the new side while it is dark.
   * Between two companies there is enough metal to fill the screen, and the name stays a little longer.
   */
  const PROJECT = { wipe: .80, thick: .27, hold: .26 }, COMPANY = { wipe: 1.10, thick: .56, hold: .46 }, LIFT = .50, END = .76;      // seconds; thick is half the metal's height, in screens
  const GLOW = { store: [.9, .95, 1], sorter: [1, .42, .10], dock: [1, .20, .12], rack: [.10, 1, .42], plan: [.20, .52, 1], road: [1, .62, .12], marbles: [1, .58, .20], hall: [1, .26, .16] };      // the colour the metal picks up: the next scene's own light
  const cut = Show.cut = { on: false, from: null, to: null, how: PROJECT, t: 0, way: 1, big: 1, back: false, swapped: false, was: 1, lit: 1 }; let stage = null;
  const veil = (n, y, f, under) => { const m = y === null ? '' : `linear-gradient(${under ? 'transparent' : '#000'} ${y.toFixed(1)}px,${under ? '#000' : 'transparent'} ${(y + f).toFixed(1)}px)`; n.style.webkitMaskImage = m; n.style.maskImage = m; };
  const plain = b => { b.node.classList.remove('arriving'); b.node.style.removeProperty('--rest'); b.node.style.removeProperty('--shade'); veil(b.node, null); b.naming.style.transform = ''; veil(b.naming, null); };
  const enter = b => { if (stage === b) return; if (stage) hook(stage, 'leave'); stage = b; hook(b, 'enter'); };
  function aim(b) {
    cut.to = b; b.node.classList.add('arriving'); b.node.style.setProperty('--rest', '0'); b.node.style.setProperty('--shade', '0'); const n = b.naming, left = n.getBoundingClientRect().left, r = document.createRange(), count = n.querySelector('.count'); r.selectNodeContents(n.lastElementChild);
    const wide = Math.max(r.getBoundingClientRect().right, count ? count.lastElementChild.getBoundingClientRect().right : 0) - left; cut.big = clamp(Math.min((innerWidth - left * 2) * .97 / Math.max(1, wide), vh * .62 / Math.max(1, n.offsetHeight)), 1, count ? 2.7 : 2.1);
  }
  function change(from, to) {
    if (cut.on && !cut.swapped) { cut.back = to === cut.from; if (!cut.back && to !== cut.to) { plain(cut.to); aim(to); } return; }      // still wiping: only where it ends has changed
    const was = cut.on ? cut.lit : 1; if (cut.on) from = cut.to;
    Object.assign(cut, { on: true, from, how: from.act === to.act ? PROJECT : COMPANY, t: 0, way: Show.beats.indexOf(to) > Show.beats.indexOf(from) ? 1 : -1, back: false, swapped: false, was, lit: 0 }); aim(to);
  }
  function settle() { if (!cut.on) return; cut.on = false; plain(cut.from); plain(cut.to); if (!cut.back) enter(cut.to); captions(scrollY); tidy(); if (Show.aim && Show.aim.beat === cut.to) cut.to.node.focus({ preventScroll: true }); }
  /* the name, from large in the middle of the screen (q = 0) to its place among the words (q = 1) */
  function name(b, q, edge, under) {
    const n = b.naming, home = n.parentNode.getBoundingClientRect().top, size = lerp(cut.big, 1, q), top = lerp((vh - n.offsetHeight * cut.big) / 2, home, q);
    n.style.transform = q >= 1 ? '' : `translate(0px,${(top - home).toFixed(2)}px) scale(${size.toFixed(4)})`; veil(n, edge === null ? null : (edge - top) / size, 46 / size, under);
  }
  function turn(dt, p) {
    const real = Math.min(Show.gap || dt, .16), { wipe, thick, hold } = cut.how, up = cut.way > 0, u = E.mixes.hand.uniforms; cut.t += cut.back ? -real * 1.4 : real; const t = cut.t; if (t <= 0) { settle(); return false; }
    u.way.value = cut.way; u.thick.value = thick; u.tint.value.set(...GLOW[cut.to.scene]); const aimed = S => u.focus.value.set(...(S.tall ? [.5, .68] : [.68, .5]));
    if (t < wipe) {
      const A = ready(cut.from.scene), k = t / wipe, c = lerp(-thick - .12, 1.12 + thick, k), lead = c + thick, trail = c - thick; A.update(dt, E.time); aimed(A); u.lit.value = -1; u.was.value = cut.was; E.draw(A, null, k, 'hand', A.look);
      if (up) { veil(cut.from.node, (1 - lead) * vh - 40, 40, false); name(cut.to, 0, (1 - trail) * vh - 10, true); } else { veil(cut.from.node, lead * vh, 40, true); name(cut.to, 0, trail * vh - 36, false); } return true;
    }
    const B = ready(cut.to.scene), lift = wipe + hold, q = clamp((t - lift) / LIFT); if (!cut.swapped) { cut.swapped = true; captions(scrollY); plain(cut.from); cut.to.node.style.removeProperty('--shade'); enter(cut.to); B.still && B.still(); }
    hook(stage, 'frame', p, dt); B.update(dt, E.time); aimed(B); u.lit.value = cut.lit = clamp((t - wipe - .08) / (hold + .54)); E.draw(B, null, 1, 'hand', B.look);
    name(cut.to, q < .5 ? 4 * q * q * q : 1 - Math.pow(2 - 2 * q, 3) / 2, null); cut.to.node.style.setProperty('--rest', smooth(lift + .36, lift + END, t).toFixed(3)); if (t >= lift + END) settle(); return true;
  }

  /* ---------- a frame ---------- */
  const hook = (b, name, ...a) => { const h = Show.hooks[b.id]; if (h && h[name]) h[name](...a); };
  function play(dt) {
    const y = scrollY, { beat, p, at, covered } = locate(y); Show.speed = lerp(Show.speed || 0, Math.abs(y - (Show.y ?? y)) / vh / Math.max(dt, .004), .2); Show.y = y;
    if (beat !== Show.now) { const was = Show.now; Show.now = beat; if (was && was.job && beat.job && !covered && !E.reduced) change(was, beat); else { settle(); enter(beat); } marks(beat); tidy(); dispatchEvent(new CustomEvent('beat', { detail: beat })); }
    if (covered) settle(); captions(y); if (beat.bar) beat.bar.style.setProperty('--p', p.toFixed(3)); if (covered) return false; E.follow(dt);
    root.classList.toggle('past', beat.act.id !== 'top'); if (beat.act.id === 'top') { hook(beat, 'frame', p, dt); intro(at, dt); return true; }
    if (scenes.melt.awake) scenes.melt.rest(); if (!opened) { scenes.laptop.ready && scenes.laptop.jump(); arrive(); } root.classList.remove('loose');
    if (cut.on && turn(dt, p)) return true; hook(beat, 'frame', p, dt);
    if (beat.act.id === 'contact') { const L = ready('laptop'), t = E.reduced ? +(at > .5) : clamp((at - .12) / 1.0); L.wind(t * L.length, '#contact .hello'); L.update(dt, E.time); const edge = clamp((at + EDGE) / (EDGE * 2)); if (edge < 1) { const C = ready('cube'); C.update(dt, E.time); E.draw(C, L, edge, 'fade', C.look); } else { E.draw(L, null, 0, null, L.look); if (t < 1) words(L); } return true; }
    // the last of the cube fades into the laptop
    const A = ready(beat.scene), next = Show.beats[Show.beats.indexOf(beat) + 1]; A.update(dt, E.time);
    if (next && next.act.id === 'contact' && y > beat.to - EDGE * vh) { const L = ready('laptop'); L.wind(0, '#contact .hello'); L.update(dt, E.time); E.draw(A, L, clamp((at - beat.long + EDGE) / (EDGE * 2)), 'fade', A.look); } else E.draw(A, null, 0, null, A.look); return true;
  }

  /* ---------- keeping up: measure, and give up picture size before smoothness ---------- */
  const pace = { sum: 0, n: 0, cap: 1, rest: 0, late: 0, fixed: false }, sized = (k, rest) => { E.scale = k; pace.sum = pace.n = 0; pace.rest = rest; E.size(); };
  function keepUp(gap) {
    if (pace.fixed || document.hidden) return; pace.late = Math.max(0, pace.late + (gap > .14 ? 1 : -2));
    if (pace.late >= 3 && E.scale > .36) { pace.cap = E.scale; pace.late = 0; sized(Math.max(.34, E.scale * .55), 0); return; }              // far behind: don't wait for an average
    if (pace.late > 32) { flat(); return; }                                                                                              // four seconds behind at the smallest size: stills serve this machine better
    if (gap > .25) return; pace.rest -= gap; pace.sum += gap; if (++pace.n < 40) return; const mean = pace.sum / pace.n; pace.sum = pace.n = 0; if (pace.rest > 0) return;
    if (mean > 1 / 40 && E.scale > .36) { pace.cap = E.scale; sized(Math.max(.34, E.scale * (mean > 1 / 22 ? .66 : .82)), .8); } else if (mean < 1 / 56 && E.scale < 1 && E.scale * 1.18 < pace.cap * .99) sized(Math.min(1, E.scale * 1.18), 3);
  }
  /* no film: the same words over stills, from wherever the visitor is */
  function flat() { const b = Show.now; settle(); stop(); Show.on = false; root.classList.remove('film', 'opening', 'loose', 'past'); root.classList.add('nofilm'); arrive(); Show.beats.forEach(q => { q.node.inert = false; q.node.style.opacity = ''; }); dispatchEvent(new Event('nofilm')); if (b && b.act.id !== 'top') b.node.scrollIntoView(); }
  function tick(ms) {
    if (!running) return; const gap = clamp((ms - last) / 1000, .004, 1), dt = Math.min(gap, 1 / 20); last = ms; Show.gap = gap; if (!Show.paused) { E.time += dt; const drew = play(dt); if (drew) { keepUp(gap); if (Show.on && !root.classList.contains('film')) { root.classList.add('film'); dispatchEvent(new Event('film')); } } } requestAnimationFrame(tick);
  }
  const start = () => { if (running || document.hidden || !Show.on) return; running = true; last = performance.now(); requestAnimationFrame(tick); }, stop = () => { running = false; };
  document.addEventListener('visibilitychange', () => document.hidden ? stop() : start());
  /* for checks: advance the film by hand */
  Show.step = (n, dt = 1 / 60) => { Show.gap = dt; for (let i = 0; i < n; i++) { E.time += dt; if (i < n - 1) { const d = E.draw; E.draw = () => {}; play(dt); E.draw = d; } else play(dt); } E.gl.getContext().finish(); };

  /* ---------- getting around ---------- */
  Show.to = (id, smoothly) => { const b = Show.beats.find(q => q.id === id) || (Show.acts.find(a => a.id === id) || {}).beats?.[0]; if (!b) return false; Show.aim = { beat: b, until: performance.now() + 2500 }; const inner = b.act.id === 'top' ? 0 : b.act.id === 'contact' ? 1.35 : b.index === 0 ? .30 : .5; const y = b.from + inner * vh; scrollTo({ top: y, behavior: smoothly && Math.abs(y - scrollY) < vh * 2.4 && !E.reduced ? 'smooth' : 'instant' }); b.node.setAttribute('tabindex', '-1'); setTimeout(() => b.node.focus({ preventScroll: true }), 60); return true; };
  function marks(beat) { document.querySelectorAll('.ticks a').forEach(a => { const on = a.hash === '#' + beat.id; if (on) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); }); }

  /* ---------- hands on the picture ---------- */
  const film = E.canvas; let sweepX = null;
  addEventListener('pointerdown', e => {
    if (!Show.on || !Show.now || e.button) return; const t = e.target, bare = t === film || t.closest('.hello h1,.hello .bio'), act = Show.now.act.id; if (!bare) return;
    if (act === 'top') { const L = scenes.laptop, M = scenes.melt; if (L.state === 'closed') { open(); return; } if (L.state === 'opening' || E.reduced) return; if (!M.awake) { ready('melt').wake(); M.returning = false; M.dropped = true; } M.returning = false; loose = 0; const b = M.grab(e.clientX, e.clientY); if (b) dispatchEvent(new CustomEvent('sound', { detail: 'tap' })); return; }
    sweepX = { x: e.clientX, y: e.clientY, moved: false }; if (!cut.on) hook(Show.now, 'down', e);
  });
  addEventListener('pointermove', e => { if (!Show.on || !Show.now) return; if (sweepX) { if (Math.hypot(e.clientX - sweepX.x, e.clientY - sweepX.y) > 6) sweepX.moved = true; if (!cut.on) hook(Show.now, 'drag', e, e.clientX - sweepX.x); } if (e.target === film && !cut.on) hook(Show.now, 'move', e); }, { passive: true });
  addEventListener('pointerup', e => { if (sweepX) { if (!cut.on) { if (!sweepX.moved && Show.now) hook(Show.now, 'click', e); hook(Show.now, 'up', e); } sweepX = null; } }); addEventListener('pointercancel', () => { sweepX = null; });

  for (const t of ['wheel', 'touchstart', 'pointerdown']) addEventListener(t, () => { Show.aim = null; }, { passive: true });      // where the page keys were heading, until a hand takes over

  /* ---------- begin ---------- */
  Show.boot = async () => {
    measure(); addEventListener('resize', () => { const w = innerWidth, h = innerHeight; if (Show.w === w && Math.abs(Show.h - h) < 140 && E.pointer.touch) return; Show.w = w; Show.h = h; window.SMALL = w < 620 || h < 480; if (Show.on) { scenes.melt.awake && scenes.melt.rest(); E.size(); built = null; } measure(); }); Show.w = innerWidth; Show.h = innerHeight; new ResizeObserver(measure).observe(document.querySelector('main'));
    await Promise.race([Promise.all(['600 60px "Mona Wide"', '700 60px "Mona Wide"', '450 20px "Mona Sans"', '500 20px "Geist Mono"'].map(f => document.fonts.load(f))), new Promise(r => setTimeout(r, 2500))]);
    const how = new URLSearchParams(location.search); if (how.has('flat') || !E.start()) { flat(); return; }
    if (how.has('scale')) { sized(+how.get('scale') || 1, 0); pace.fixed = true; } film.addEventListener('webglcontextlost', e => { e.preventDefault(); if (Show.on) flat(); });
    Show.on = true; ready('laptop'); if (scrollY > innerHeight * .4) { scenes.laptop.jump(); arrive(); } start(); prepare();
  };
})();
