/* type.js: reads the page's own words, letter by letter, exactly where the browser put them. */
(function () {
  'use strict';
  const ctx = document.createElement('canvas').getContext('2d');
  const Type = window.Type = {};
  Type.font = s => `${s.fontStyle} ${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;
  /* every visible letter under `roots`: { t, x, y (baseline), w, top, h, font, size, ink, word } in page pixels, relative to the window */
  Type.read = roots => {
    const out = []; let word = 0; const range = document.createRange();
    for (const root of roots) {
      const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      for (let node = walk.nextNode(); node; node = walk.nextNode()) {
        const s = getComputedStyle(node.parentElement); if (s.visibility === 'hidden' && !root.dataset.read) continue; const font = Type.font(s), size = parseFloat(s.fontSize), text = node.nodeValue; ctx.font = font; const m = ctx.measureText('Hg'), up = m.fontBoundingBoxAscent ?? size * .95, low = m.fontBoundingBoxDescent ?? size * .25;
        for (let i = 0; i < text.length; i++) {
          const t = text[i]; if (/\s/.test(t)) { word++; continue; } range.setStart(node, i); range.setEnd(node, i + 1); const r = range.getClientRects()[0]; if (!r || !r.width) continue;
          out.push({ t, x: r.left, w: r.width, top: r.top, h: r.height, y: r.top + (r.height - up - low) / 2 + up, font, size, ink: s.color, word, root });
        }
        word++;
      }
    }
    return out;
  };
  Type.paint = (c, letters, scale = 1, ox = 0, oy = 0) => { c.save(); c.scale(scale, scale); c.translate(-ox, -oy); c.textBaseline = 'alphabetic'; for (const l of letters) { c.font = l.font; c.fillStyle = l.ink; c.fillText(l.t, l.x, l.y); } c.restore(); };
})();
