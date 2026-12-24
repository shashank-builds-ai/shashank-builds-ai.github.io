/* glide.js: scrolling that starts gently and stops gently.
 *
 * A mouse wheel moves a page in steps. Here the wheel only says where to go, and the page follows on a spring that never
 * bounces, so each step runs into the next. A link moves the page along one curve, slow at both ends. Touch screens glide by
 * themselves, so fingers stay with the browser, and so do the keyboard, the scroll bar and everything that scrolls inside the page.
 */
(function () {
  'use strict';
  const { clamp, ease, reduced } = Kit, root = document.documentElement;
  const FOLLOW = 13, PAUSE = 200;                                              // how firmly the page follows the wheel (it has caught up after half a second), and the pause, in ms, that ends one turn of the wheel
  let on = false, y = 0, v = 0, goal = 0, wrote = 0, last = 0, move = null, box, seen = -1e9, asked = false;
  const Glide = window.Glide = { held: null, stop, to, jump, step, get on() { return on; }, get y() { return on ? y : scrollY; }, get goal() { return on ? goal : scrollY; } };
  const end = () => Math.max(0, root.scrollHeight - innerHeight);

  function begin() { if (!on) { on = true; y = goal = wrote = scrollY; v = last = 0; } if (!asked) { asked = true; requestAnimationFrame(frame); } }
  function stop() { on = false; move = null; v = 0; }
  function jump(place) { stop(); scrollTo({ top: place, behavior: 'instant' }); }
  function frame(ms) { asked = false; step(ms); if (on) begin(); }
  /* one frame, for whoever asks first: the film asks before it draws, so the words and the picture never part */
  function step(ms) {
    if (!on || ms === last) return; const dt = last ? clamp((ms - last) / 1000, 0, .1) : 1 / 60; last = ms;
    if (Math.abs(scrollY - wrote) > 1.5) { stop(); return; }                   // a key, the scroll bar or a jump has moved the page: that wins
    let there;
    if (move) { const was = y, t = move.t = Math.min(1, move.t + dt / move.long); y = move.from + (goal - move.from) * ease(t) + move.push * (t - t * t * t * (6 - 8 * t + 3 * t * t)); if (dt) v = (y - was) / dt; there = t === 1; }
    else { const d = y - goal, n = (v + FOLLOW * d) * dt, k = Math.exp(-FOLLOW * dt); y = goal + (d + n) * k; v = (v - FOLLOW * n) * k; there = Math.abs(y - goal) < .5 && Math.abs(v) < 12; }
    if (there) y = goal; scrollTo({ top: y, behavior: 'instant' }); wrote = scrollY; if (there) stop();
  }

  /* to a place, or to an element: its middle to the middle of the screen, or its top to the top. If the page is already moving, it carries on from that speed */
  function to(place, top) {
    if (typeof place !== 'number') { const r = place.getBoundingClientRect(); place = scrollY + r.top - (top ? 0 : (innerHeight - r.height) / 2); } place = clamp(place, 0, end());
    if (reduced) { jump(place); return; } if (Math.abs(place - Glide.y) < 1) return;
    begin(); goal = place; const long = clamp(.5 + .35 * Math.abs(goal - y) / innerHeight, .6, 1.5); move = { t: 0, long, from: y, push: v * long };
  }
  if (reduced) return;

  /* a list, a table or a text box under the pointer that has room to scroll */
  function inside(n, by) {
    for (; n && n !== root && n !== document.body; n = n.parentElement) {
      const room = n.scrollHeight - n.clientHeight; if (room < 8) continue; const s = getComputedStyle(n); if (!/auto|scroll/.test(s.overflowY)) continue;
      if ((by > 0 ? room - n.scrollTop : n.scrollTop) > 1 || s.overscrollBehaviorY !== 'auto') return n;
    }
    return null;
  }
  addEventListener('wheel', e => {
    let by = e.deltaY; if (e.deltaMode) by *= e.deltaMode === 1 ? 36 : innerHeight * .9;                     // Firefox may count in lines or in pages
    if (e.timeStamp - seen > PAUSE) box = undefined; seen = e.timeStamp;
    if (!by || !e.cancelable || e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || Math.abs(e.deltaX) > Math.abs(by)) return;      // zooming, sideways, or already on its way
    if (box === undefined) box = inside(e.target, by);                         // whoever has the wheel first keeps it until it rests: a table that comes by does not catch the page
    if (box || root.style.overflow === 'hidden' || window.visualViewport && visualViewport.scale > 1.01) return;
    e.preventDefault(); if (Glide.held && Glide.held(by)) return;
    begin(); if (move || (goal - y) * by < 0) { move = null; goal = y; } goal = clamp(goal + by, 0, end());                                              // turning round takes effect at once
  }, { passive: false });
  addEventListener('touchstart', stop, { passive: true }); addEventListener('resize', () => { if (!move) stop(); });      // a phone changes height while a link is on its way
  addEventListener('keydown', e => { if (on && !move && /^(Arrow(Up|Down)|Page(Up|Down)|Home|End| )$/.test(e.key)) stop(); }, { capture: true });
})();
