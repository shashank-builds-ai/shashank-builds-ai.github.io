/* lab.js: six projects that run their own Python in this tab. Each bench asks a package a question and draws the reply.
 * Until Python is up, the same drawings play a recorded reply and say so. projects.js mounts one when its window asks.
 */
(function () {
  'use strict';
  const { $, el, canvas, clamp, lerp, smooth, reduced, font, pill, tag, glow, streak, fade, LIGHT } = Kit, R = SITE.recordings;
  const BG = LIGHT.bg, INK = LIGHT.ink, HOT = LIGHT.wait, SOFT = LIGHT.soft, BAD = LIGHT.stop, GOOD = LIGHT.go, CARD = LIGHT.panel;
  const sign = (c, t, x, y, o) => tag(c, t, x, y, Object.assign({ size: 14 }, o));
  let scene = null, off = null;
  const stats = pairs => el('dl', { class: 'stats' }, pairs.map(([v, k]) => el('div', {}, el('dt', {}, String(v)), el('dd', {}, k))));
  const clear = s => { s.ctx.fillStyle = BG; s.ctx.fillRect(0, 0, s.w, s.h); };
  /* as many lines as asked for, broken at words, with an ellipsis if some of it still won't fit */
  const wrap = (c, text, width, lines, size, weight) => { c.font = font(size, weight); const out = ['']; for (const word of text.split(' ')) { const now = out[out.length - 1], next = now ? now + ' ' + word : word; if (c.measureText(next).width <= width || !now) out[out.length - 1] = next; else out.push(word); } const kept = out.slice(0, lines), cut = out.length > lines; kept.forEach((l, i) => { const last = cut && i === kept.length - 1; if (last || c.measureText(l).width > width) { while (l.length > 1 && c.measureText(l + '…').width > width) l = l.slice(0, -1); kept[i] = l.replace(/[ ,]+$/, '') + '…'; } }); return kept; };
  const label = (c, t, x, y, o) => { o = o || {}; c.font = font(o.size || 14, o.weight || 500); c.fillStyle = o.ink || INK; c.textAlign = o.align || 'left'; c.textBaseline = 'middle'; c.fillText(t, x, y); };
  const slider = (text, props, on) => { const o = el('output', {}), i = el('input', Object.assign({ type: 'range' }, props)); const show = () => { o.textContent = on(+i.value, false); }; i.addEventListener('input', () => { o.textContent = on(+i.value, true); }); const l = el('label', { class: 'dial', style: 'width:100%' }, text, i, o); l.show = show; l.input = i; return l; };

  const BENCH = {
    /* ---------- retrieval: two rankings merge like a zipper ---------- */
    rag: {
      about: 'Ask something about my work. Keyword search and vector search each rank the passages, then the two lanes merge by rank.',
      setup(b) {
        let run = R.asks[R.questions[0]], q = R.questions[0], t = 0; const input = el('input', { type: 'text', id: 'rag-q', 'aria-label': 'Question', value: q }), stat = el('div', {});
        const show = () => { const r = run.rankings, both = r.keyword.filter(k => r.vector.some(v => v.id === k.id)).length; stat.replaceChildren(stats([[both, 'passages found by both'], [run.checked.passed, 'quotes verified']]), el('p', { style: 'margin-top:12px;color:var(--ink)' }, run.answer.citations.length ? run.answer.citations[0].quote : 'Refused: nothing in the record covers the question.')); t = 0; b.kick(); };
        const go = async e => { if (e) e.preventDefault(); q = input.value; const res = await b.ask('ask', { question: q }, () => R.asks[q] || R.asks[R.questions[0]]); run = res; show(); };
        b.side(el('form', { onsubmit: go, style: 'display:flex;gap:8px' }, input, el('button', { type: 'submit', class: 'btn main small' }, 'Search')), stat); show();
        return (s, dt) => {
          clear(s); t += dt; const c = s.ctx, { w, h } = s, r = run.rankings, small = w < 560, top = 64, gap = Math.min(66, (h - top - 14) / 6), colW = small ? w * .30 : w * .27, x = [w * .03, w * .5 - colW / 2, w * .97 - colW], y = i => top + 26 + i * gap;
          [['Keyword', 0], ['Merged', 1], ['Vector', 2]].forEach(([n, k]) => sign(c, n, x[k] + colW / 2, 32, { bg: null, ink: k === 1 ? INK : SOFT, align: 'center' }));
          const k = reduced ? 1 : clamp(t / 1.5, 0, 1);
          r.merged.forEach((m, j) => [[r.keyword, 0], [r.vector, 2]].forEach(([list, side]) => { const i = list.findIndex(p => p.id === m.id); if (i < 0) return; const p = smooth(j * .08, j * .08 + .55, k), x0 = side ? x[2] - 4 : x[0] + colW + 4, x1 = side ? x[1] + colW + 4 : x[1] - 4, y0 = y(i), y1 = y(j); c.strokeStyle = j === 0 ? GOOD : SOFT; c.globalAlpha = j === 0 ? 1 : .5; c.lineWidth = j === 0 ? 2 : 1; c.beginPath(); c.moveTo(x0, y0); for (let u = 0; u <= p; u += .05) { const f = smooth(0, 1, u); c.lineTo(lerp(x0, x1, u), lerp(y0, y1, f)); } c.stroke(); c.globalAlpha = 1; }));
          const card = (p, X, Y, on) => { c.fillStyle = on ? '#10261b' : CARD; pill(c, X, Y - gap * .43, colW, gap * .86, 5); c.fill(); if (on) { c.strokeStyle = GOOD; c.lineWidth = 1; c.stroke(); } if (small) { const rows = wrap(c, p.heading, colW - 16, 2, 12, 560); rows.forEach((l, i) => label(c, l, X + 8, Y + (i - (rows.length - 1) / 2) * 14, { size: 12, weight: 560 })); } else { const name = p.title.split(',')[0], two = p.heading !== name; label(c, wrap(c, name, colW - 22, 1, 14, 560)[0], X + 11, Y - (two ? 8 : 0), { size: 14, weight: 560 }); if (two) label(c, wrap(c, p.heading, colW - 22, 1, 12.5, 440)[0], X + 11, Y + 10, { ink: SOFT, size: 12.5, weight: 440 }); } };
          r.keyword.forEach((p, i) => card(p, x[0], y(i))); r.vector.forEach((p, i) => card(p, x[2], y(i))); r.merged.forEach((p, i) => { c.globalAlpha = smooth(.25 + i * .08, .6 + i * .08, k); card(p, x[1], y(i), i === 0); c.globalAlpha = 1; });
        };
      }
    },

    /* ---------- gateway: providers are lanes with signals over them ---------- */
    gateway: {
      about: 'Requests keep coming. Take a provider down and the traffic moves to the next one. After two failures the breaker skips it entirely, then tries it again later.',
      setup(b) {
        const LANES = ['primary', 'backup', 'local'], cars = [], cap = t => t[0].toUpperCase() + t.slice(1); let st = R.gateway[0].result, down = new Set(), i = 0, timer = .4, busy = false, note = ''; const stat = el('div', {}), says = el('p', { 'aria-live': 'polite' });
        const buttons = LANES.map(l => el('button', { type: 'button', class: 'btn small', onclick: () => toggle(l) }, `Take ${l} down`)); const paint = () => buttons.forEach((x, k) => { x.textContent = down.has(LANES[k]) ? `Bring ${LANES[k]} back` : `Take ${LANES[k]} down`; });
        async function toggle(l) { if (!b.live) { try { await b.start(); } catch (e) { says.textContent = 'Python could not start, so this is the recorded run.'; return; } down = new Set(); await Py.call('gateway', { action: 'reset' }); } const open = down.has(l); open ? down.delete(l) : down.add(l); paint(); st = (await Py.call('gateway', { action: open ? 'open' : 'close', lane: l })).value; says.textContent = open ? `${cap(l)} is back. The breaker will test it with one request.` : `${cap(l)} is down.`; }
        b.side(el('div', { class: 'row' }, buttons), says, stat);
        const show = () => stat.replaceChildren(stats([[`${st.answered}/${st.n}`, 'requests answered'], [`$${st.spent.toFixed(3)}`, 'charged, once per answer']]));
        const launch = res => { st = res; if (res.attempts) cars.push({ tries: res.attempts, k: 0, u: 0, served: res.served }); show(); };
        async function next() {
          if (busy) return; busy = true;
          try { if (b.live) { launch((await Py.call('gateway', { action: 'send' })).value); } else { const f = R.gateway[i++ % R.gateway.length]; if (f.action === 'reset') { down.clear(); st = f.result; } else if (f.action === 'close') { down.add(f.lane); st = f.result; says.textContent = `${cap(f.lane)} goes down.`; } else if (f.action === 'open') { down.delete(f.lane); st = f.result; says.textContent = `${cap(f.lane)} is back.`; } else launch(f.result); paint(); } } catch (e) { /* keep the last picture */ } busy = false;
        }
        show(); says.textContent = 'All three providers are up.';
        return (s, dt) => {
          clear(s); const c = s.ctx, { w, h } = s, small = w < 560, y = k => h * (.24 + k * .27), gate = w * (small ? .20 : .17), sigX = w * (small ? .46 : .42);
          timer -= dt; if (timer <= 0) { timer = b.live ? .8 : .9; next(); }
          const lane = k => u => u < .25 ? [lerp(-30, gate, u / .25), h * .51] : u < .5 ? [lerp(gate, sigX, (u - .25) / .25), lerp(h * .51, y(k), smooth(0, 1, (u - .25) / .25))] : [lerp(sigX, w + 30, (u - .5) / .5), y(k)];
          LANES.forEach((l, k) => { const at = lane(k), dead = down.has(l), hue = dead ? BAD : INK; for (const [wide, alpha] of [[24, .035], [1, dead ? .5 : .26]]) { c.beginPath(); for (let u = 0; u <= 1.001; u += .02) { const q = at(u); u ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1]); } c.lineWidth = wide; c.strokeStyle = fade(hue, alpha); c.stroke(); } });
          LANES.forEach((l, k) => { const state = st.breakers[l], hue = state === 'closed' ? GOOD : state === 'open' ? BAD : HOT; c.fillStyle = fade(hue, .14); c.fillRect(sigX - 7, y(k) - 28, 14, 56); c.fillStyle = hue; c.fillRect(sigX - 1, y(k) - 28, 2, 56); label(c, down.has(l) ? `${cap(l)}, down` : cap(l), sigX + 16, y(k) - 21, { size: 15, weight: 560 }); if (!small) label(c, `breaker ${state.replace('_', ' ')}, health ${st.health[l].toFixed(2)}`, w - 16, y(k) - 21, { align: 'right', ink: SOFT, size: 13 }); });
          c.globalCompositeOperation = 'lighter';
          for (const q of cars) {
            const a = q.tries[q.k]; if (!a) { q.dead = true; continue; } const k = LANES.indexOf(a.provider), skip = a.outcome.startsWith('skipped'), bad = a.outcome === 'failure'; q.u += dt * (skip ? 3.4 : bad ? 1.5 : .62); if (skip && q.u > .45) { q.k++; q.u = .30; continue; } if (bad && q.u > .56) { q.k++; q.u = .30; q.hit = 1; continue; }
            if (q.u > 1) q.dead = true; streak(c, lane(k), q.u, .07, 3, bad && q.u > .5 ? BAD : q.u > .5 && q.served ? GOOD : INK, 1);
          }
          c.globalCompositeOperation = 'source-over';
          for (let k = cars.length - 1; k >= 0; k--) if (cars[k].dead) cars.splice(k, 1); label(c, 'Gateway', small ? 10 : gate - 40, h * .51 - 24, { size: 15, weight: 560 });
        };
      }
    },

    /* ---------- vector search: highway, main roads, side streets ---------- */
    hnsw: {
      about: 'Searching 420 vectors without looking at them all: take the highway, exit to the main roads, then check the side streets. Click the bottom layer to search anywhere.',
      setup(b) {
        const net = R.hnsw_build; let hit = R.hnsw_search[0], t = 0, ef = 16; const stat = el('div', {}), top = net.layers.length - 1, NAMES = ['Side streets', 'Main roads', 'Highway', 'Express'];
        const show = () => { stat.replaceChildren(stats([[hit.compared, `of ${hit.of} vectors compared`], [`${Math.round(hit.recall * hit.k)}/${hit.k}`, 'true nearest found']])); t = 0; b.kick(); };
        const near = (x, y) => R.hnsw_search.reduce((a, r) => Math.hypot(r.query[0] - x, r.query[1] - y) < Math.hypot(a.query[0] - x, a.query[1] - y) ? r : a);
        const search = async (x, y) => { hit = await b.ask('hnsw_search', { x, y, ef }, () => near(x, y)); show(); };
        const wide = slider('Search width', { min: 6, max: 60, step: 2, value: 16, id: 'hnsw-ef' }, (v, user) => { ef = v; if (user && b.live) search(...hit.query); return String(v); }); wide.show();
        b.side(wide, stat, el('div', { class: 'row' }, el('button', { type: 'button', class: 'btn small', onclick: () => search(.08 + Math.random() * .84, .1 + Math.random() * .8) }, 'Search somewhere else')));
        let P = null; const place = s => { const W = s.w * .84, D = s.h * .17, skew = s.w * .10; return (p, L) => [s.w * .5 + (p[0] - .5) * W * .92 + (.5 - p[1]) * skew, s.h * (.885 - L * (.725 / top)) + (p[1] - .5) * D]; };
        b.view.addEventListener('click', e => { if (!P) return; const r = b.view.getBoundingClientRect(), X = e.clientX - r.left, Y = e.clientY - r.top, o = P([.5, .5], 0), ex = P([1.5, .5], 0), ey = P([.5, 1.5], 0), a = ex[0] - o[0], c = ey[0] - o[0], d = ey[1] - o[1], v = (Y - o[1]) / d, u = (X - o[0] - c * v) / a; if (u > -.6 && u < .6 && v > -.62 && v < .62) search(clamp(u + .5, .02, .98), clamp(v + .5, .02, .98)); });
        show();
        return (s, dt) => {
          clear(s); t += dt; const c = s.ctx; P = place(s); const steps = hit.trace, done = reduced ? 9 : t / .55;
          for (let L = 0; L <= top; L++) {
            const q = [[0, 0], [1, 0], [1, 1], [0, 1]].map(p => P(p, L)); c.beginPath(); q.forEach((p, i) => i ? c.lineTo(...p) : c.moveTo(...p)); c.closePath(); c.fillStyle = 'rgba(244,246,247,.028)'; c.fill(); c.strokeStyle = 'rgba(244,246,247,.24)'; c.lineWidth = 1; c.stroke();
            c.strokeStyle = SOFT; c.globalAlpha = L ? .34 : .11; c.lineWidth = 1; c.beginPath(); for (const [i, j] of net.layers[L].edges) { const u = P(net.points[i], L), v = P(net.points[j], L); c.moveTo(...u); c.lineTo(...v); } c.stroke(); c.globalAlpha = 1;
            c.fillStyle = fade(LIGHT.info, .9); for (const i of net.layers[L].nodes) { const p = P(net.points[i], L); c.beginPath(); c.arc(p[0], p[1], 1.3 + L * .6, 0, 7); c.fill(); }
            label(c, `${NAMES[L]}, ${net.layers[L].nodes.length}`, q[0][0] - 2, q[0][1] - 13, { size: 13, ink: SOFT });
          }
          // the drive down: one layer at a time
          steps.forEach((st, k) => {
            const f = clamp(done - k, 0, 1); if (f <= 0) return; const L = st.layer; if (L > top) return;
            if (L === 0) { c.fillStyle = '#fff'; c.globalAlpha = .85; st.seen.slice(0, Math.ceil(st.seen.length * f)).forEach(i => { const p = P(net.points[i], 0); c.beginPath(); c.arc(p[0], p[1], 3, 0, 7); c.fill(); }); c.globalAlpha = 1; }
            const hop = st.hops.map(i => P(net.points[i], L)); c.strokeStyle = INK; c.lineWidth = 2; c.lineJoin = 'round'; c.beginPath(); const n = f * (hop.length - 1); hop.forEach((p, i) => { if (i === 0) c.moveTo(...p); else if (i <= n) c.lineTo(...p); else if (i - 1 < n) c.lineTo(lerp(hop[i - 1][0], p[0], n - i + 1), lerp(hop[i - 1][1], p[1], n - i + 1)); }); c.stroke();
            const last = hop[hop.length - 1]; if (f >= 1 && k < steps.length - 1) { const down = P(net.points[st.hops[st.hops.length - 1]], steps[k + 1].layer); c.setLineDash([6, 6]); c.lineWidth = 1.4; c.beginPath(); c.moveTo(...last); c.lineTo(...down); c.stroke(); c.setLineDash([]); } hop.forEach((p, i) => { if (i <= n) glow(c, p[0], p[1], 3, INK, 1); });
          });
          if (done > steps.length - .3) for (const i of hit.found) { const p = P(net.points[i], 0); glow(c, p[0], p[1], 3.4, GOOD, 1); }
          const q = P(hit.query, 0); c.strokeStyle = HOT; c.lineWidth = 1.6; c.beginPath(); c.moveTo(q[0] - 11, q[1]); c.lineTo(q[0] + 11, q[1]); c.moveTo(q[0], q[1] - 11); c.lineTo(q[0], q[1] + 11); c.stroke(); sign(c, 'Your query', clamp(q[0], 54, s.w - 54), q[1] + 28 > s.h - 14 ? q[1] - 28 : q[1] + 28, { size: 13, align: 'center', bg: null, ink: HOT });
        };
      }
    },

    /* ---------- dispatch: the same day, planned twice ---------- */
    dispatch: {
      about: 'Five technicians, 22 jobs, one day. First the usual way, sending whoever is nearest. Then the optimizer, which looks at the whole route.',
      setup(b) {
        let day = R.dispatch[0], mode = 1, k = 1, t = 0, n = 0; const stat = el('div', {}), COL = [LIGHT.wait, LIGHT.go, LIGHT.info, '#f7a8d0', LIGHT.ink];
        const names = ['Nearest technician', 'Optimizer'], btn = names.map((x, i) => el('button', { type: 'button', class: 'btn small', 'aria-pressed': 'false', onclick: () => { mode = i; t = 0; paint(); b.kick(); } }, x));
        const paint = () => { btn.forEach((x, i) => { x.classList.toggle('main', i === mode); x.setAttribute('aria-pressed', String(i === mode)); }); const p = mode ? day.after : day.before; stat.replaceChildren(stats([[`${p.on_time}%`, 'on time'], [p.late_min, 'minutes late in total'], [p.travel_min, 'minutes driving']])); };
        const fresh = el('button', { type: 'button', class: 'btn small', onclick: async () => { fresh.disabled = true; n++; const seed = 20 + Math.floor(Math.random() * 900); day = await b.ask('dispatch', { seed }, () => R.dispatch[n % R.dispatch.length]); fresh.disabled = false; mode = 0; t = 0; paint(); b.kick(); setTimeout(() => { mode = 1; t = 0; paint(); b.kick(); }, reduced ? 0 : 1700); } }, 'Plan a new day');
        b.side(el('div', { class: 'row' }, btn), stat, fresh); paint();
        return (s, dt) => {
          clear(s); t += dt; const c = s.ctx, { w, h } = s, pad = 46, all = [day.before, day.after].flatMap(q => [...q.routes.flatMap(r => [r.home, ...r.stops.map(z => z.at)]), ...q.unassigned.map(z => z.at)]), lo = [0, 1].map(k => Math.min(...all.map(q => q[k]))), hi = [0, 1].map(k => Math.max(...all.map(q => q[k]))), X = p => [pad + (p[0] - lo[0]) / (hi[0] - lo[0]) * (w - pad * 2), pad + (p[1] - lo[1]) / (hi[1] - lo[1]) * (h - pad * 2 - 26)];
          c.strokeStyle = 'rgba(244,246,247,.055)'; c.lineWidth = 1; c.beginPath(); for (let i = 1; i < 7; i++) { const y = pad + i * (h - pad * 2) / 7; c.moveTo(0, y + Math.sin(i) * 12); c.lineTo(w, y - Math.sin(i * 2) * 14); } for (let i = 1; i < 9; i++) { const x = pad + i * (w - pad * 2) / 9; c.moveTo(x + Math.cos(i) * 10, 0); c.lineTo(x - Math.cos(i * 2) * 16, h); } c.stroke();
          const p = mode ? day.after : day.before, f = reduced ? 1 : clamp(t / 1.5, 0, 1);
          p.routes.forEach((r, i) => { const pts = [r.home, ...r.stops.map(q => q.at)].map(X); if (pts.length < 2) return; const seg = pts.slice(1).map((q, j) => Math.hypot(q[0] - pts[j][0], q[1] - pts[j][1])), len = seg.reduce((a, q) => a + q, 0); c.strokeStyle = fade(COL[i % 5], .85); c.lineWidth = 1.6; c.lineJoin = c.lineCap = 'round'; c.setLineDash([len * f, len]); c.beginPath(); pts.forEach((q, j) => j ? c.lineTo(...q) : c.moveTo(...q)); c.stroke(); c.setLineDash([]); c.lineCap = 'butt';
            if (f >= 1 && !reduced) { let d = (t * 46 + i * 70) % len, j = 0; while (j < seg.length - 1 && d > seg[j]) { d -= seg[j]; j++; } const u = clamp(d / (seg[j] || 1), 0, 1), q = [lerp(pts[j][0], pts[j + 1][0], u), lerp(pts[j][1], pts[j + 1][1], u)]; glow(c, q[0], q[1], 4, COL[i % 5], 1); } });
          p.routes.forEach((r, i) => { r.stops.forEach(q => { const [x, y] = X(q.at); c.fillStyle = q.late ? BAD : BG; c.strokeStyle = q.late ? BAD : COL[i % 5]; c.lineWidth = 1.6; c.beginPath(); c.arc(x, y, q.late ? 6.5 : 5, 0, 7); c.fill(); c.stroke(); }); const [x, y] = X(r.home); c.fillStyle = COL[i % 5]; c.beginPath(); c.moveTo(x, y - 9); c.lineTo(x + 9, y); c.lineTo(x, y + 9); c.lineTo(x - 9, y); c.closePath(); c.fill(); });
          p.routes.forEach(r => r.stops.forEach(q => { if (q.late > 9) { const [x, y] = X(q.at); sign(c, `${q.late} min late`, clamp(x, 60, w - 60), y - 25, { bg: null, ink: BAD, size: 13, align: 'center' }); } }));
          p.unassigned.forEach(q => { const [x, y] = X(q.at); label(c, '×', x, y, { size: 24, ink: BAD, align: 'center' }); }); label(c, names[mode], 18, h - 22, { size: 15, weight: 560 });
        };
      }
    },

    /* ---------- drift: slide the live data away from the training data ---------- */
    drift: {
      about: 'A model learned from the grey data. Slide the live data away from it, and the monitor decides when that matters.',
      setup(b) {
        let peak = .11, r = R.drift[1], shift = .4, spread = 1, bars = r.current.slice(), busy = false, again = false; const stat = el('div', {}), verdict = () => r.psi >= r.limits.psi_alert ? 'Alert' : r.psi >= r.limits.psi_warn ? 'Watch' : 'Stable';
        const show = () => { stat.replaceChildren(stats([[verdict(), 'monitor says'], [r.psi.toFixed(3), 'PSI, alert at 0.25'], [r.ks.toFixed(3), 'KS statistic']])); b.kick(); };
        const near = () => R.drift.reduce((a, q) => Math.abs(q.shift - shift) + Math.abs(q.spread - spread) < Math.abs(a.shift - shift) + Math.abs(a.spread - spread) ? q : a);
        const run = async () => { if (busy) { again = true; return; } busy = true; r = await b.ask('drift', { shift, spread }, near); busy = false; show(); if (again) { again = false; run(); } };
        const a = slider('Shift', { min: -2, max: 2, step: .05, value: .4, id: 'drift-shift' }, (v, user) => { shift = v; if (user) run(); return v.toFixed(2); }), z = slider('Spread', { min: .5, max: 2, step: .05, value: 1, id: 'drift-spread' }, (v, user) => { spread = v; if (user) run(); return v.toFixed(2); }); a.show(); z.show(); b.side(a, z, stat); show();
        return (s, dt) => {
          clear(s); const c = s.ctx, { w, h } = s, n = bars.length, x0 = 26, W = (w - 52) / n, base = h - 62; peak = lerp(peak, Math.max(...r.reference, ...r.current), dt ? .12 : 1); const H = (h - 150) / peak; bars = bars.map((v, i) => lerp(v, r.current[i], reduced ? 1 : 1 - Math.exp(-dt * 10)));
          const over = r.psi >= r.limits.psi_alert, warn = r.psi >= r.limits.psi_warn; r.reference.forEach((v, i) => { c.fillStyle = LIGHT.ink; c.globalAlpha = .20; c.fillRect(x0 + i * W + 1, base - v * H, W - 2, v * H); }); c.globalAlpha = 1;
          c.strokeStyle = over ? BAD : warn ? HOT : GOOD; c.lineWidth = 2; c.lineJoin = 'round'; c.beginPath(); bars.forEach((v, i) => { const x = x0 + i * W, y = base - v * H; i ? c.lineTo(x, y) : c.moveTo(x, y); c.lineTo(x + W, y); }); c.stroke(); c.strokeStyle = 'rgba(244,246,247,.4)'; c.lineWidth = 1; c.beginPath(); c.moveTo(x0, base); c.lineTo(w - x0, base); c.stroke();
          label(c, 'Training data', x0, 32, { ink: SOFT, size: 15 }); label(c, 'Live data', x0 + 122, 32, { ink: over ? BAD : warn ? HOT : GOOD, size: 15 }); sign(c, verdict(), w - 24, 36, { bg: null, ink: over ? BAD : warn ? HOT : GOOD, size: 22, weight: 560, align: 'right', pad: 0 }); [-4, -2, 0, 2, 4].forEach(v => label(c, String(v), x0 + (v + 4) / 8 * (w - 52), base + 22, { align: 'center', ink: SOFT, size: 13 }));
        };
      }
    },

    /* ---------- floorplan: blocks settle into place ---------- */
    placer: {
      about: 'Thirty-four chip blocks start in a heap. Simulated annealing shuffles them until the wires are short and nothing overlaps.',
      setup(b) {
        let r = R.floorplan, t = 0; const stat = el('div', {}), secs = 6.5; let shown = -1;
        const again = el('button', { type: 'button', class: 'btn small', onclick: () => { t = 0; b.kick(); } }, 'Play again'), fresh = el('button', { type: 'button', class: 'btn main small', onclick: async () => { fresh.disabled = true; r = await b.ask('floorplan', { seed: 1 + Math.floor(Math.random() * 500) }, () => R.floorplan); fresh.disabled = false; t = 0; shown = -1; b.kick(); } }, 'New chip');
        b.side(el('div', { class: 'row' }, fresh, again), stat);
        return (s, dt) => {
          clear(s); t += dt; const c = s.ctx, { w, h } = s, F = r.frames, z = Math.min((w - 40) / r.outline[0], (h - 40) / r.outline[1]), ox = (w - r.outline[0] * z) / 2, oy = (h - r.outline[1] * z) / 2, p = reduced ? F.length - 1 : clamp(t / secs, 0, 1) ** .8 * (F.length - 1), i = Math.floor(p), j = Math.min(F.length - 1, i + 1), f = p - i;
          if (i !== shown) { shown = i; stat.replaceChildren(stats([[F[i].wire.toLocaleString('en-US'), 'wire length now'], [`−${Math.round((1 - F[i].wire / r.from) * 100)}%`, 'against the first heap']])); }
          c.fillStyle = '#080b0e'; c.fillRect(ox, oy, r.outline[0] * z, r.outline[1] * z); c.strokeStyle = 'rgba(244,246,247,.4)'; c.lineWidth = 1; c.strokeRect(ox, oy, r.outline[0] * z, r.outline[1] * z);
          const box = r.blocks.map(([bw, bh], k) => { const a = F[i].at[k], q = F[j].at[k], turn = f < .5 ? a[2] : q[2]; return [ox + lerp(a[0], q[0], f) * z, oy + lerp(a[1], q[1], f) * z, (turn ? bh : bw) * z, (turn ? bw : bh) * z]; });
          const hue = [LIGHT.info, LIGHT.ink, LIGHT.wait, LIGHT.go, '#f7a8d0']; box.forEach((q, k) => { c.fillStyle = fade(hue[k % 5], .17); pill(c, q[0] + 1, q[1] + 1, Math.max(2, q[2] - 2), Math.max(2, q[3] - 2), 2); c.fill(); c.strokeStyle = fade(hue[k % 5], .85); c.lineWidth = 1.1; c.stroke(); }); c.globalAlpha = .30; c.strokeStyle = INK; c.lineWidth = .8; c.beginPath(); for (const net of r.nets) for (let k = 1; k < net.length; k++) { const a = box[net[0]], q = box[net[k]]; c.moveTo(a[0] + a[2] / 2, a[1] + a[3] / 2); c.lineTo(q[0] + q[2] / 2, q[1] + q[3] / 2); } c.stroke(); c.globalAlpha = 1;
        };
      }
    }
  };

  function stop() { if (scene) { scene.drop(); scene = null; } if (off) { off(); off = null; } }
  function mount(id, host) {
    stop(); const meta = SITE.projects.find(p => p.bench === id), kind = BENCH[id], body = el('div', { class: 'play' }), state = el('p', { class: 'status', role: 'status' }), cv = el('canvas', { role: 'img', 'aria-label': `${meta.name}, drawn from its Python output` });
    host.replaceChildren(el('div', { class: 'view' }, cv), el('div', { class: 'side' }, el('div', { class: 'tell' }, el('p', {}, kind.about), state), body)); let took = null;
    const b = {
      view: cv, side: (...n) => body.replaceChildren(...n), kick: () => scene && scene.kick(), get live() { return Py.live && b.woke; }, woke: false,
      async start() { await Py.whenLive(); b.woke = true; words(); },
      /* ask Python; fall back to a recorded reply if it is not running */
      async ask(name, args, recorded) { try { await b.start(); const { value, ms } = await Py.call(name, args); took = ms; words(); return value; } catch (e) { return recorded(); } }
    };
    const words = () => { state.dataset.state = b.live ? 'ready' : Py.state === 'loading' ? 'loading' : Py.state === 'failed' ? 'failed' : 'idle'; state.textContent = b.live ? (took ? `Live: Python answered in ${took < 10 ? took.toFixed(1) : Math.round(took)} ms, in this tab.` : 'Live: Python is running in this tab.') : Py.state === 'loading' ? `Recorded run. ${Py.words(Py)}.` : Py.state === 'failed' ? 'Recorded run. Python could not start in this browser.' : 'Recorded run. Use the controls to go live.'; };
    const draw = kind.setup(b); scene = canvas(cv, draw); off = Py.watch(words);
    if (Py.live) b.start().then(() => id === 'gateway' && Py.call('gateway', { action: 'reset' }));
  }
  window.Lab = { mount, stop, get scene() { return scene; } };
})();
