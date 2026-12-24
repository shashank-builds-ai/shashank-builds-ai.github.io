/* py.js
 * Runs Shashank's Python packages inside the visitor's browser.
 *
 * CPython (compiled to WebAssembly by the Pyodide project) starts in a worker,
 * so the page stays smooth while Python works. If it cannot start, every demo
 * keeps playing its recorded run and says so.
 */
(function () {
  'use strict';
  // {base, own, bytes, lock}: a CDN, or the site's own python/ folder when tools/python_runtime.py has filled it
  const SOURCE = Object.assign({}, window.SITE.python, { base: new URL(window.SITE.python.base, document.baseURI).href, meaning: new URL('data/meaning.bin', document.baseURI).href });

  // this function's source becomes the worker; it shares nothing with the page
  function worker() {
    let py, page, source, gatewayReady = false, seen = 0;
    const say = (type, data) => self.postMessage(Object.assign({ type }, data));
    const plain = self.fetch.bind(self);
    self.fetch = async (url, init) => {                     // count bytes as they arrive
      const r = await plain(url, init);
      if (!r.body || !r.ok) return r;
      const count = new TransformStream({ transform(chunk, out) { seen += chunk.byteLength; say('bytes', { seen }); out.enqueue(chunk); } });
      return new Response(r.body.pipeThrough(count), { status: r.status, headers: r.headers });
    };
    const quiet = { messageCallback() {}, errorCallback() {} }, SITE_PACKAGES = '/lib/python3.13/site-packages/';
    async function get(name, as) { const r = await self.fetch(source.base + name); if (!r.ok) throw new Error(`${name} did not load`); return r[as](); }
    function put(FS, root, files) {
      for (const [path, data] of Object.entries(files)) { FS.mkdirTree((root + path).replace(/\/[^/]*$/, '')); FS.writeFile(root + path, data); }
    }
    // from a CDN, Pyodide unpacks its own archives. From the site's own folder, the library arrives as
    // readable source and is written into place before Python starts.
    async function start() {
      self.importScripts(source.base + 'pyodide.js');
      if (!source.own) { py = await self.loadPyodide({ indexURL: source.base }); return py.loadPackage(['sqlite3'], quiet); }
      const library = get('library.json', 'json'), sqlite = get('_sqlite3.wasm', 'arrayBuffer');
      py = await self.loadPyodide({
        indexURL: source.base, lockFileContents: source.lock, stdLibURL: URL.createObjectURL(new Blob([])),
        async fsInit(FS) { put(FS, '/lib/python3.13/', await library); put(FS, SITE_PACKAGES, { '_sqlite3.so': new Uint8Array(await sqlite) }); }
      });
    }
    async function addPydantic() {
      if (!source.own) return py.loadPackage(['pydantic'], quiet);
      const [code, core] = await Promise.all([get('pydantic.json', 'json'), get('_pydantic_core.wasm', 'arrayBuffer')]);
      put(py.FS, SITE_PACKAGES, code); put(py.FS, SITE_PACKAGES, { 'pydantic_core/_pydantic_core.cpython-313-wasm32-emscripten.so': new Uint8Array(core) });
      py.runPython('import importlib; importlib.invalidate_caches()');
    }
    async function boot({ files, documents }) {
      // the table that helps the agent with wording nobody expected; it still answers without it
      const meaning = self.fetch(source.meaning).then(r => r.ok ? r.arrayBuffer() : null).catch(() => null);
      await start();
      const root = '/home/pyodide/site/', table = await meaning;
      put(py.FS, root, files); if (table) put(py.FS, root, { 'meaning.bin': new Uint8Array(table) });
      py.runPython(`import sys; sys.path.insert(0, ${JSON.stringify(root)})`);
      page = py.pyimport('page');
      say('ready', { about: JSON.parse(page.start(documents, text => say('event', { event: JSON.parse(text) }))) });
    }
    self.onmessage = async ({ data }) => {
      if (data.type === 'boot') { source = data.source; try { await boot(data); } catch (e) { say('failed', { message: String(e && e.message || e) }); } return; }
      const started = performance.now();
      try {
        if (data.name === 'gateway' && !gatewayReady) { await addPydantic(); gatewayReady = true; }
        const text = await page.call(data.name, JSON.stringify(data.args || {}));
        say('result', { id: data.id, value: JSON.parse(text), ms: performance.now() - started });
      } catch (e) { say('error', { id: data.id, message: String(e && e.message || e).trim().split('\n').pop() }); }
    };
  }

  const listeners = new Set(), waiting = new Map(), eventTaps = new Set();
  let w = null, next = 1;
  const Py = {
    state: 'idle', progress: 0, about: null, reason: '',
    /* fn(Py) now and on every change */
    watch(fn) { listeners.add(fn); fn(Py); return () => listeners.delete(fn); },
    /* fn(event) for each line the agent writes to its audit trail */
    tap(fn) { eventTaps.add(fn); return () => eventTaps.delete(fn); },
    get live() { return Py.state === 'ready'; },
    boot() {
      if (Py.state !== 'idle') return;
      set('loading');
      try {
        w = new Worker(URL.createObjectURL(new Blob([`(${worker})()`], { type: 'text/javascript' })));
      } catch (e) { return fail('this browser blocked the worker'); }
      w.onerror = e => { e.preventDefault(); if (Py.state === 'loading') fail(e.message || 'the worker could not start'); };
      w.onmessage = ({ data }) => {
        if (data.type === 'bytes') { Py.progress = Math.min(.97, data.seen / SOURCE.bytes); tell(); }
        else if (data.type === 'ready') { Py.about = data.about; Py.progress = 1; set('ready'); }
        else if (data.type === 'failed') fail(data.message);
        else if (data.type === 'event') eventTaps.forEach(fn => fn(data.event));
        else { const job = waiting.get(data.id); if (!job) return; waiting.delete(data.id); data.type === 'result' ? job.resolve({ value: data.value, ms: data.ms }) : job.reject(new Error(data.message)); }
      };
      w.postMessage({ type: 'boot', source: SOURCE, files: window.SITE.runtime, documents: JSON.stringify(window.SITE.documents) });
    },
    /* resolves to {value, ms}; rejects if Python is not running */
    call(name, args) {
      if (!Py.live) return Promise.reject(new Error('Python is not running'));
      return new Promise((resolve, reject) => { const id = next++; waiting.set(id, { resolve, reject }); w.postMessage({ type: 'call', id, name, args }); });
    }
  };
  function tell() { listeners.forEach(fn => fn(Py)); }
  function set(state) { Py.state = state; tell(); }
  function fail(reason) { Py.reason = reason; if (w) w.terminate(); set('failed'); }
  window.Py = Py;
})();
