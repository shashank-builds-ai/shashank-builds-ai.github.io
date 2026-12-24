/* kit.js: small helpers shared by every scene. No framework. */
(function () {
  'use strict';
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, k) => a + (b - a) * k;
  const smooth = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  /* the one curve from here to there, for a page that turns and a link that scrolls: it gathers speed as gently as it loses it */
  const ease = t => t * t * t * (10 - 15 * t + 6 * t * t);
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = id => document.getElementById(id);

  /* el('p', {class: 'x', onclick}, 'text', child): strings are always text, never markup */
  function el(tag, props, ...children) {
    const svg = /^(svg|g|path|rect|line|circle|text|tspan|polygon|defs|clipPath)$/.test(tag);
    const node = svg ? document.createElementNS('http://www.w3.org/2000/svg', tag) : document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k.startsWith('on')) { node.addEventListener(k.slice(2), v); if (svg && k === 'onclick') node.setAttribute('role', 'button'); }
      else if (k === 'text') node.textContent = v;
      else node.setAttribute(k, v === true ? '' : v);
    }
    node.append(...children.flat(Infinity).filter(c => c !== null && c !== undefined && c !== false));
    return node;
  }

  /* one animation loop for the whole page; scenes sleep while they are off screen */
  const scenes = new Set(); let last = 0, running = false;
  function tick(now) {
    const dt = Math.min(.05, (now - last) / 1000 || .016); last = now; let awake = false;
    for (const s of scenes) if (s.visible && (!reduced || s.dirty)) { s.dirty = false; s.time += dt; s.draw(s, dt); awake = true; }
    running = awake; if (awake) requestAnimationFrame(tick);
  }
  const wake = () => { if (!running) { running = true; last = performance.now(); requestAnimationFrame(tick); } };

  /* canvas(node, draw): crisp at any density, resized for you, paused when hidden */
  function canvas(node, draw, onresize) {
    const s = { node, ctx: node.getContext('2d'), w: 0, h: 0, time: 0, visible: false, dirty: true, draw, kick() { s.dirty = true; wake(); } };
    const fit = () => {
      const w = node.clientWidth, h = node.clientHeight; if (!w || !h) return;
      const r = Math.min(4, devicePixelRatio || 1); node.width = Math.round(w * r); node.height = Math.round(h * r);
      s.ctx.setTransform(r, 0, 0, r, 0, 0); s.w = w; s.h = h; if (onresize) onresize(s); s.dirty = true; s.draw(s, 0); wake();
    };
    s.sizer = new ResizeObserver(fit); s.sizer.observe(node);
    s.watcher = new IntersectionObserver(([e]) => { s.visible = e.isIntersecting; if (s.visible) { s.dirty = true; wake(); } }, { rootMargin: '80px' });
    s.watcher.observe(node);
    s.drop = () => { s.sizer.disconnect(); s.watcher.disconnect(); s.visible = false; scenes.delete(s); };
    scenes.add(s); return s;
  }

  /* run a scene's clock forward without waiting: used to check frames and by reduced motion */
  function advance(id, seconds) { for (const s of scenes) if (s.node.id === id) for (let t = 0; t < seconds; t += 1 / 60) { s.time += 1 / 60; s.draw(s, 1 / 60); } }

  const cssVar = (node, name) => getComputedStyle(node).getPropertyValue(name).trim();
  const font = (size, weight) => `${weight || 560} ${size}px "Mona Sans", system-ui, sans-serif`;
  const pill = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); };

  /* the five status lights, for anything drawn on a canvas */
  const LIGHT = { ink: '#f4f6f7', soft: '#a9b1b6', line: '#2b3135', bg: '#04060a', panel: '#12171a', go: '#6ef0ae', info: '#8cc8ff', wait: '#ffc46b', stop: '#ff7466' };
  const fade = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; };

  /* a small label on a canvas */
  function tag(c, text, x, y, o) {
    o = Object.assign({ bg: LIGHT.panel, ink: LIGHT.ink, size: 14, align: 'left', pad: 9 }, o); c.save(); c.font = font(o.size, o.weight || 560);
    const w = c.measureText(text).width + o.pad * 2, h = o.size * 1.8, left = o.align === 'center' ? x - w / 2 : o.align === 'right' ? x - w : x;
    if (o.bg) { c.fillStyle = o.bg; pill(c, left, y - h / 2, w, h, 5); c.fill(); } c.fillStyle = o.ink; c.textBaseline = 'middle'; c.textAlign = 'left'; c.fillText(text, left + o.pad, y + o.size * .06); c.restore(); return { x: left, w, h };
  }

  /* a point of light, and a streak of it along a path */
  function glow(c, x, y, size, colour, a) { c.fillStyle = fade(colour, (a ?? 1) * .16); c.beginPath(); c.arc(x, y, size * 3.2, 0, 7); c.fill(); c.fillStyle = fade(colour, (a ?? 1) * .42); c.beginPath(); c.arc(x, y, size * 1.7, 0, 7); c.fill(); c.fillStyle = fade(colour, a ?? 1); c.beginPath(); c.arc(x, y, size, 0, 7); c.fill(); }
  function streak(c, at, u, length, size, colour, a) { const n = 11; for (let i = n; i > 0; i--) { const p = at(u - length * i / n); if (!p) continue; const k = 1 - i / (n + 1); c.fillStyle = fade(colour, k * k * .8 * (a ?? 1)); c.beginPath(); c.arc(p[0], p[1], size * (.35 + .6 * k), 0, 7); c.fill(); } const p = at(u); if (p) glow(c, p[0], p[1], size, colour, a); }

  async function copy(text, button) {
    const before = button.textContent;
    try { await navigator.clipboard.writeText(text); button.textContent = 'Copied'; }
    catch (e) { button.textContent = 'Select the address to copy it'; }
    setTimeout(() => { button.textContent = before; }, 2200);
  }

  /* a link to one of my repositories opens its dashboard here; the code is one click further */
  const cite = (href, title) => { const p = SITE.projects.find(q => q.url === href); return el('a', { href: p ? `#sys-${p.repo}` : href }, title); };

  window.Kit = { cite, advance, clamp, lerp, smooth, ease, reduced, $, el, canvas, cssVar, font, pill, tag, glow, streak, fade, LIGHT, copy, wait: ms => new Promise(r => setTimeout(r, reduced ? Math.min(ms, 60) : ms)) };
})();
