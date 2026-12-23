/* skills.js: the cube and the proof. Every skill links to the sentence that backs it up. */
(function () {
  'use strict';
  const { $, el, cite, clamp, smooth, reduced } = Kit, Q = (window.Engine || {}).scenes ? Engine.scenes.cube : null, chips = [...document.querySelectorAll('[data-skill]')], panel = $('proof'), KIND = { work: 'Used at work', credential: 'Certified', project: 'Built in the open', listed: 'On my resume' }, film = $('film'); if (!panel) return;
  const prove = name => { chips.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.skill === name))); if (!name) { panel.replaceChildren(el('p', {}, 'Each one opens to show where I used it.')); return; }
    const all = SITE.proof[name] || [], fit = all.slice(0, innerHeight < 760 || innerWidth / innerHeight < .9 ? 1 : 2); panel.replaceChildren(el('h4', {}, name), ...fit.map(q => el('blockquote', {}, q.quote, el('cite', {}, `${KIND[q.status]}: `, cite(q.href, q.title))))); if (!reduced) [...panel.children].forEach((n, i) => n.animate([{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }], { duration: 380, delay: i * 50, fill: 'backwards', easing: 'cubic-bezier(.2,.8,.2,1)' })); };
  const pick = name => { prove(name); if (Q) Q.pick(name ? Q.names.indexOf(name) : -1); }; chips.forEach(b => b.addEventListener('click', () => pick(b.getAttribute('aria-pressed') === 'true' ? '' : b.dataset.skill))); prove(''); if (!Q) return;
  const under = e => Q.under(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight * 2 - 1)), H = Show.hooks, on = (id, h) => { H[id] = { ...H[id], ...h }; }; let turn = 0, grab = 0;
  const spin = { down() { grab = turn; }, drag(e, dx) { turn = grab + dx / innerWidth * 4; Q.turn = turn; } };
  on('about-start', { ...spin, enter() { Q.pick(-1); Q.burst = 0; }, frame(p) { Q.solve = smooth(.08, .78, p); Q.apart = 0; Q.burst = 0; } });
  on('about-skills', { ...spin, frame(p) { Q.solve = 1; Q.apart = smooth(0, .22, p); Q.burst = 0; if (p > .9 && Q.picked >= 0) pick(''); }, move(e) { const i = under(e); Q.hot = i; film.style.cursor = i >= 0 ? 'pointer' : ''; }, leave() { Q.hot = -1; film.style.cursor = ''; }, click(e) { const i = under(e); if (i >= 0) pick(i === Q.picked ? '' : Q.names[i]); } });
  on('about-school', { ...spin, enter() { pick(''); }, frame(p) { Q.solve = 1; Q.apart = 1; Q.burst = smooth(.04, .9, p); } });
})();
