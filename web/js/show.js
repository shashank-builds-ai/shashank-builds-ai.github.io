/* show.js: the page is a film, and the scroll bar is its timeline.
 *
 * Each .act is pinned while its beats play. A beat names the 3D scene behind it. This file works out which beat
 * you are in, turns from one page to the next, builds what is coming before you get there, and lowers the
 * picture's resolution (never the page's text) when a machine cannot keep up.
 */
(function () {
  'use strict';
  const { $, el, clamp, lerp, smooth, ease } = Kit, E = window.Engine, root = document.documentElement, scenes = E.scenes;
  const Show = window.Show = { on: false, beats: [], acts: [], now: null, hooks: {}, paused: false };
  const EDGE = .26;                                                          // half a fade, in screens of scrolling
  let vh = 1, last = 0, running = false, opened = false, stage = null, hidden = false, flow = 1, drift = 0, rests = false, late = 0, shown = null, met = false, leap = null;

  /* ---------- the timeline ---------- */
  document.querySelectorAll('.act').forEach(node => {
    const act = { id: node.id, node, stick: node.querySelector('.stick'), beats: [] };
    node.querySelectorAll('.beat').forEach(b => { const beat = { id: b.id, node: b, act, scene: b.dataset.scene, long: +b.dataset.long || 1.5, index: act.beats.length, seen: -1, job: b.matches('.work,.opening') && node.id !== 'about', bar: b.querySelector('.bars .now') }; act.beats.push(beat); Show.beats.push(beat); });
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
  Show.locate = () => locate(Glide.y); Show.measure = measure;

  /* ---------- scenes: built when needed, and in quiet moments before that ---------- */
  const order = [...new Set(['chip', ...Show.beats.map(b => b.scene)])].filter(n => scenes[n]);
  const first = () => { const C = ready('chip'); C.front(); return C; };                                             // the chip as the first page shows it; the last page uses it too
  const ready = name => { const S = scenes[name]; if (!S.ready) { S.build(); S.used = performance.now(); } return S; };
  const quiet = window.requestIdleCallback ? f => requestIdleCallback(f, { timeout: 1500 }) : f => setTimeout(f, 180);
  const soon = name => { const i = Math.max(0, Show.beats.indexOf(Show.now)); return Show.beats.slice(i, i + 3).some(b => b.scene === name); };
  async function prepare() {
    for (const name of order) {
      await new Promise(quiet); while (Show.paused || document.hidden || cut.on || leap || scenes.chip.state === 'opening' || Show.speed > 2.5 || Glide.on && !soon(name)) await new Promise(r => setTimeout(r, 160));      // building takes a moment, and a moment is a stumble while the page glides
      if (window.SMALL && Show.beats.findIndex(b => b.scene === name) > Show.beats.indexOf(Show.now) + 4) { await new Promise(r => { const wait = () => Show.beats.findIndex(b => b.scene === name) > Show.beats.indexOf(Show.now) + 4 ? setTimeout(wait, 500) : r(); wait(); }); }
      const S = ready(name); if (!S.live) { if (S.update && name !== 'chip') S.update(0, E.time); await E.warm(S); }
    }
  }
  /* on a phone, scenes a long way off give their memory back */
  function tidy() { if (!window.SMALL) return; const i = Show.beats.indexOf(Show.now), near = new Set(['chip', cut.on ? cut.to.scene : '']); for (let k = i - 2; k <= i + 3; k++) if (Show.beats[k]) near.add(Show.beats[k].scene); order.forEach(n => { if (scenes[n].live && !near.has(n)) E.sleep(scenes[n]); }); }

  /* ---------- the opening: click, the lid comes off the chip, and there is a name in the silicon ---------- */
  const open = () => { if (scenes.chip.state !== 'closed') return; if (E.reduced) { scenes.chip.jump(); arrive(); return; } scenes.chip.open(); root.classList.add('opening'); dispatchEvent(new CustomEvent('sound', { detail: 'open' })); };
  const arrive = () => { if (opened) return; opened = true; rest = performance.now() + 700; root.classList.add('opening', 'opened'); };
  Show.open = open; Object.defineProperty(Show, 'opened', { get: () => opened }); let hand = -1e4, rest = 0; for (const t of ['wheel', 'touchmove', 'keydown']) addEventListener(t, () => { hand = performance.now(); }, { passive: true, capture: true });
  /* a link, or the browser, can take someone further in without the opening */
  Show.begin = () => { if (opened) return; scenes.chip.ready && scenes.chip.jump(); arrive(); rest = 0; };
  /* scrolling opens the chip too, and the page waits for it: nobody should scroll past the name before seeing it */
  function hold(y) {
    if (!Show.on || y < 1) return y; const now = performance.now(), at = scenes.chip.state; if (opened ? now > rest : at === 'open' || at === 'closed' && now - hand > 1500) { if (!opened) Show.begin(); return y; }
    open(); if (E.reduced) return y; Glide.jump(0); return 0;
  }
  Glide.held = by => { if (!Show.on || opened && performance.now() > rest) return false; if (by > 0) open(); return true; };      // a wheel opens it without moving the page at all
  function intro(dt) {
    const C = first(); C.onarrive = arrive; if (C.state === 'open' && opened && !met && performance.now() > rest + 1300) { const S = scenes[Show.beats[1].scene]; if (S.live && !E.skip) { met = true; E.meet(S); } }
    C.update(C.state === 'opening' ? Math.min(Show.gap || dt, .2) : dt, E.time); E.draw(C, null, 0, C.look);
  }

  /* ---------- the words of each beat ---------- */
  function captions(y) {
    for (const b of Show.beats) {
      if (b.act.id === 'top') continue; let a = 1, z = 1;
      if (b.job) a = +(cut.on ? b === cut.to || b === cut.from : b === stage);
      else {
        const first = b.index === 0, final = b.index === b.act.beats.length - 1, joined = b.act.joined || !final;
        a = b.act.id === 'contact' ? smooth(b.from + vh * .98, b.from + vh * 1.12, y) : first ? +(y > b.act.top - vh) : smooth(b.from + vh * .06, b.from + vh * (EDGE + .06), y); z = joined ? 1 - smooth(b.to - vh * (EDGE + .06), b.to - vh * .05, y) : 1;
      }
      const o = Math.min(a, z); if (Math.abs(o - b.seen) < .002) continue; b.seen = o; const s = b.node.style; s.opacity = o.toFixed(3); s.setProperty('--shift', b.job && a === 1 ? '0px' : `${((1 - a) * 34 - (1 - z) * 34).toFixed(1)}px`); const on = o > .02; if (on !== b.node.classList.contains('on')) { b.node.classList.toggle('on', on); b.node.inert = !on; }
    }
  }

  /* ---------- from one page to the next ----------
   * Crossing the line between two pages turns one, however fast you scroll. The next page slides up over the last, which
   * drops back and dims; scroll the other way and it slides off again. While they move, both are pictures: the last frame of
   * one and the first of the other. Moving two pictures costs next to nothing, so it stays smooth, and two pages can share a
   * scene. Once the new page has landed, its scene starts to move, gently, from that same picture. The slide eases in and out:
   * it gathers speed for half a second and loses it for the other half. Turning back half-way slows it down first, so there is no
   * jolt, and a slow frame makes the turn a little longer, never jumpy.
   */
  const TURN = 1, HURRY = 2.2, DROP = .26, DIM = .62, BEND = 26;           // seconds for one page; how much quicker when you are already further on; how far the lower page drops, dims, and how round the upper one's corners are
  const cut = Show.cut = { on: false, from: null, to: null, way: 1, x: 0, t: 0, v: 1, across: false, kept: null, soft: 0, drawn: false };
  const pages = b => !!b && (b.job || b.act.id === 'top'), scene = b => b.act.id === 'top' ? first() : ready(b.scene), snap = v => Math.round(v * E.ratio) / E.ratio;
  const enter = b => { if (stage === b) return; if (stage) hook(stage, 'leave'); stage = b; lit(); hook(b, 'enter'); const S = b.job && scenes[b.scene]; if (S && S.ready && S.still) S.still(); };
  const lit = () => Show.acts.forEach(a => a.node.classList.toggle('now', a === stage.act || cut.on && a === cut.from.act));      // only the act on show has its marks at the edge
  function change(from, to) {
    if (cut.kept !== from) E.keep(scene(from)); const ahead = Show.beats.indexOf(to) > Show.beats.indexOf(from); Object.assign(cut, { on: true, from, to, way: ahead ? 1 : -1, x: 0, t: 0, v: 1, across: from.act !== to.act, kept: from, soft: 0, drawn: false }); scene(to); enter(to); captions(Glide.y);
  }
  /* the words lie on their page: they move by the same pixels as the picture under them */
  const layer = b => cut.across ? b.act.stick : b.node, flatten = n => { n.style.transform = n.style.clipPath = n.style.opacity = ''; n.lift = 0; };
  function put(b, y, seen, light) { const n = layer(b), off = cut.across ? n.getBoundingClientRect().top - (n.lift || 0) : 0; n.lift = y - off; n.style.transform = `translate3d(0,${n.lift}px,0)`; n.style.clipPath = seen === null ? '' : `inset(0 0 ${Math.max(0, n.clientHeight - seen)}px 0)`; n.style.opacity = light; }
  function settle(home = Show.now === cut.from) {
    if (!cut.on) return; const { from, to } = cut; for (const b of [from, to]) { flatten(layer(b)); b.seen = -1; } cut.on = false; cut.kept = home ? from : null; cut.soft = home && from.job ? .3 : 0;
    if (home) enter(from); lit(); captions(Glide.y); tidy(); if (Show.aim && Show.aim.beat === stage) stage.node.focus({ preventScroll: true });
  }
  function turn(dt) {
    const at = Show.beats.indexOf(Show.now), left = Show.beats.indexOf(cut.from), home = cut.way > 0 ? at <= left : at >= left, step = Math.min(Show.gap || dt, 1 / 30);      // home: you have turned round, so the page goes back
    cut.v = lerp(cut.v, (home ? -1 : 1) * (Show.now === (home ? cut.from : cut.to) ? 1 : HURRY), 1 - Math.exp(-step * 11)); cut.t += cut.v * step / TURN; cut.x = ease(clamp(cut.t)); if (home ? cut.t <= 0 : cut.t >= 1) { settle(home); return false; }
    const S = scene(cut.to), ahead = cut.way > 0, x = ahead ? cut.x : 1 - cut.x, edge = snap((1 - x) * E.H), drop = snap(DROP * x * E.H), light = 1 - DIM * x, [high, low] = ahead ? [cut.to, cut.from] : [cut.from, cut.to];      // x: how much of the lower page is covered
    if (!cut.drawn) { hook(stage, 'frame', clamp((Glide.y - stage.from) / (stage.to - stage.from)), dt); S.update(dt, E.time); E.draw(S, null, 0, S.look, 'next'); cut.drawn = !E.skip; }
    E.sheets(ahead ? 'next' : 'left', ahead ? 'left' : 'next', edge * E.ratio, drop * E.ratio, light, BEND * E.ratio * smooth(0, .16, x) * (1 - smooth(.8, .99, x)), smooth(0, .12, x) * (1 - smooth(.9, 1, x)));
    put(low, -drop, edge + drop, light); put(high, edge, null, 1); return true;
  }

  /* ---------- a frame ---------- */
  /* the scenes' clock. It stands still while a page turns. So that nothing freezes with a jerk, it runs down just before the scroll reaches the line, and picks up again over half a second once the page has landed */
  const leaving = () => { const b = Show.now, way = Math.sign(drift), next = b && Show.beats[Show.beats.indexOf(b) + way]; if (!way || !next || !pages(b) || !pages(next)) return false; const line = way > 0 ? b.to : b.from; return Math.abs(line - Show.y) < Math.abs(drift) * vh * .2 && (!Glide.on || (Glide.goal - line) * way > -1); };
  const pass = dt => { flow = cut.on ? 0 : clamp(flow + (rests || leaving() ? -dt / .16 : dt / .5)); dt *= smooth(0, 1, flow); E.time += dt; E.follow(dt); return dt; };
  const hook = (b, name, ...a) => { const h = Show.hooks[b.id]; if (h && h[name]) h[name](...a); };
  function play(dt) {
    const y = opened && performance.now() > rest ? Glide.y : hold(scrollY), { beat, p, at, covered } = locate(y), by = (y - (Show.y ?? y)) / vh; drift = Math.abs(by) > .6 ? 0 : lerp(drift, by / Math.max(Show.gap || dt, .004), .3); Show.speed = Math.abs(drift); Show.y = y;      // drift: how fast the page is moving, in screens a second. A jump is no movement
    if (beat !== Show.now) { Show.now = beat; marks(beat); tidy(); dispatchEvent(new CustomEvent('beat', { detail: beat })); }
    const turns = !covered && !hidden && !E.reduced && pages(stage) && pages(beat); hidden = covered || !beat.act.joined && y > beat.act.end + vh * .02;      // hidden: another part of the site has begun to come over the film
    if (cut.on && !(turns && pages(cut.from) && pages(cut.to))) settle(); if (!cut.on && stage !== beat) { if (turns) change(stage, beat); else enter(beat); }
    captions(y); if (beat.bar) beat.bar.style.setProperty('--p', p.toFixed(3)); root.classList.toggle('past', beat.act.id !== 'top' && !(cut.on && cut.from.act.id === 'top')); if (covered) { rests = false; return false; }
    if (cut.on) { if (!turn(dt) && stage !== beat) { change(stage, beat); turn(0); } if (cut.on) return true; }
    // an ordinary section slides over the film, or off it. On a machine that is busy enough with one of the two, the film holds its picture until the page is still
    rests = (!beat.act.joined && y > beat.act.end || y < beat.act.top) && (Glide.on || Math.abs(drift) > .03) && (rests || late > 1 / 48); if (rests && flow === 0 && shown === beat) return 'still'; shown = beat;
    if (beat.act.id === 'top') { hook(beat, 'frame', p, dt); intro(dt); return true; }
    if (!opened) Show.begin(); hook(beat, 'frame', p, dt);
    if (beat.act.id === 'contact') { const C = ready('chip'); C.shut(E.reduced ? +(at > .5) : clamp((at - .12) / 1.0)); C.update(dt, E.time); const edge = clamp((at + EDGE) / (EDGE * 2)); if (edge < 1) { const Q = ready('cube'); Q.update(dt, E.time); E.draw(Q, C, edge, Q.look); } else E.draw(C, null, 0, C.look); return true; }
    // the last of the cube fades into the chip, still open
    const A = ready(beat.scene), next = Show.beats[Show.beats.indexOf(beat) + 1]; A.update(dt, E.time);
    if (next && next.act.id === 'contact' && y > beat.to - EDGE * vh) { const C = ready('chip'); C.shut(0); C.update(dt, E.time); E.draw(A, C, clamp((at - beat.long + EDGE) / (EDGE * 2)), A.look); return true; }
    if (cut.soft > 0) { cut.soft -= Show.gap || dt; E.draw(A, null, 0, A.look, 'next'); E.wake(1 - clamp(cut.soft / .3)); return true; }      // turned back: the picture that was kept comes to life again
    cut.kept = null; E.draw(A, null, 0, A.look); return true;
  }

  /* ---------- keeping up: measure, and give up picture size before smoothness ---------- */
  const pace = { sum: 0, n: 0, cap: 1, rest: 0, late: 0, fixed: false }, sized = (k, rest) => { E.scale = k; pace.sum = pace.n = 0; pace.rest = rest; E.size(); cut.kept = shown = null; };
  function keepUp(gap) {
    if (pace.fixed || document.hidden || cut.on || cut.soft > 0) return; pace.late = Math.max(0, pace.late + (gap > .14 ? 1 : -2));
    if (pace.late >= 3 && E.scale > .36) { pace.cap = E.scale; pace.late = 0; sized(Math.max(.34, E.scale * .55), 0); return; }              // far behind: don't wait for an average
    if (pace.late > 32) { flat(); return; }                                                                                              // four seconds behind at the smallest size: stills serve this machine better
    if (gap > .25) return; pace.rest -= gap; pace.sum += gap; if (++pace.n < 40) return; const mean = pace.sum / pace.n; pace.sum = pace.n = 0; if (pace.rest > 0) return;
    if (mean > 1 / 40 && E.scale > .36) { pace.cap = E.scale; sized(Math.max(.34, E.scale * (mean > 1 / 22 ? .66 : .82)), .8); } else if (mean < 1 / 56 && E.scale < 1 && E.scale * 1.18 < pace.cap * .99) sized(Math.min(1, E.scale * 1.18), 3);
  }
  /* no film: the same words over stills, from wherever the visitor is */
  // the page without the film is much shorter, so the visitor is put back where they were, or where the link they followed points
  function flat() { const b = Show.now, named = document.getElementById(location.hash.slice(1)), solid = [...document.querySelectorAll('main>.solid')].find(n => { const r = n.getBoundingClientRect(); return r.top < innerHeight * .5 && r.bottom > innerHeight * .5; }), was = solid && solid.getBoundingClientRect().top; settle(); stop(); Show.on = false; root.classList.remove('film', 'opening', 'past'); root.classList.add('nofilm'); arrive(); Show.beats.forEach(q => { q.node.inert = false; q.node.style.opacity = ''; }); dispatchEvent(new Event('nofilm'));
    Glide.stop(); if (solid) scrollBy({ top: solid.getBoundingClientRect().top - was, behavior: 'instant' }); else if (b ? b.act.id !== 'top' : named) (b ? b.node : named).scrollIntoView({ behavior: 'instant' }); }
  function tick(ms) {
    if (!running) return; const gap = clamp((ms - last) / 1000, .004, 1), dt = Math.min(gap, 1 / 20); last = ms; Show.gap = gap; Glide.step(ms); if (!Show.paused && !leap) { const drew = play(pass(dt)); if (drew) { if (drew !== 'still') { late = lerp(late, gap, .06); keepUp(gap); } if (Show.on && !root.classList.contains('film')) { root.classList.add('film'); dispatchEvent(new Event('film')); } } } requestAnimationFrame(tick);
  }
  const start = () => { if (running || document.hidden || !Show.on) return; running = true; last = performance.now(); requestAnimationFrame(tick); }, stop = () => { running = false; };
  document.addEventListener('visibilitychange', () => document.hidden ? stop() : start());
  /* for checks: advance the film by hand */
  Show.step = (n, dt = 1 / 60) => { Show.gap = dt; for (let i = 0; i < n; i++) { E.skip = i < n - 1; play(pass(dt)); } E.skip = false; E.gl.getContext().finish(); };

  /* ---------- getting around ---------- */
  Show.to = (id, smoothly) => { const b = Show.beats.find(q => q.id === id) || (Show.acts.find(a => a.id === id) || {}).beats?.[0]; if (!b) return false; Show.begin(); Show.aim = { beat: b, until: performance.now() + 2500 }; const inner = b.act.id === 'top' ? 0 : b.act.id === 'contact' ? 1.35 : b.index === 0 ? .30 : .5; const y = b.from + inner * vh; const go = () => Glide.jump(y);
    if (!hidden && pages(stage) && pages(b)) go(); else if (smoothly && Math.abs(y - scrollY) < vh * 2.4 && !E.reduced) Glide.to(y); else Show.leap(go, y > scrollY);
    b.node.setAttribute('tabindex', '-1'); setTimeout(() => b.node.focus({ preventScroll: true }), 60); return true; };
  /* a jump to another part of the site turns a page as well: the browser holds a picture of the old view while the new one is drawn. The film rests until it has landed */
  Show.leap = (go, ahead) => {
    if (!document.startViewTransition || E.reduced || document.hidden) { go(); return; } root.dataset.leap = ahead ? 'on' : 'back';
    const t = leap = document.startViewTransition(() => { go(); if (Show.on && !Show.paused) { measure(); play(.001); } }); for (const q of [t.ready, t.updateCallbackDone]) q.catch(() => { /* another jump overtook this one */ }); t.finished.catch(() => {}).then(() => { if (leap === t) { leap = null; flow = 0; delete root.dataset.leap; } });
  };
  function marks(beat) { document.querySelectorAll('.ticks a').forEach(a => { const on = a.hash === '#' + beat.id; if (on) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); }); }

  /* ---------- hands on the picture ---------- */
  const film = E.canvas; let sweepX = null;
  addEventListener('pointerdown', e => {
    if (!Show.on || !Show.now || e.button) return; const t = e.target, bare = t === film || t.closest('.hello h1,.hello .bio'); if (!bare) return;
    if (Show.now.act.id === 'top') { open(); return; }
    sweepX = { x: e.clientX, y: e.clientY, moved: false }; if (!cut.on) hook(Show.now, 'down', e);
  });
  addEventListener('pointermove', e => { if (!Show.on || !Show.now) return; if (sweepX) { if (Math.hypot(e.clientX - sweepX.x, e.clientY - sweepX.y) > 6) sweepX.moved = true; if (!cut.on) hook(Show.now, 'drag', e, e.clientX - sweepX.x); } if (e.target === film && !cut.on) hook(Show.now, 'move', e); }, { passive: true });
  addEventListener('pointerup', e => { if (sweepX) { if (!cut.on) { if (!sweepX.moved && Show.now) hook(Show.now, 'click', e); hook(Show.now, 'up', e); } sweepX = null; } }); addEventListener('pointercancel', () => { sweepX = null; });

  for (const t of ['wheel', 'touchstart', 'pointerdown']) addEventListener(t, () => { Show.aim = null; }, { passive: true });      // where the page keys were heading, until a hand takes over

  /* ---------- begin ---------- */
  Show.boot = async () => {
    measure(); addEventListener('resize', () => { const w = innerWidth, h = innerHeight; if (Show.w === w && Math.abs(Show.h - h) < 140 && E.pointer.touch) return; Show.w = w; Show.h = h; window.SMALL = w < 620 || h < 480; if (Show.on) { settle(); E.size(); cut.kept = shown = null; cut.soft = 0; } measure(); }); Show.w = innerWidth; Show.h = innerHeight; new ResizeObserver(measure).observe(document.querySelector('main'));
    await Promise.race([Promise.all(['600 60px "Mona Wide"', '700 60px "Mona Wide"', '450 20px "Mona Sans"', '500 20px "Geist Mono"'].map(f => document.fonts.load(f))), new Promise(r => setTimeout(r, 2500))]);
    const how = new URLSearchParams(location.search); if (how.has('flat') || !E.start()) { flat(); return; }
    if (how.has('scale')) { sized(+how.get('scale') || 1, 0); pace.fixed = true; } film.addEventListener('webglcontextlost', e => { e.preventDefault(); if (Show.on) flat(); });
    Show.on = true; ready('chip'); if (scrollY > innerHeight * .2 || location.hash.length > 1) Show.begin(); E.ready(); start(); prepare();
  };
})();
