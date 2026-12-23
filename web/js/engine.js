/* engine.js: one canvas behind the whole page.
 *
 * Every scene is real geometry, drawn in high dynamic range at the screen's own
 * resolution, so an edge is sharp on a phone and on an 8K monitor. If the machine
 * cannot keep up, the picture gets a little smaller before anything else changes.
 */
(function () {
  'use strict';
  const T = window.THREE, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, k) => a + (b - a) * k, smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
  const canvas = document.getElementById('film'), reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const E = window.Engine = { on: false, canvas, scenes: {}, W: 1, H: 1, ratio: 1, scale: 1, time: 0, reduced, pointer: { x: 0, y: 0, vx: 0, vy: 0, px: 0, py: 0, down: false, seen: false }, clamp, lerp, smooth, stats: {} };

  /* ---------- passes over the whole picture ---------- */
  const VERT = 'out vec2 v; void main(){ v=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(v*2.-1.,0.,1.); }';
  const pass = (frag, uniforms) => { const m = new T.RawShaderMaterial({ glslVersion: T.GLSL3, vertexShader: 'precision highp float;\n' + VERT, fragmentShader: 'precision highp float;\nin vec2 v; out vec4 o;\n' + frag, uniforms, depthTest: false, depthWrite: false }); return m; };
  const tri = new T.BufferGeometry(); tri.setAttribute('position', new T.BufferAttribute(new Float32Array(9), 3));
  const quad = new T.Mesh(tri, null), flat = new T.Scene(), eye = new T.Camera(); quad.frustumCulled = false; flat.add(quad);
  E.pass = pass; E.blit = (material, target) => { quad.material = material; E.gl.setRenderTarget(target); E.gl.render(flat, eye); };

  const down = pass(`uniform sampler2D t; uniform vec2 px; uniform float first;
    vec3 s(vec2 d){ vec3 c=texture(t,v+d*px).rgb; if(first>0.){ if(!(c.r<6e4&&c.g<6e4&&c.b<6e4)) c=vec3(0.); float l=max(c.r,max(c.g,c.b)); c*=max(0.,l-first)/max(l,1e-4); c=min(c,vec3(40.)); c/=1.+max(c.r,max(c.g,c.b))*.12; } return c; }
    void main(){ vec3 a=s(vec2(0.))*4.+s(vec2(-1.,-1.))+s(vec2(1.,-1.))+s(vec2(-1.,1.))+s(vec2(1.,1.)); vec3 b=s(vec2(-2.,0.))+s(vec2(2.,0.))+s(vec2(0.,-2.))+s(vec2(0.,2.)); o=vec4((a+b*.5)/10.,1.); }`, { t: { value: null }, px: { value: new T.Vector2() }, first: { value: 0 } });
  const up = pass(`uniform sampler2D t,own; uniform vec2 px; uniform float mixin;
    void main(){ vec3 c=vec3(0.); for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ float w=float((2-abs(x))*(2-abs(y))); c+=texture(t,v+vec2(x,y)*px).rgb*w; } o=vec4(texture(own,v).rgb+c/16.*mixin,1.); }`, { t: { value: null }, own: { value: null }, px: { value: new T.Vector2() }, mixin: { value: .85 } });
  const last = pass(`uniform sampler2D t,glow; uniform vec2 res; uniform float time,bloom,vignette,exposure,dim,grain;
    float h(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
    vec3 curve(vec3 x){ const mat3 a=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777), b=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602); x=a*x; x=(x*(x+.0245786)-.000090537)/(x*(.983729*x+.4329510)+.238081); return clamp(b*x,0.,1.); }
    void main(){ vec3 c=texture(t,v).rgb; if(!(c.r<6e4&&c.g<6e4&&c.b<6e4)) c=vec3(0.); c+=texture(glow,v).rgb*bloom; vec2 q=(v-.5)*vec2(res.x/res.y,1.); c*=1.-vignette*smoothstep(.25,1.15,length(q)); c=curve(c*exposure*1.55); c=pow(max(c,0.),vec3(1./2.2))*dim;
      float n=h(gl_FragCoord.xy+fract(time)*61.)+h(gl_FragCoord.xy*1.7+fract(time*1.3)*47.)-1.; o=vec4(c+n*(1./255.+grain*(1.-c)*.5),1.); }`,
    { t: { value: null }, glow: { value: null }, res: { value: new T.Vector2() }, time: { value: 0 }, bloom: { value: .06 }, vignette: { value: .3 }, exposure: { value: 1 }, dim: { value: 1 }, grain: { value: .012 } });
  /* ---------- the canvas ---------- */
  let rt = {}, chain = [], drawn = false; const sharp = () => ({ samples: E.ratio >= 1.9 ? Math.min(2, E.samples) : E.samples, depthBuffer: true }), plain = { type: T.UnsignedByteType };
  const target = (w, h, o = {}) => new T.WebGLRenderTarget(Math.max(1, w | 0), Math.max(1, h | 0), { type: T.HalfFloatType, minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false, ...o }); E.target = target;
  E.start = () => {
    if (!T || !canvas) return false;
    try { E.gl = new T.WebGLRenderer({ canvas, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance', failIfMajorPerformanceCaveat: false }); } catch (e) { console.warn('No 3D here:', e.message); return false; }
    const g = E.gl.getContext(); if (!g.getExtension('EXT_color_buffer_float') && !g.getExtension('EXT_color_buffer_half_float')) return false;
    E.gl.toneMapping = T.NoToneMapping; E.gl.outputColorSpace = T.LinearSRGBColorSpace; E.gl.autoClear = true; E.gl.setClearColor(0x000000, 1); E.gl.shadowMap.enabled = true; E.gl.shadowMap.type = T.PCFShadowMap; E.gl.info.autoReset = false;
    E.samples = Math.min(4, E.gl.capabilities.maxSamples || 4); E.sharp = E.gl.capabilities.getMaxAnisotropy(); T.RectAreaLightUniformsLib.init(); E.on = true; E.size(); return true;
  };
  E.size = () => {
    if (!E.on) return; const W = E.W = innerWidth, H = E.H = canvas.clientHeight || innerHeight, own = window.devicePixelRatio || 1;
    // an ordinary screen gets extra detail, drawn larger and shrunk; a dense one is drawn dot for dot
    const want = own < 1.5 ? own * 1.5 : own; E.ratio = Math.min(want * E.scale, Math.sqrt(33.2e6 / (W * H)));
    E.gl.setPixelRatio(E.ratio); E.gl.setSize(W, H, false); const w = E.w = Math.floor(W * E.ratio), h = E.h = Math.floor(H * E.ratio);
    for (const k in rt) rt[k].dispose(); chain.forEach(c => { c.a.dispose(); c.b.dispose(); }); chain = []; drawn = false;
    rt = { a: target(w, h, sharp()), left: target(w, h, plain), next: target(w, h, plain), tiny: target(48, 27, sharp()) };
    for (let i = 1; i <= 6; i++) { const f = 1 << i; chain.push({ a: target(w / f, h / f), b: target(w / f, h / f) }); }
    for (const n in E.scenes) { const S = E.scenes[n]; if (S.ready && S.size) S.size(W, H); }
  };

  /* ---------- floors that reflect: draw the scene from below the floor, then read it back ---------- */
  E.mirror = (S, y, hide) => {
    const w = E.w >> 1, h = E.h >> 1; if (!E.glass || E.glass.width !== w || E.glass.height !== h) { E.glass && E.glass.dispose(); E.glass = target(w, h, { depthBuffer: true, samples: 2, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter }); } S.glass = E.glass; S.twin = S.twin || new T.PerspectiveCamera(); S.glassMatrix = S.glassMatrix || new T.Matrix4();
    const c = S.camera, u = S.twin; c.updateMatrixWorld(); const p = new T.Vector3().setFromMatrixPosition(c.matrixWorld), d = new T.Vector3(0, 0, -1).transformDirection(c.matrixWorld), n = new T.Vector3(0, 1, 0).transformDirection(c.matrixWorld);
    u.position.set(p.x, 2 * y - p.y, p.z); u.up.set(n.x, -n.y, n.z).negate(); u.lookAt(p.x + d.x, 2 * y - p.y - d.y, p.z + d.z); u.near = c.near; u.far = c.far; u.projectionMatrix.copy(c.projectionMatrix); u.projectionMatrixInverse.copy(c.projectionMatrixInverse); u.updateMatrixWorld();
    S.glassMatrix.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(u.projectionMatrix).multiply(u.matrixWorldInverse);
    hide.forEach(o => { o.visible = false; }); E.gl.setRenderTarget(S.glass); E.gl.clear(); E.gl.render(S.scene, u); hide.forEach(o => { o.visible = true; });
  };

  /* ---------- a frame: one scene, or two with something in between ---------- */
  const mixes = E.mixes = {};
  mixes.fade = pass('uniform sampler2D a,b; uniform float k; void main(){ o=vec4(mix(texture(a,v).rgb,texture(b,v).rgb,smoothstep(0.,1.,k)),1.); }', { a: { value: null }, b: { value: null }, k: { value: 0 } });
  /* one page over another. Both are finished pictures, so neither changes while it moves. `edge` is where the upper page begins and
   * `drop` how far the lower one has moved back, in the screen's own pixels; `deep` is the shadow between them and the light on the edge */
  const sheets = pass(`uniform sampler2D high,low; uniform vec2 res; uniform float edge,drop,light,bend,deep,px;
    void main(){ vec2 p=vec2(v.x,1.-v.y)*res, q=vec2(bend-min(p.x,res.x-p.x),bend-(p.y-edge)); float d=q.x>0.&&q.y>0.?length(q)-bend:edge-p.y;
      vec3 L=texture(low,vec2(v.x,v.y-drop/res.y)).rgb*light*(1.-.6*deep*exp(-max(d,0.)/(res.y*.08))), H=texture(high,vec2(v.x,v.y+edge/res.y)).rgb+.20*deep*exp(-max(-d,0.)/(.9*px));
      o=vec4(mix(L,H,clamp(.5-d,0.,1.)),1.); }`, { high: { value: null }, low: { value: null }, res: { value: new T.Vector2() }, edge: { value: 0 }, drop: { value: 0 }, light: { value: 1 }, bend: { value: 0 }, deep: { value: 0 }, px: { value: 1 } });
  const paint = (S, to) => { if (S.before) S.before(E.gl); E.gl.setRenderTarget(to); E.gl.setClearColor(S.back || 0x000000, 1); E.gl.clear(); E.gl.render(S.scene, S.camera); };
  E.draw = (one, two, k, look, to) => {
    if (E.skip) return; const g = E.gl; g.info.reset(); let now = rt.a.texture; paint(one, rt.a);
    if (two) { rt.b = rt.b || target(E.w, E.h, sharp()); rt.m = rt.m || target(E.w, E.h); paint(two, rt.b); const m = mixes.fade; m.uniforms.a.value = rt.a.texture; m.uniforms.b.value = rt.b.texture; m.uniforms.k.value = k; E.blit(m, rt.m); now = rt.m.texture; }
    const L = look || {}; let from = now, pw = E.w, ph = E.h;
    chain.forEach((c, i) => { down.uniforms.t.value = from; down.uniforms.px.value.set(1 / pw, 1 / ph); down.uniforms.first.value = i ? 0 : (L.threshold ?? 1.1); E.blit(down, c.a); from = c.a.texture; pw = c.a.width; ph = c.a.height; });
    for (let i = chain.length - 2; i >= 0; i--) { const c = chain[i], n = chain[i + 1], deep = i === chain.length - 2 ? n.a : n.b; up.uniforms.t.value = deep.texture; up.uniforms.own.value = c.a.texture; up.uniforms.px.value.set(1 / deep.width, 1 / deep.height); up.uniforms.mixin.value = .9; E.blit(up, c.b); }
    const u = last.uniforms; u.t.value = now; u.glow.value = chain[0].b.texture; u.res.value.set(E.w, E.h); u.time.value = E.time; u.bloom.value = L.bloom ?? .06; u.vignette.value = L.vignette ?? .3; u.exposure.value = L.exposure ?? 1; u.dim.value = L.dim ?? 1; u.grain.value = L.grain ?? .012; E.blit(last, to ? rt[to] : null); drawn = true;
    E.stats = { calls: g.info.render.calls, triangles: g.info.render.triangles, pixels: E.w * E.h };
  };

  E.black = to => { if (E.skip) return; E.gl.setRenderTarget(to ? rt[to] : null); E.gl.setClearColor(0, 1); E.gl.clear(); drawn = false; };
  /* the picture on the screen becomes the page that leaves. Its last pass runs once more, so it is the same to the pixel */
  E.keep = S => { const skip = E.skip; E.skip = false; if (!S) E.black('left'); else if (drawn) E.blit(last, rt.left); else E.draw(S, null, 0, S.look, 'left'); E.skip = skip; };
  E.sheets = (high, low, edge, drop, light, bend, deep) => { if (E.skip) return; const u = sheets.uniforms; u.high.value = rt[high].texture; u.low.value = rt[low].texture; u.res.value.set(E.w, E.h); Object.entries({ edge, drop, light, bend, deep, px: E.ratio }).forEach(([k, x]) => { u[k].value = x; }); E.blit(sheets, null); };
  /* the picture that was kept gives way to the live one */
  E.wake = k => { if (E.skip) return; const u = mixes.fade.uniforms; u.a.value = rt.left.texture; u.b.value = rt.next.texture; u.k.value = k; E.blit(mixes.fade, null); };
  /* run every pass once, in the dark, before it is needed. The first run is the slow one, and it is slow again for each kind of target */
  E.ready = () => { E.black('left'); for (const [m, to] of [[sheets, null], [mixes.fade, null], [last, rt.next]]) { for (const k of ['high', 'low', 'a', 'b', 't', 'glow']) if (m.uniforms[k]) m.uniforms[k].value = rt.left.texture; E.blit(m, to); } E.black('next'); E.gl.setRenderTarget(null); };

  /* get a scene onto the graphics card before anyone sees it: compile without blocking, then draw it once, tiny, into the same kind of target as the real one */
  E.warm = async S => { try { await E.gl.compileAsync(S.scene, S.camera); } catch (e) { /* older browsers compile on first use */ } const g = E.gl; S.before && S.before(g); g.setRenderTarget(rt.tiny); g.clear(); g.render(S.scene, S.camera); g.setRenderTarget(null); S.live = true; };
  /* and once at full size where nobody sees it, so that its first turn starts at once */
  E.meet = S => { E.draw(S, null, 0, S.look, 'next'); drawn = false; };
  /* hand a scene's memory back; it returns by itself the next time the scene is drawn */
  E.sleep = S => { S.scene.traverse(o => { if (o.geometry) o.geometry.dispose(); const m = o.material; if (m) for (const k of ['map', 'emissiveMap']) if (m[k]) m[k].dispose(); if (m && m.uniforms) for (const k in m.uniforms) { const v = m.uniforms[k].value; if (v && v.isTexture && !v.isRenderTargetTexture) v.dispose(); } if (o.shadow && o.shadow.map) { o.shadow.map.dispose(); o.shadow.map = null; } }); S.live = false; };

  /* ---------- the pointer, smoothed ---------- */
  const P = E.pointer; let tx = 0, ty = 0;
  addEventListener('pointermove', e => { P.px = e.clientX; P.py = e.clientY; tx = e.clientX / innerWidth * 2 - 1; ty = -(e.clientY / innerHeight * 2 - 1); P.seen = true; P.touch = e.pointerType !== 'mouse'; }, { passive: true });
  addEventListener('pointerdown', e => { P.px = e.clientX; P.py = e.clientY; P.down = true; P.touch = e.pointerType !== 'mouse'; }, { passive: true }); addEventListener('pointerup', () => { P.down = false; }, { passive: true }); addEventListener('pointercancel', () => { P.down = false; }, { passive: true });
  E.follow = dt => { const k = 1 - Math.exp(-dt * 5), x = P.x, y = P.y; P.x = lerp(P.x, tx, k); P.y = lerp(P.y, ty, k); P.vx = (P.x - x) / Math.max(dt, 1e-3); P.vy = (P.y - y) / Math.max(dt, 1e-3); };
})();
