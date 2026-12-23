/* early.js: runs in the page's head. Marks that scripts work, and starts fetching what the first screen needs. */
(function () {
  document.documentElement.classList.add('js');
  const early = (as, href, more) => document.head.append(Object.assign(document.createElement('link'), { rel: 'preload', as, href }, more));
  window.SMALL = innerWidth < 620 || innerHeight < 480;            // a phone, upright or on its side; a short laptop window is not one
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  if (location.protocol !== 'file:') for (const f of ['mona-wide', 'mona-sans']) early('font', `fonts/${f}.woff2`, { type: 'font/woff2', crossOrigin: '' });
})();
