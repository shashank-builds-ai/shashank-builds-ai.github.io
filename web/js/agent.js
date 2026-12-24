/* agent.js: the page's view of the agent.
 * Python plans, searches, verifies and stops for approval (runtime/navigator.py).
 * This file draws what it reports, at a pace a person can follow.
 */
(function () {
  'use strict';
  const { $, el, cite, reduced, wait, copy } = Kit, R = SITE.recordings; if (!$('agent')) return;
  const mark = (name, colour) => { const s = el('span', {}); s.innerHTML = SITE.signals[name]; const v = s.firstChild; v.style.color = colour; return v; };
  const short = t => t.replace(', Machine Learning Engineer', '').replace(' Global Tech, Data & ML Engineer', '').replace(', Data Engineer', '');

  /* ---------- Python status, shared with the lab ---------- */
  const line = $('py-status');
  const words = p => p.state === 'ready' ? `Python ${p.about.python} is running in this tab` : p.state === 'loading' ? `Starting Python, ${Math.round(p.progress * 100)}%` : p.state === 'failed' ? 'Python could not start here, so these are recorded runs' : 'Showing a recorded run';
  Py.watch(p => { line.dataset.state = p.state; const t = words(p); if (line.textContent !== t) line.textContent = t; });
  Py.words = words;
  /* run something live, starting Python first if it has to */
  Py.whenLive = () => new Promise((ok, no) => { Py.boot(); const off = Py.watch(p => { if (p.state === 'ready') { queueMicrotask(() => off()); ok(); } else if (p.state === 'failed') { queueMicrotask(() => off()); no(new Error(p.reason)); } }); });

  /* ---------- tabs ---------- */
  const tabs = [$('tab-match'), $('tab-ask')], panes = [$('pane-match'), $('pane-ask')];
  const pick = i => tabs.forEach((t, k) => { t.setAttribute('aria-selected', String(k === i)); t.tabIndex = k === i ? 0 : -1; panes[k].hidden = k !== i; });
  tabs.forEach((t, i) => { t.addEventListener('click', () => pick(i)); t.addEventListener('keydown', e => { if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { pick(1 - i); tabs[1 - i].focus(); } }); });

  /* ---------- the route: one stop per step ---------- */
  const STOPS = { read: ['Read', 'the job post'], search: ['Search', 'my record'], verify: ['Verify', 'every quote'], draft: ['Draft', 'a note'], contact: ['Send', 'only if you approve'], answer: ['Answer', 'or say no'] };
  function route(list, ids) {
    const items = {}; list.style.gridTemplateColumns = innerWidth > 640 ? `repeat(${ids.length},minmax(0,1fr))` : '';
    list.replaceChildren(...ids.map(id => items[id] = el('li', {}, el('b', {}, STOPS[id][0]), el('span', {}, STOPS[id][1]))));
    return { set(id, state, text) { const li = items[id]; if (!li) return; li.className = state; if (text) li.lastChild.textContent = text; }, reset() { ids.forEach(id => { items[id].className = ''; items[id].lastChild.textContent = STOPS[id][1]; }); } };
  }
  const say = s => s.id === 'draft' ? 'note written' : s.output ? s.output.charAt(0).toLowerCase() + s.output.slice(1) : STOPS[s.id][1];
  async function play(r, run, slow) {
    r.reset(); for (const s of run.steps) { if (s.status === 'waiting_approval') { r.set(s.id, 'held', 'waiting for you'); break; } if (slow) { r.set(s.id, 'now', 'working'); await wait(430); } r.set(s.id, 'done', say(s)); if (slow) await wait(120); }
  }

  /* ---------- matching a job post ---------- */
  const post = $('posting'), out = $('match-out'), go = $('run-match'), track = route($('route'), ['read', 'search', 'verify', 'draft', 'contact']);
  const GROUPS = [
    [['work', 'credential'], 'Work and credentials', 'arrow', 'var(--go)'], [['project'], 'Built in the open', 'arrow', 'var(--info)'],
    [['listed'], 'Listed on my resume', 'arrow', 'var(--wait)'], [['gap'], 'Not on my record', 'cross', 'var(--stop)']];
  function quote(q, lead) {
    const outside = q.href.startsWith('http');
    return el('blockquote', {}, lead ? el('b', {}, lead) : null, lead ? ' ' : null, q.quote, el('cite', {}, cite(q.href, outside ? `See the ${q.title} dashboard` : q.title)));
  }
  function row(r, open) {
    const right = r.status === 'gap' ? (r.closest ? `closest: ${r.closest.label}` : 'ask me') : short(r.title);
    const body = r.status !== 'gap' ? quote(r) : r.closest ? quote(r.closest, `Not this, but close:`) : el('blockquote', {}, 'Nothing in my record covers this, and the agent will not guess.');
    return el('details', { open }, el('summary', {}, el('span', {}, r.label), el('span', {}, right)), body);
  }
  function results(run, live, ms) {
    const all = run.results, found = all.filter(r => r.status !== 'gap').length;
    if (!all.length) { out.replaceChildren(el('p', { class: 'lead' }, 'I could not find any requirements in that text. Paste the full job post, including the part that lists what they are looking for.')); return; }
    const people = run.reading.people, block = (icon, colour, title, count, rows) => el('section', { class: 'group' }, el('h3', {}, mark(icon, colour), title, el('em', {}, String(count))), rows);
    const group = g => { const [keys, title, icon, colour] = GROUPS[g], list = all.filter(r => keys.includes(r.status)); return list.length ? block(icon, colour, title, list.length, list.map((r, i) => row(r, i === 0 && g !== 2))) : null; };
    const together = people.length ? block('arrow', 'var(--go)', 'Working together', people.length, people.map(p => el('details', { open: !p.open }, el('summary', {}, el('span', {}, p.label), el('span', {}, p.open ? 'ask me' : 'my own answer')), el('blockquote', {}, p.quote)))) : null;
    out.replaceChildren(
      el('div', { class: 'score' }, el('strong', {}, String(found), el('small', {}, ` of ${all.length}`)), el('p', { class: 'lead' }, `requirements backed by evidence. ${run.checked.passed} of ${run.checked.quotes} quotes checked word for word${live ? `, in ${Math.round(ms)} ms on your machine` : ''}.`)),
      el('div', { class: 'result-grid' }, el('div', {}, group(0), group(2), together), el('div', {}, group(1), group(3))),
      gate(run, live), trail(run.trail));
  }
  function gate(run, live) {
    const area = el('textarea', { id: 'note', rows: 11, 'aria-label': 'The drafted note' }); area.value = run.note;
    const box = el('div', { class: 'gate' }), done = (head, ...more) => { box.classList.add('open'); box.replaceChildren(el('h3', {}, head), ...more); };
    const act = async decision => {
      const edited = area.value.trim() !== run.note.trim(); let res = null;
      if (live && Py.live) { try { res = (await Py.call('decide', { run_id: run.run_id, decision: decision === 'reject' ? 'reject' : edited ? 'edit' : 'approve', body: edited ? area.value : null })).value; } catch (e) { /* the note is still usable */ } }
      if (decision === 'reject') { track.set('contact', '', 'you said no'); done('Rejected. Nothing was sent.', el('p', {}, 'The step was skipped and the decision is in the audit trail.')); }
      else {
        const link = res && res.mailto || `mailto:shashank.n.aiml@gmail.com?subject=${encodeURIComponent((run.reading.title || 'A') + ' role')}&body=${encodeURIComponent(area.value)}`;
        track.set('contact', 'done', 'approved by you');
        const c = el('button', { type: 'button', class: 'btn', onclick: e => copy(area.value, e.currentTarget) }, 'Copy the note');
        done('Approved. The email is ready.', el('p', {}, 'It opens in your own mail app, and you press send. If nothing opens, copy the note and send it to shashank.n.aiml@gmail.com.'), el('div', { class: 'row' }, el('a', { class: 'btn main', href: link }, 'Open the email'), c));
      }
      if (res) out.lastChild.replaceWith(trail([...run.trail, ...res.trail]));
    };
    box.append(el('h3', {}, 'The agent wants to open an email. It needs your approval.'), area, el('div', { class: 'row' }, el('button', { type: 'button', class: 'btn main', onclick: () => act('approve') }, 'Approve'), el('button', { type: 'button', class: 'btn', onclick: () => act('reject') }, 'Reject'), el('p', {}, 'Edit the note first if you like.')));
    return box;
  }
  function trail(events) {
    const text = events.map(e => { const d = e.detail || {}, more = d.output !== undefined ? String(d.output).split('\n')[0].slice(0, 72) : d.error || d.goal || d.note || (d.steps ? (Array.isArray(d.steps) ? d.steps.map(s => s.id).join(', ') : `${d.steps} steps`) : ''); return `${(e.ms ? '+' + e.ms.toFixed(0) + ' ms' : '').padEnd(9)}${e.kind.padEnd(20)}${(d.step || '').padEnd(9)}${more}`; }).join('\n');
    return el('details', { class: 'trail' }, el('summary', {}, `Audit trail, ${events.length} events`), el('pre', { tabindex: 0 }, text));
  }

  let job = 0;
  async function match() {
    const text = post.value.trim(), mine = ++job; if (!text) { post.focus(); out.replaceChildren(el('p', { class: 'lead' }, 'Paste a job post first, then run the check.')); track.reset(); return; }
    go.disabled = true; out.style.opacity = .35; if (innerWidth < 1020) $('route').scrollIntoView({ block: 'start' }); track.reset(); track.set('read', 'now', Py.live ? 'working' : 'starting Python first');
    try { await Py.whenLive(); const { value, ms } = await Py.call('match', { posting: text }); if (mine !== job) return; await play(track, value, !reduced); results(value, true, ms); }
    catch (e) {
      if (mine !== job) return; const same = text === R.sample_post.trim(); track.reset();
      if (same) { await play(track, R.match, false); results(R.match, false); } else out.replaceChildren(el('p', { class: 'lead' }, 'Python could not start in this browser, so your post was not checked. The sample post still shows how it works. To check your own, open this page in a current desktop browser.'));
    } finally { if (mine === job) { go.disabled = false; out.style.opacity = 1; } }
  }
  post.value = R.sample_post; go.addEventListener('click', match);
  const note = () => { $('sample-note').hidden = post.value.trim() !== R.sample_post.trim(); }; post.addEventListener('input', note);
  /* in Claude's viewer a new version reloads the page: put back whatever the visitor had typed */
  const hot = window.claude && window.claude.hot, typed = {};
  for (const id of ['posting', 'question']) $(id).addEventListener('input', e => { typed[id] = e.target.value; });
  if (hot && hot.snapshot) {
    const restore = saved => { for (const id of ['posting', 'question']) if (saved && typeof saved[id] === 'string') { typed[id] = saved[id]; $(id).value = saved[id]; } note(); };
    hot.snapshot(() => typed); if (hot.ready) hot.ready(restore); else restore(hot.data);
  }
  $('clear-post').addEventListener('click', () => { post.value = ''; note(); post.focus(); });
  post.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) match(); });
  play(track, R.match, false); results(R.match, false);

  /* ---------- asking a question ---------- */
  const field = $('question'), said = $('ask-out'), EMAIL = 'shashank.n.aiml@gmail.com';
  const write = q => el('a', { class: 'btn small', href: `mailto:${EMAIL}?subject=${encodeURIComponent('A question from your portfolio')}&body=${encodeURIComponent(`Hi Shashank,\n\n${q}\n`)}` }, 'Email me');
  const from = c => { if (!c.title) return null; if (!c.href || c.href === '#contact') return el('span', { class: 'from' }, c.title); const a = cite(c.href, c.title); a.className = 'from'; return a; };      // my own answers have nothing to look up
  function answer(run, q, live, ms) {
    const a = run.answer, list = el('ol', { class: 'route' }), r = route(list, ['search', 'answer', 'verify']);
    const several = a.citations.length + a.missing.length > 1;      // then each answer says which question it belongs to
    const lines = a.citations.map(c => el('p', {}, several && c.ask ? el('span', { class: 'asked' }, c.ask) : null, c.lead ? el('b', {}, `${c.lead} `) : null, c.quote, ' ', from(c)));
    const missing = a.missing.map(m => el('p', {}, el('b', {}, `No ${m.label} on my record.`), ...(!m.closest ? [] : a.citations.some(c => c.quote === m.closest.quote) ? [` The closest is ${m.closest.label}.`] : [` The closest is ${m.closest.label}: ${m.closest.quote} `, from(m.closest)])));
    const none = a.refused ? [el('p', {}, a.about ? `I found nothing about ${a.about} on my record, and the agent won't guess.` : "My record doesn't cover that, and the agent won't guess.")] : [];
    const near = a.near && a.near.length ? el('div', { class: 'near' }, el('p', { class: 'note' }, a.refused ? 'Closest questions I have answered:' : 'If you meant something else:'), el('div', { class: 'chips' }, a.near.map(chip))) : null;
    said.replaceChildren(
      el('div', { class: 'said' }, lines, missing, none, a.refused || a.citations.some(c => c.email) ? el('div', { class: 'row' }, write(q)) : null, near),
      el('div', {}, list, el('p', { class: 'note', style: 'margin:16px 0 8px' }, live ? `Answered in ${Math.round(ms)} ms on your machine.` : 'Answered ahead of time, by the same agent.'), trail(run.trail)));
    play(r, run, live && !reduced);
  }
  const chip = q => el('button', { type: 'button', onclick: () => { ask(q); if (!$('ask-form').contains(document.activeElement)) field.scrollIntoView({ block: 'center', behavior: reduced ? 'auto' : 'smooth' }); } }, q);
  let turn = 0;
  async function ask(q) {
    q = q.trim(); if (!q) { field.focus(); return; } const mine = ++turn, plain = t => t.toLowerCase().replace(/[^a-z0-9 ]/g, '').trim(), same = Object.keys(R.asks).find(k => plain(k) === plain(q)); field.value = q;
    if (!Py.live && same) { answer(R.asks[same], q, false); return; }      // answered ahead of time: no need to wait for Python
    said.style.opacity = .4;
    try { await Py.whenLive(); const { value, ms } = await Py.call('ask', { question: q }); if (mine === turn) answer(value, q, true, ms); }
    catch (e) { if (mine === turn) said.replaceChildren(el('div', { class: 'said' }, el('p', {}, 'Python could not start in this browser, so I can only answer the questions listed below.'), el('div', { class: 'row' }, write(q)))); }
    finally { if (mine === turn) said.style.opacity = 1; }
  }
  $('ask-form').addEventListener('submit', e => { e.preventDefault(); ask(field.value); });
  $('suggested').append(...R.questions.map(chip)); answer(R.asks[R.questions[0]], R.questions[0], false);
  $('answered').append(...SITE.answered.map(([topic, list]) => el('section', {}, el('h3', {}, topic), el('ul', {}, list.map(q => el('li', {}, chip(q)))))));

  /* start Python as the visitor gets close, unless they are saving data or on a phone */
  const thrifty = (navigator.connection && navigator.connection.saveData) || innerWidth < 700;
  if (!thrifty) { const near = new IntersectionObserver(([e]) => { if (e.isIntersecting) { near.disconnect(); Py.boot(); } }, { rootMargin: '900px 0px' }); near.observe($('agent')); }
})();
