/* work.js: the controls beside each scene, and what they do to it. The scenes are sketches of the designs, not employer code. */
(function () {
  'use strict';
  const { $, el, clamp, reduced } = Kit, H = Show.hooks, sc = (window.Engine || {}).scenes || {}, say = (id, text) => { const n = $(id); if (n && n.textContent !== text) n.textContent = text; };
  const press = (id, fn) => { const n = $(id); if (n) n.addEventListener('click', () => fn(n)); }, toggle = (n, on) => n.setAttribute('aria-pressed', String(on)), cursor = c => { document.getElementById('film').style.cursor = c; };
  const plural = (n, one, many = one + 's') => `${n.toLocaleString('en-US')} ${n === 1 ? one : many}`;
  // every beat starts with an ordinary pointer
  for (const b of Show.beats) H[b.id] = { leave() { cursor(''); } };
  const on = (id, hooks) => { H[id] = { ...H[id], ...hooks }; };

  /* ---------- Walmart ---------- */
  on('walmart-start', { frame(p) { sc.store.push = p; }, enter() { cursor('pointer'); }, click() { sc.store.pulse(); } });

  (function streams() {
    if (!$('yaml')) return; const S = sc.sorter, live = ['US', 'CA']; let fresh = null; const yaml = $('yaml');
    const config = () => yaml.replaceChildren(el('span', { class: 'k' }, 'markets'), ':', ...live.flatMap(m => { const a = `\n  - code: ${m}`, b = `\n    topic: events.${m.toLowerCase()}`; return m === fresh ? [el('span', { class: 'new' }, a + b)] : ['\n  - code: ', el('span', { class: 's' }, m), '\n    topic: ', el('span', { class: 's' }, `events.${m.toLowerCase()}`)]; })), count = () => say('streams-note', `${plural(Object.values(S.counts).reduce((a, b) => a + b, 0), 'event')} published, ${plural(S.failed, 'failure', 'failures')} caught and logged.${S.down.CA ? ' The US lane has not noticed.' : ''}`);
    document.querySelectorAll('[data-market]').forEach(b => b.addEventListener('click', () => { const m = b.dataset.market, i = live.indexOf(m); if (i < 0) { live.push(m); fresh = m; } else { live.splice(i, 1); fresh = null; } b.textContent = `${i < 0 ? 'Remove' : 'Add'} ${m}`; toggle(b, i < 0); S.setMarkets(live.slice()); config(); }));
    press('break-topic', b => { S.toggle('CA'); b.textContent = S.down.CA ? 'Fix CA' : 'Break CA'; toggle(b, S.down.CA); count(); }); if (S) S.onpublish = S.onfail = count; config();
  })();

  (function guard() {
    const S = sc.dock; if (!S || !$('trigger')) return; const note = () => say('guard-note', S.busy ? `Run ${S.run} is loading. ${S.refused ? `${plural(S.refused, 'overlapping request')} turned away with a 409.` : 'Trigger it again and see.'}` : S.done ? `${plural(S.done, 'load')} finished, ${S.refused} turned away, nothing loaded twice.` : 'Ready for a load.');
    press('trigger', () => { S.auto = false; S.trigger(); }); S.onrun = S.onrefuse = S.ondone = note; on('walmart-guard', { enter() { cursor('pointer'); if (S.auto === undefined) S.auto = !reduced; }, click() { S.auto = false; S.trigger(); } }); note();
  })();

  (function rollout() {
    const S = sc.rack, go = $('roll-go'), back = $('roll-back'); if (!S || !go) return; const TELL = ['The new column is added.', 'The field is renamed.', 'A unique index makes the database reject duplicates.', 'The shared model is released.', 'The typed client is released.'];
    const paint = () => { go.disabled = S.goal === 12 && S.at !== 12 || S.at === 12; back.disabled = S.goal === 0 && S.at !== 0 || S.at === 0; }; S.at = S.goal = 5; S.onstep = (i, up) => { say('roll-note', up ? (i < 3 ? `Migration ${i + 1} of 3. ${TELL[i]}` : i < 5 ? TELL[i] : `Service ${i - 4} of 7 moves to the new schema. Traffic keeps flowing.`) : `Undoing: ${S.steps[i].toLowerCase()}.`); }; S.onchange = at => { if (at === S.goal) say('roll-note', at === 12 ? 'All seven services on the new schema. No consumer broken.' : at === 0 ? 'Back where it started. No consumer broken.' : ''); paint(); };
    press('roll-go', () => { S.goal = 12; paint(); }); press('roll-back', () => { S.goal = 0; paint(); }); say('roll-note', 'Paused part-way: database, model and client are done. Carry on, or undo it.'); paint(); on('walmart-rollout', { enter() { S.mode && S.mode(false); if (S.saved !== undefined) { S.at = S.goal = S.saved; S.saved = undefined; paint(); } } });
  })();

  (function plan() {
    const S = sc.plan; if (!S || !$('rebuild')) return; press('rebuild', () => S.rebuild()); $('sorted').addEventListener('change', e => { S.sorted = e.target.checked; S.rebuild(); }); S.onstart = () => say('plan-note', 'The same 48 rows arrive, in a new order every time.'); S.onbuild = (print, same) => say('plan-note', same ? `Fingerprint ${print}, the same as last time.` : `Fingerprint ${print}. It changed, though the data did not.`); S.onretire = (id, gone) => say('plan-note', gone ? `${id} is retired. Its row stays, marked as deleted.` : `${id} is back.`);
    let first = true; on('walmart-plan', { enter() { if (first && !reduced) { first = false; setTimeout(() => S.rebuild(), 1500); } }, move(e) { S.hover = S.under(e.clientX, e.clientY); cursor(S.hover >= 0 ? 'pointer' : ''); }, leave() { S.hover = -1; cursor(''); }, click(e) { const i = S.under(e.clientX, e.clientY); if (i >= 0) S.retire(i); } });
  })();

  (function secure() {
    const S = sc.rack; if (!S || !$('scan')) return; S.onscan = left => { say('scan-note', left ? `${left} open.` : 'None open. Two releases went out.'); $('scan').disabled = S.scan > 0 && S.scan < 1; if (!left) $('scan').textContent = 'Scan again'; }; press('scan', () => { if (S.scan >= 1) { S.scan = 0; S.left = 34; } S.sweep(); $('scan').disabled = true; });
    let done = false; on('walmart-secure', { enter() { if (S.saved === undefined) S.saved = S.goal; S.at = S.goal = 12; S.mode(true); $('scan').textContent = 'Run the scan'; $('scan').disabled = false; done = false; }, frame(p) { if (!done && p > .42) { done = true; if (S.scan === 0) S.sweep(); } } });
  })();

  /* ---------- Google ---------- */
  (function road() {
    const S = sc.road, move = $('lane-move'), noise = $('lane-noise'); if (!S || !move) return; let mine = false, demo = 0, grab = 0, told = 0; const src = [0, 1, 2].map(i => $('src-' + i));
    const label = () => { const v = +move.value, n = +noise.value; $('lane-move-out').textContent = Math.abs(v) < .05 ? 'in place' : `${Math.abs(v).toFixed(1)} m ${v < 0 ? 'left' : 'right'}`; $('lane-noise-out').textContent = n < .85 ? 'open sky' : n < 1.25 ? 'tree cover' : 'city canyon'; }, shift = v => { move.value = S.target = clamp(v, -4, 4); label(); };
    move.addEventListener('input', () => { mine = true; shift(+move.value); }); noise.addEventListener('input', () => { S.noise = +noise.value; label(); }); src.forEach((n, i) => n.addEventListener('change', () => { if (!src.some(x => x.checked)) n.checked = true; S.sources = src.map(x => x.checked); })); label();
    S.onreport = (hit, after) => { say('lane-note', hit ? `Lane moved. Caught after ${plural(after, 'car')}.` : 'Map and road agree.'); read(); };
    // the readout for the language-model idea: the newest trace, put into words
    const read = () => { const f = S.features; if (!f || performance.now() - told < 1400 || !$('trace-in')) return; told = performance.now(); const off = Math.abs(f[0]), moved = S.verdicts[S.verdicts.length - 1] > .5; $('trace-in').textContent = `One vehicle, 60 fixes on a four-lane stretch. Mean offset ${f[0].toFixed(1)} m, spread ${f[1].toFixed(1)} m. ${Math.round(f[6] * 100)}% of the fixes sit more than 2 m from the mapped lane. Drift along the stretch: ${f[7].toFixed(1)} m per 100 m.`; $('trace-out').textContent = moved ? `Lane moved. The offset is ${off.toFixed(1)} m and steady from end to end, which fits a shifted lane better than one bad receiver.` : off > 1 ? `Not enough. ${off.toFixed(1)} m is within what this receiver's noise explains.` : 'Lane in place. The fixes scatter evenly around the mapped lane.'; $('trace-out').dataset.state = moved ? 'moved' : 'same'; };
    const view = v => () => { S.view = v; S.biasTo = v === 'near' ? ($('offset') && $('offset').checked ? 0 : 2.4) : 0; if (v === 'near') shift(0); if (S.ready) S.reset(); };
    on('google-start', { enter: view('title') });
    on('google-lane', { enter() { view('lane')(); cursor('grab'); demo = 0; }, frame(p, dt) { if (mine || reduced) return; demo += dt; const goal = demo % 15 < 2.4 ? 0 : demo % 15 < 10.5 ? 2.6 : 0; if (goal !== S.target) shift(goal); }, down() { grab = S.target; cursor('grabbing'); }, drag(e, dx) { mine = true; shift(grab + dx / innerWidth * 26); }, up() { cursor('grab'); } });
    on('google-read', { enter() { view('map')(); if (!mine) S.target = 2.6; read(); } });
    on('google-offsets', { enter: view('near') }); const fix = $('offset'); if (fix) fix.addEventListener('change', () => { S.biasTo = fix.checked ? 0 : 2.4; S.report(); say('offset-note', fix.checked ? 'Corrected. The fixes fall back into their lanes before anything is snapped.' : 'Uncorrected. Every fix lands 2.4 m to the right of where the car really was.'); });
  })();

  (function flume() {
    const S = sc.marbles, buttons = [...document.querySelectorAll('[data-flume]')]; if (!S || !buttons.length) return; let t = 0; buttons.forEach(b => b.addEventListener('click', () => { S.set(b.dataset.flume); buttons.forEach(q => toggle(q, q === b)); t = 0; }));
    on('google-flume', { frame(p, dt) { t -= dt; if (t > 0) return; t = .5; say('flume-note', S.mode === 'batch' ? `Up to ${plural(S.peak, 'trace')} held at once before any of them is worked on.` : `Never more than ${plural(Math.max(1, S.peak), 'trace')} held. Each one leaves as soon as it is done.`); } });
  })();

  /* ---------- Microsoft ---------- */
  on('microsoft-start', { enter() { sc.hall.view = 'title'; sc.hall.alarm = 1; sc.hall.found = 0; sc.hall.say('INCIDENT OPEN', 'cluster-eastus-02', '#ff6a55'); }, frame(p) { sc.hall.push = p; } });
  on('microsoft-incident', { enter() { sc.hall.view = 'alert'; sc.hall.alarm = 1; } });
  on('microsoft-levels', { enter() { sc.hall.view = 'close'; sc.hall.alarm = 1; sc.hall.found = 1; sc.hall.say('CAUSE FOUND', 'and written down', '#ffc24d'); } });
  on('microsoft-team', { enter() { sc.hall.view = 'title'; sc.hall.alarm = 0; sc.hall.say('ALL CLEAR', 'no open incidents', '#46e08d'); }, frame(p) { sc.hall.push = 1 - p; } });
})();
