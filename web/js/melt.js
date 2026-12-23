/* melt.js: the name lets go.
 *
 * Every letter is a small body made of particles, cut from the letter's own shape, so an S rolls like an S.
 * They fall, stack and can be thrown. Then they melt: the same particles stop holding hands and flow as liquid
 * metal, the metal rises, and below its surface is the next place.
 *   solids: position-based dynamics with shape matching (Mueller et al. 2005)
 *   liquid: double-density relaxation (Clavet et al. 2005)
 */
(function () {
  'use strict';
  const T = window.THREE, E = window.Engine; if (!T || !E) return;
  const { lerp, smooth, clamp } = E;
  const S = E.scenes.melt = { name: 'melt', ready: false, awake: false, level: 0, heat: 0, look: { bloom: .018, vignette: 0, grain: .008, exposure: 1, threshold: 1.6 } };
  const MAX = 5200; let n = 0, r = 5, bodies = [], letters = [], atlas = null, mesh, points, field, waves, wh, wv, waveData, W = 1, H = 1, acc = 0, held = null;
  const X = new Float32Array(MAX), Y = new Float32Array(MAX), PX = new Float32Array(MAX), PY = new Float32Array(MAX), VX = new Float32Array(MAX), VY = new Float32Array(MAX), QX = new Float32Array(MAX), QY = new Float32Array(MAX), B = new Int16Array(MAX), M = new Float32Array(MAX), GONE = new Uint8Array(MAX), RHO = new Float32Array(MAX), NEAR = new Float32Array(MAX);

  /* ---------- cutting letters into particles ---------- */
  const pad = document.createElement('canvas'), pc = pad.getContext('2d', { willReadFrequently: true });
  S.collect = () => {
    const root = document.querySelector('#top .hello'); W = E.W; H = E.H; const all = Type.read([...root.querySelectorAll('h1,h2,p')]); n = 0; bodies = []; const big = all.filter(l => /^H/.test(l.root.tagName)), size = big.length ? big[0].size : 80; r = clamp(size * .043, 2.6, 13);
    const groups = big.map(l => [l]), words = {}; all.filter(l => !/^H/.test(l.root.tagName)).forEach(l => { (words[l.word] = words[l.word] || []).push(l); }); groups.push(...Object.values(words));
    for (const g of groups) {
      const x0 = Math.min(...g.map(l => l.x)), x1 = Math.max(...g.map(l => l.x + l.w)), y0 = Math.min(...g.map(l => l.top)), y1 = Math.max(...g.map(l => l.top + l.h)), w = x1 - x0, h = y1 - y0, m = Math.ceil(r), solid = /^H/.test(g[0].root.tagName); pad.width = Math.ceil(w + m * 2); pad.height = Math.ceil(h + m * 2); Type.paint(pc, g.map(l => ({ ...l, ink: '#fff' })), 1, x0 - m, y0 - m); const px = pc.getImageData(0, 0, pad.width, pad.height).data, ink = (x, y) => { x = Math.round(x); y = Math.round(y); return x >= 0 && y >= 0 && x < pad.width && y < pad.height && px[(y * pad.width + x) * 4 + 3] > 90; };
      const gap = 2 * r * .93, first = n, b = { first, count: 0, x: 0, y: 0, a: 0, hx: 0, hy: 0, melt: 0, free: false, wait: 0, w: w + m * 2, h: h + m * 2, ox: 0, oy: 0, big: solid, ink: g[0].ink, home: 1 };
      if (solid) { for (let j = 0, y = r * .6; y < pad.height; y += gap * .866, j++) for (let x = r * .6 + (j & 1) * gap / 2; x < pad.width; x += gap) if (n < MAX && ink(x, y)) { X[n] = x0 - m + x; Y[n] = y0 - m + y; n++; } }
      else { const mid = g[0].y - g[0].size * .27, rows = g[0].size > r * 3.4 ? 2 : 1; for (let j = 0; j < rows; j++) for (let x = x0 + r * .9; x < x1 - r * .4 || x === x0 + r * .9; x += gap) if (n < MAX) { X[n] = Math.min(x, x1 - r * .6); Y[n] = mid + (j - (rows - 1) / 2) * gap; n++; } }
      b.count = n - first; if (!b.count) { X[n] = (x0 + x1) / 2; Y[n] = (y0 + y1) / 2; n++; b.count = 1; }
      let cx = 0, cy = 0; for (let i = first; i < n; i++) { cx += X[i]; cy += Y[i]; } cx /= b.count; cy /= b.count; b.x = b.hx = cx; b.y = b.hy = cy; b.ox = x0 - m - cx; b.oy = y0 - m - cy; b.src = [g, x0 - m, y0 - m];
      for (let i = first; i < n; i++) { QX[i] = X[i] - cx; QY[i] = Y[i] - cy; PX[i] = X[i]; PY[i] = Y[i]; VX[i] = VY[i] = 0; B[i] = bodies.length; M[i] = 0; GONE[i] = 0; } bodies.push(b);
    }
    sheet();
  };
  /* all letters on one sheet, as sharp as the screen */
  function sheet() {
    const k = E.ratio, width = Math.min(8192, Math.max(2048, Math.ceil(W * k * 1.2))); let x = 2, y = 2, row = 0; for (const b of bodies) { const w = Math.ceil(b.w * k), h = Math.ceil(b.h * k); if (x + w + 2 > width) { x = 2; y += row + 2; row = 0; } b.cell = [x, y, w, h]; x += w + 2; row = Math.max(row, h); }
    const c = document.createElement('canvas'); c.width = width; c.height = y + row + 2; const q = c.getContext('2d'); for (const b of bodies) { q.save(); q.translate(b.cell[0], b.cell[1]); Type.paint(q, b.src[0].map(l => ({ ...l, ink: '#fff' })), k, b.src[1], b.src[2]); q.restore(); const m = b.ink.match(/[\d.]+/g).map(Number); b.rgb = m.slice(0, 3).map(v => v / 255); }
    atlas && atlas.dispose(); atlas = new T.CanvasTexture(c); atlas.colorSpace = T.NoColorSpace; atlas.generateMipmaps = false; atlas.minFilter = T.LinearFilter; atlas.premultiplyAlpha = true; mesh.material.uniforms.t.value = atlas; mesh.material.uniforms.size.value.set(c.width, c.height);
    const g = mesh.geometry, N = bodies.length; g.setAttribute('position', new T.BufferAttribute(new Float32Array(N * 12), 3)); g.setAttribute('uv', new T.BufferAttribute(new Float32Array(N * 8), 2)); g.setAttribute('tone', new T.BufferAttribute(new Float32Array(N * 16), 4)); const idx = []; bodies.forEach((b, i) => { idx.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3); const [cx, cy, w, h] = b.cell; g.attributes.uv.array.set([cx, cy, cx + w, cy, cx, cy + h, cx + w, cy + h], i * 8); }); g.setIndex(idx); g.attributes.uv.needsUpdate = true;
  }

  /* ---------- physics ---------- */
  let head = new Int32Array(1), next = new Int32Array(MAX), cols = 1, rows = 1, cell = 10;
  function grid() { cell = r * 3.3; cols = Math.ceil(W / cell) + 4; rows = Math.ceil(H / cell) + 40; if (head.length < cols * rows) head = new Int32Array(cols * rows); head.fill(-1, 0, cols * rows); for (let i = 0; i < n; i++) { if (GONE[i]) continue; const c = clamp(Math.floor(X[i] / cell) + 2, 0, cols - 1), q = clamp(Math.floor(Y[i] / cell) + 36, 0, rows - 1), k = q * cols + c; next[i] = head[k]; head[k] = i; } }
  const FW = 256; const surface = x => { const k = clamp(x / W) * (FW - 1), i = Math.floor(k), f = k - i; return S.top + wh[i] * (1 - f) + wh[Math.min(FW - 1, i + 1)] * f; };
  const poke = (x, v, wide = 5) => { const c = Math.round(clamp(x / W) * (FW - 1)); for (let i = -wide; i <= wide; i++) if (c + i >= 0 && c + i < FW) wv[c + i] += v * Math.exp(-i * i / (wide * wide * .4)); };
  function pairs(first, reach, fn) { const c0 = clamp(Math.floor(X[first] / cell) + 2, 0, cols - 1), q0 = clamp(Math.floor(Y[first] / cell) + 36, 0, rows - 1), rr = reach * reach; for (let q = Math.max(0, q0 - 1); q <= Math.min(rows - 1, q0 + 1); q++) for (let c = Math.max(0, c0 - 1); c <= Math.min(cols - 1, c0 + 1); c++) for (let j = head[q * cols + c]; j !== -1; j = next[j]) if (j > first) { const dx = X[j] - X[first], dy = Y[j] - Y[first], d2 = dx * dx + dy * dy; if (d2 < rr) fn(j, dx, dy, Math.sqrt(d2) || 1e-3); } }

  function step(dt) {
    const g = 2300 * (H / 900), P = E.pointer, floorY = H + 2 - r, mouse = P.seen && !P.touch, mr = clamp(H * .05, 26, 60);
    for (const b of bodies) if (!b.free && b.wait > 0) { b.wait -= dt; if (b.wait <= 0) { b.free = true; const s = (Math.random() - .5) * 90, w = (Math.random() - .5) * 1.6; for (let i = b.first; i < b.first + b.count; i++) { VX[i] = s - w * QY[i]; VY[i] = w * QX[i]; } } }
    for (let i = 0; i < n; i++) { PX[i] = X[i]; PY[i] = Y[i]; if (GONE[i]) continue; const b = bodies[B[i]]; if (!b.free) continue; VY[i] += g * dt; const deep = Y[i] - surface(X[i]); if (deep > 0) { VY[i] -= g * dt * clamp(deep / 60) * 1.25; VX[i] *= .985; VY[i] *= .97; } X[i] += VX[i] * dt; Y[i] += VY[i] * dt; }
    // the hand: what you hold follows the cursor
    if (held && P.down && held.free) { const k = .25; for (let i = held.first; i < held.first + held.count; i++) { X[i] += (P.px + held.gx - held.x) * k; Y[i] += (P.py + held.gy - held.y) * k; } } else held = null;
    grid(); const R2 = 2 * r, hot = S.heat > 0;
    // liquid first: particles that have let go push and pull on each other
    if (hot) {
      const h = r * 3.2, d = dt * 60, rest = 3.4, k = .5 * r / 5, near = 1.15 * r / 5; for (let i = 0; i < n; i++) RHO[i] = NEAR[i] = 0;
      for (let i = 0; i < n; i++) if (!GONE[i] && M[i] > .3) pairs(i, h, (j, dx, dy, l) => { if (M[j] <= .3) return; const q = 1 - l / h, q2 = q * q; RHO[i] += q2; RHO[j] += q2; NEAR[i] += q2 * q; NEAR[j] += q2 * q; });
      for (let i = 0; i < n; i++) if (!GONE[i] && M[i] > .3) pairs(i, h, (j, dx, dy, l) => { if (M[j] <= .3) return; const q = 1 - l / h, w = Math.min(M[i], M[j]), a = d * d * w * ((k * (RHO[i] + RHO[j] - 2 * rest)) * q + near * (NEAR[i] + NEAR[j]) * q * q) * .5 / l; const ux = dx * a, uy = dy * a; X[i] -= ux; Y[i] -= uy; X[j] += ux; Y[j] += uy; });
    }
    for (let it = 0; it < 4; it++) {
      for (let i = 0; i < n; i++) {
        if (GONE[i]) continue; const bi = B[i], fi = bodies[bi].free;
        pairs(i, R2, (j, dx, dy, l) => {
          const bj = B[j]; if (bi === bj || (M[i] > .55 && M[j] > .55)) return; const fj = bodies[bj].free; if (!fi && !fj) return; const push = (R2 - l) / l, wi = fi ? 1 : 0, wj = fj ? 1 : 0, s = 1 / (wi + wj); let ux = dx * push, uy = dy * push;
          // friction: contact also resists sliding
          const tx = (X[i] - PX[i]) - (X[j] - PX[j]), ty = (Y[i] - PY[i]) - (Y[j] - PY[j]), nx = dx / l, ny = dy / l, dot = tx * nx + ty * ny, sx = (tx - dot * nx) * .32, sy = (ty - dot * ny) * .32; ux += sx; uy += sy;
          X[i] -= ux * wi * s; Y[i] -= uy * wi * s; X[j] += ux * wj * s; Y[j] += uy * wj * s;
        });
        if (!fi) continue;
        if (mouse && !held) { const dx = X[i] - P.px, dy = Y[i] - P.py, l = Math.hypot(dx, dy); if (l < mr + r && l > .01) { const p = (mr + r - l) / l * .5; X[i] += dx * p; Y[i] += dy * p; } }
        if (X[i] < r) { X[i] = r; } else if (X[i] > W - r) X[i] = W - r;
        if (Y[i] > floorY) { const slip = X[i] - PX[i]; Y[i] = floorY; X[i] -= slip * (M[i] > .5 ? .04 : .35); }
      }
      // each solid finds the turn that best explains where its particles went, and pulls them back into shape
      for (const b of bodies) {
        if (!b.free || b.melt >= 1 || b.count < 1) continue; let cx = 0, cy = 0; for (let i = b.first; i < b.first + b.count; i++) { cx += X[i]; cy += Y[i]; } cx /= b.count; cy /= b.count; let s = 0, c = 0; for (let i = b.first; i < b.first + b.count; i++) { const x = X[i] - cx, y = Y[i] - cy; c += QX[i] * x + QY[i] * y; s += QX[i] * y - QY[i] * x; } const a = b.count > 1 ? Math.atan2(s, c) : b.a, ca = Math.cos(a), sa = Math.sin(a), hold = Math.pow(1 - b.melt, 2.2); b.x = cx; b.y = cy; b.a = a;
        if (hold > .002) for (let i = b.first; i < b.first + b.count; i++) { X[i] += (cx + ca * QX[i] - sa * QY[i] - X[i]) * hold; Y[i] += (cy + sa * QX[i] + ca * QY[i] - Y[i]) * hold; }
      }
    }
    for (let i = 0; i < n; i++) {
      if (GONE[i] || !bodies[B[i]].free) continue; let vx = (X[i] - PX[i]) / dt, vy = (Y[i] - PY[i]) / dt; const sp = Math.hypot(vx, vy), top = 3200; if (sp > top) { vx *= top / sp; vy *= top / sp; } const hush = sp < 14 && M[i] < .5 ? .86 : .9985; VX[i] = vx * hush; VY[i] = vy * hush;
      // passing through the surface makes waves
      const was = PY[i] - surface(PX[i]), now = Y[i] - surface(X[i]); if (was < 0 && now >= 0 && S.top < H + 20) { poke(X[i], clamp(VY[i] * .010, -7, 11), 3); if (M[i] > .5) GONE[i] = 1; } if (now > 90 + r && M[i] > .5) GONE[i] = 1;
    }
  }
  function water(dt) {
    const k = Math.min(1, dt * 60); for (let s = 0; s < 3; s++) { for (let i = 0; i < FW; i++) { const l = wh[Math.max(0, i - 1)], q = wh[Math.min(FW - 1, i + 1)]; wv[i] += ((l + q - 2 * wh[i]) * .24 - wh[i] * .0035) * k; wv[i] *= 1 - .010 * k; } for (let i = 0; i < FW; i++) wh[i] = clamp(wh[i] + wv[i] * k, -H * .16, H * .16); }
    for (let i = 0; i < FW; i++) waveData[i * 4] = wh[i]; waves.needsUpdate = true;
  }

  /* ---------- pictures ---------- */
  S.build = () => {
    S.scene = new T.Scene(); S.camera = new T.OrthographicCamera(0, 1, 0, 1, -10, 10); wh = new Float32Array(FW); wv = new Float32Array(FW); waveData = new Float32Array(FW * 4); waves = new T.DataTexture(waveData, FW, 1, T.RGBAFormat, T.FloatType); waves.minFilter = waves.magFilter = T.NearestFilter; waves.needsUpdate = true;
    mesh = new T.Mesh(new T.BufferGeometry(), new T.ShaderMaterial({ transparent: true, depthTest: false, side: T.DoubleSide, blending: T.CustomBlending, blendEquation: T.MaxEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor, uniforms: { t: { value: null }, size: { value: new T.Vector2(1, 1) } }, vertexShader: 'attribute vec4 tone; varying vec2 q; varying vec4 c; uniform vec2 size; void main(){ q=vec2(uv.x/size.x,1.-uv.y/size.y); c=tone; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: E.showsGLSL + 'varying vec2 q; varying vec4 c; uniform sampler2D t; void main(){ float a=texture2D(t,q).a*c.a; if(a<.004)discard; gl_FragColor=vec4(shows(c.rgb*a),1.); }' })); mesh.frustumCulled = false; S.scene.add(mesh);
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(MAX * 3), 3).setUsage(T.DynamicDrawUsage)); points = new T.Points(g, new T.ShaderMaterial({ transparent: true, depthTest: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendEquation: T.AddEquation, uniforms: { px: { value: 20 } }, vertexShader: 'uniform float px; varying float w; void main(){ w=position.z; gl_Position=projectionMatrix*modelViewMatrix*vec4(position.xy,0.,1.); gl_PointSize=px; }', fragmentShader: 'varying float w; void main(){ vec2 d=gl_PointCoord*2.-1.; float q=max(0.,1.-dot(d,d)); gl_FragColor=vec4(q*q*q*w,0.,0.,1.); }' })); points.frustumCulled = false; S.fieldScene = new T.Scene(); S.fieldScene.add(points);
    const mix = E.mixes.liquid = E.pass(`uniform sampler2D a,b,field,waves; uniform vec2 res; uniform float k,time,top,ratio,opened,next; uniform vec2 light;
      float wave(float x){ float q=clamp(x,0.,1.)*255., i=floor(q); return mix(texelFetch(waves,ivec2(int(i),0),0).r,texelFetch(waves,ivec2(min(255,int(i)+1),0),0).r,q-i); }
      float F(vec2 p){ vec2 px=1./vec2(textureSize(field,0)); vec2 u=p*vec2(textureSize(field,0))-.5, f=fract(u); vec2 w0=f*f*(3.-2.*f); vec2 q=(floor(u)+w0+.5)*px; float s=texture(field,q).r; float y=(1.-p.y)*res.y/ratio, d=y-top-wave(p.x)-sin(p.x*9.+time*1.1)*2.2*opened; return s+smoothstep(-16.,22.,d)*1.7; }
      float h1(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
      float n1(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*f*(f*(f*6.-15.)+10.); return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y); }
      /* slow folds in the body of the metal: noise that is carried along by more noise */
      float folds(vec2 p){ vec2 q=vec2(n1(p*.9+vec2(0.,time*.10)),n1(p*.9+vec2(5.2,-time*.08))); return n1(p*vec2(.8,1.5)+q*2.2+vec2(time*.05,0.))*.75+n1(p*2.1+q*1.6)*.25; }
      /* the studio this metal reflects: a tall soft lamp, a thin one, and the dark */
      vec3 room(vec3 n){ vec3 e=reflect(vec3(0.,0.,-1.),n); float s=smoothstep(.28,.62,e.y)*(1.-smoothstep(.80,.97,e.y)); float side=smoothstep(.55,.66,e.x)*(1.-smoothstep(.80,.92,e.x)); float left=smoothstep(.42,.60,-e.x)*(1.-smoothstep(.86,.98,-e.x)); float spot=pow(max(0.,dot(e,normalize(vec3(light*1.2+vec2(.12,.42),.62)))),34.)*(1.-smoothstep(.93,.995,e.z)); return vec3(.020,.022,.026)+vec3(1.,1.02,1.06)*s*1.15+vec3(1.,.93,.86)*side*.85+vec3(.80,.90,1.)*left*.55+vec3(1.)*spot*1.6+vec3(.10,.11,.13)*smoothstep(-.2,-.9,e.y); }
      void main(){ vec3 under=texture(a,v).rgb; vec2 px=1.4/res*max(ratio,1.); float f=F(v), T=.46; float gx=F(v+vec2(px.x,0.))-F(v-vec2(px.x,0.)), gy=F(v+vec2(0.,px.y))-F(v-vec2(0.,px.y)); float w=max(fwidth(f),.004), m=smoothstep(T-w,T+w,f);
        if(m<=0.){ o=vec4(under,1.); return; }
        float y=(1.-v.y)*res.y/ratio, deep=y-top-wave(v.x), up=clamp((f-T)*1.15,0.,1.); vec2 slope=vec2(gx,gy)/(2.*1.4*max(ratio,1.))*ratio; vec3 n=normalize(vec3(-slope*mix(15.,7.,up),mix(.10,1.,sqrt(up))));
        float body=smoothstep(0.,70.,deep); if(body>0.){ vec2 s=vec2(v.x*res.x/res.y,v.y+top/res.y*ratio*.35)*2.3; float e=.012, f0=folds(s); vec2 d=vec2(folds(s+vec2(e,0.))-f0,folds(s+vec2(0.,e))-f0)/e; float x=wave(v.x+.004)-wave(v.x-.004); n=normalize(n+vec3(-d*.62-vec2(x*.05,0.)*exp(-deep/160.),0.)*body); }
        vec3 metal=room(n); float rim=pow(1.-n.z,3.); metal+=vec3(.7,.8,1.)*rim*.35;
        float clear=smoothstep(30.,.34*res.y/ratio,deep)*next; vec2 bend=n.xy*.13*(1.-smoothstep(.10*res.y/ratio,.75*res.y/ratio,deep)); bend+=vec2(sin(v.y*40.+time*2.),cos(v.x*34.-time*1.7))*.0016*(1.-smoothstep(120.,700.,deep)); vec3 below=texture(b,clamp(v+bend,.001,.999)).rgb*(1.+.35*exp(-max(deep,0.)/70.)); vec3 c=mix(metal,below,clear); o=vec4(mix(under,c,m),1.); }`,
      { a: { value: null }, b: { value: null }, field: { value: null }, waves: { value: waves }, res: { value: new T.Vector2() }, k: { value: 0 }, time: { value: 0 }, top: { value: 1e4 }, ratio: { value: 1 }, opened: { value: 0 }, next: { value: 0 }, light: { value: new T.Vector2() } });
    mix.always = true; mix.prepare = () => { const u = mix.uniforms; u.field.value = field.texture; u.res.value.set(E.w, E.h); u.time.value = E.time; u.top.value = S.top; u.ratio.value = E.ratio; u.opened.value = smooth(0, .1, S.level); u.next.value = S.hasNext ? 1 : 0; u.light.value.set(E.pointer.x, E.pointer.y); };
    S.ready = true; S.size(E.W, E.H);
  };
  S.size = (w = E.W, h = E.H) => { const same = w === W && h === H; W = w; H = h; const c = S.camera; c.left = 0; c.right = W; c.top = 0; c.bottom = H; c.updateProjectionMatrix(); field && field.dispose(); field = E.target(Math.max(320, E.w / 2), Math.max(200, E.h / 2)); points.material.uniforms.px.value = 1; if (S.awake) { if (same) { sheet(); place(); } else S.rest(); } };
  S.before = () => { const g = E.gl, a = points.geometry.attributes.position, arr = a.array; let c = 0; if (S.heat > 0) for (let i = 0; i < n; i++) if (!GONE[i] && M[i] > .02) { arr[c * 3] = X[i]; arr[c * 3 + 1] = Y[i]; arr[c * 3 + 2] = smooth(.05, .5, M[i]) * .62; c++; } points.geometry.setDrawRange(0, c); a.needsUpdate = true; points.material.uniforms.px.value = r * 5.6 * field.width / W; g.setRenderTarget(field); g.setClearColor(0, 0); g.clear(); if (c) g.render(S.fieldScene, S.camera); g.setClearColor(0, 1); };

  const place = () => { const p = mesh.geometry.attributes.position.array, t = mesh.geometry.attributes.tone.array; bodies.forEach((b, i) => { const ca = Math.cos(b.a), sa = Math.sin(b.a), x0 = b.ox, y0 = b.oy, x1 = x0 + b.cell[2] / E.ratio, y1 = y0 + b.cell[3] / E.ratio, a = 1 - smooth(.12, .5, b.melt); [[x0, y0], [x1, y0], [x0, y1], [x1, y1]].forEach(([x, y], k) => { const o = i * 12 + k * 3; p[o] = b.x + ca * x - sa * y; p[o + 1] = b.y + sa * x + ca * y; p[o + 2] = 0; t.set([...b.rgb, a], i * 16 + k * 4); }); }); mesh.geometry.attributes.position.needsUpdate = true; mesh.geometry.attributes.tone.needsUpdate = true; };

  /* ---------- the story: hold, let go, melt, rise; and all of it backwards ---------- */
  S.top = 1e4;
  S.wake = () => { if (S.awake) return; S.collect(); S.awake = true; S.calm = false; place(); S.onwake && S.onwake(); };
  S.rest = () => { S.awake = false; held = null; bodies = []; n = 0; S.heat = 0; S.onrest && S.onrest(); };
  S.drop = b => { if (!b.free && !(b.wait > 0)) b.wait = .001; };
  S.fall = from => { bodies.forEach(b => { if (!b.free && !(b.wait > 0)) b.wait = .02 + Math.abs(b.hx - (from ?? W / 2)) / W * .55 + (b.big ? Math.random() * .16 : .10 + Math.random() * .3); }); };
  S.at = (x, y) => { let best = null, d = 1e9; for (let i = 0; i < n; i++) { if (GONE[i]) continue; const q = (X[i] - x) ** 2 + (Y[i] - y) ** 2; if (q < d) { d = q; best = bodies[B[i]]; } } return d < (r * 4) ** 2 ? best : null; };
  S.grab = (x, y) => { const b = S.at(x, y); if (b) { if (!b.free) S.drop(b); held = b; b.gx = b.x - x; b.gy = b.y - y; } return b; };
  /* home: 0 loose, 1 back in the sentence */
  S.update = (dt, time) => {
    if (!S.awake) return; const h = H + 40 - S.level * (H + 130); S.top = S.level > 0 || S.heat > .4 ? h : 1e4; if (S.top < 1e4 && S.lastTop !== undefined && Math.abs(S.top - S.lastTop) < H) { const v = S.lastTop - S.top; if (Math.abs(v) > .4) for (let i = 0; i < 3; i++) poke(Math.random() * W, clamp(v * (Math.random() - .5) * .34, -4, 4), 10); } S.lastTop = S.top < 1e4 ? S.top : undefined;
    if (S.returning) { let far = 0; const k = 1 - Math.exp(-dt * 7.5); for (const b of bodies) { b.melt = lerp(b.melt, 0, k * 1.4); b.x = lerp(b.x, b.hx, k); b.y = lerp(b.y, b.hy, k); let a = Math.atan2(Math.sin(b.a), Math.cos(b.a)); b.a = lerp(a, 0, k); b.free = false; b.wait = 0; far = Math.max(far, Math.abs(b.x - b.hx) + Math.abs(b.y - b.hy) + Math.abs(b.a) * 60 + b.melt * 40); const ca = Math.cos(b.a), sa = Math.sin(b.a); for (let i = b.first; i < b.first + b.count; i++) { X[i] = b.x + ca * QX[i] - sa * QY[i]; Y[i] = b.y + sa * QX[i] + ca * QY[i]; VX[i] = VY[i] = 0; GONE[i] = 0; M[i] = b.melt; } } place(); if (far < .35) { S.returning = false; S.rest(); } return; }
    // heat arrives from below: what lies lowest melts first
    if (S.heat > 0) for (const b of bodies) { const want = clamp(S.heat * 1.9 - .9 * clamp(1 - b.y / H)), k = 1 - Math.exp(-dt * 2.6); if (b.free) b.melt = b.melt + (want - b.melt) * k; if (b.melt > .985) b.melt = 1; for (let i = b.first; i < b.first + b.count; i++) M[i] = b.melt; }
    acc = Math.min(acc + dt, 1 / 24); const sub = 1 / 120; while (acc >= sub) { step(sub); acc -= sub; } water(dt); const P = E.pointer; if (P.seen && !P.touch && S.top < H) { const s = surface(P.px); if (Math.abs(P.py - s) < 50) poke(P.px, clamp((P.py - (S.lastPy ?? P.py)) * .10, -3, 3), 6); } S.lastPy = P.py; place();
  };
  S.loose = () => bodies.some(b => b.free || b.wait > 0 || b.melt > .02);
  S.count = () => ({ bodies: bodies.length, particles: n, left: Array.from(GONE.subarray(0, n)).filter(v => !v).length, r });
})();
