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
  /* what scene value becomes `y` on screen: lets a drawn white match the page's white exactly */
  E.shows = y => { const f = x => { x *= 1.55; const k = (x * (x + .0245786) - .000090537) / (x * (.983729 * x + .4329510) + .238081); return Math.pow(clamp(k), 1 / 2.2); }; let a = 0, b = 60; for (let i = 0; i < 50; i++) { const m = (a + b) / 2; if (f(m) < y) a = m; else b = m; } return a; };

  /* the same, for a shader: what to write so that `y` comes out on screen */
  E.showsGLSL = 'vec3 shows(vec3 y){ vec3 k=pow(clamp(y,0.,.995),vec3(2.2)); vec3 A=1.-.983729*k, B=.0245786-.432951*k, C=.000090537+.238081*k; return (-B+sqrt(B*B+4.*A*C))/(2.*A)/1.55; }';

  /* ---------- the canvas ---------- */
  let rt = {}, chain = [];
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
    for (const k in rt) rt[k].dispose(); chain.forEach(c => { c.a.dispose(); c.b.dispose(); }); chain = [];
    const s = { samples: E.ratio >= 1.9 ? Math.min(2, E.samples) : E.samples, depthBuffer: true }; rt = { a: target(w, h, s), b: target(w, h, s), m: target(w, h) };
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
  /* from one project to the next: a roll of liquid metal wipes the old picture off, then the lights come up on the new one.
   * k moves the metal across, lit (when it is not below zero) is how far up the lights are, was is how lit the old picture was */
  mixes.hand = pass(`uniform sampler2D a; uniform vec2 res,focus; uniform float k,way,lit,was,time,thick; uniform vec3 tint;
    float h(float n){ return fract(sin(n*127.1)*43758.5453); }
    float sway(float x,float s){ return sin(x*1.9+time*1.25+s)*.52+sin(x*4.3-time*1.8+s*2.3)*.28+sin(x*9.1+time*2.6+s*1.7)*.12; }
    float join(float a_,float b_,float r){ float m=max(r-abs(a_-b_),0.)/r; return max(a_,b_)+m*m*r*.25; }
    float asp(){ return res.x/res.y; }
    /* how deep inside the metal a point is, in screens (above zero is metal), how round it is there, and the same depth without the drops */
    vec3 depth(vec2 p){ float c=mix(-thick-.12,1.12+thick,k), top=c+thick+.038*sway(p.x,0.), low=c-thick+.052*sway(p.x,3.7); float b=-join(p.y-top,low-p.y,thick*1.5); vec3 d=vec3(b,thick*.62,b); if(b>.10||b<-.34) return d;      // the drops only matter near an edge
      for(int i=0;i<10;i++){ float n=float(i), s=h(n+1.), gone=sin(3.14159*clamp(k*1.3-.05-.25*s,0.,1.)); bool behind=i<7; vec2 q=vec2((behind?(n+.1+.8*h(n+7.))/7.:h(n+7.))*asp(),behind?c-thick-gone*(.03+.20*s):c+thick+gone*(.02+.08*s)); float r=(.011+.024*h(n+3.))*(behind?1.:.7), one=r-length(p-q); d=vec3(join(d.x,one,.06),mix(d.y,r,smoothstep(-.03,.03,one-d.x)),b); } return d; }
    float rise(vec2 p){ vec3 d=depth(p); float e=1.-clamp(d.x/d.y,0.,1.), z=d.y*pow(max(1.-pow(e,2.1),0.),.476), x=p.x+.10*sin(p.y*4.3+time*.9), y=p.y+.05*sin(p.x*3.7-time*1.1);
      return z+smoothstep(0.,thick*.55,d.x)*(.0150*sin(x*3.3+y*7.9+time*1.9)+.0105*sin(x*5.9-y*12.7-time*1.5)+.0052*sin(x*13.1+y*17.3+time*2.7)+.0022*sin(x*27.-y*21.-time*3.9)); }
    /* the room the metal reflects: a long soft light overhead, a second behind it, a dark horizon, and the next scene's colour from below */
    vec3 room(vec3 r,float bead){ float y=r.y; vec3 c=mix(vec3(.012,.013,.016),vec3(.075,.082,.095),smoothstep(-.75,-.06,y))*(1.-smoothstep(-.05,.02,y));
      c+=vec3(1.,1.015,1.04)*smoothstep(.02,.10,y)*mix(1.45,.07,smoothstep(.05,.46,y))*(1.-smoothstep(.50,.60,y)); c+=vec3(.92,.96,1.)*smoothstep(.66,.72,y)*(1.-smoothstep(.80,.93,y))*.85; c*=.72+.28*cos(r.x*4.2+.6);
      c+=vec3(1.,.97,.93)*smoothstep(.52,.60,abs(r.x))*(1.-smoothstep(.70,.84,abs(r.x)))*.55*(1.-bead); return c+tint*(exp(-pow((y+.60)*7.5,2.))*.17+exp(-pow((y+.88)*15.,2.))*.55); }
    vec3 lights(vec3 c,float on_){ vec2 s=vec2(asp(),1.), f=max(focus,1.-focus)*s; float d=length((v-focus)*s)/length(f), on=smoothstep(0.,1.,on_*1.8-.8*d), y=max(c.r,max(c.g,c.b)); return c*mix(on*on,sqrt(max(on,0.)),smoothstep(.5,2.4,y)); }
    void main(){
      if(lit>=0.){ float q=1.-lit; vec3 B=texture(a,(v-.5)*(1.-.075*q*q*q)+.5).rgb; o=vec4(lights(B,lit),1.); return; }
      vec2 p=vec2(v.x*asp(),way>0.?v.y:1.-v.y); vec3 deep=depth(p); float d=deep.x, far=min(deep.z,0.), w=min(fwidth(d),.01)+1e-5, m=smoothstep(-w,w,d), c=mix(-thick-.12,1.12+thick,k);
      vec3 A=p.y>c?lights(texture(a,clamp(v-vec2(0.,way*k*.10),0.,1.)).rgb,was)*(1.-.62*exp(far*7.)):tint*.022*exp(far*9.); if(m<=0.){ o=vec4(A,1.); return; }
      float e=.0022; vec2 g=vec2(rise(p+vec2(e,0.))-rise(p-vec2(e,0.)),(rise(p+vec2(0.,e))-rise(p-vec2(0.,e)))*way)/(2.*e); vec3 n=normalize(vec3(-g,1.)), r=reflect(vec3(0.,0.,-1.),n);
      vec3 M=room(r,1.-smoothstep(.03,.12,deep.y))+texture(a,clamp(v+n.xy*.32,0.,1.)).rgb*was*.40*(1.-k)+vec3(.55,.70,.95)*pow(max(0.,1.-n.z),3.)*.28;
      o=vec4(mix(A,M,m),1.); }`, { a: { value: null }, k: { value: 0 }, way: { value: 1 }, lit: { value: -1 }, was: { value: 1 }, thick: { value: .27 }, time: { value: 0 }, res: { value: new T.Vector2() }, focus: { value: new T.Vector2(.68, .5) }, tint: { value: new T.Vector3(1, 1, 1) } });
  mixes.hand.always = true; mixes.hand.prepare = () => { const u = mixes.hand.uniforms; u.res.value.set(E.w, E.h); u.time.value = E.time; };
  const paint = (S, to) => { if (S.before) S.before(E.gl); E.gl.setRenderTarget(to); E.gl.setClearColor(S.back || 0x000000, 1); E.gl.clear(); E.gl.render(S.scene, S.camera); };
  E.draw = (one, two, k, kind, look) => {
    const g = E.gl; g.info.reset(); let now = rt.a.texture; paint(one, rt.a);
    if (two || (kind && mixes[kind].always)) { if (two) paint(two, rt.b); const m = mixes[kind || 'fade']; m.uniforms.a.value = rt.a.texture; if (m.uniforms.b) m.uniforms.b.value = two ? rt.b.texture : null; m.uniforms.k.value = k; if (m.prepare) m.prepare(E); E.blit(m, rt.m); now = rt.m.texture; }
    const L = look || {}; let from = now, pw = E.w, ph = E.h;
    chain.forEach((c, i) => { down.uniforms.t.value = from; down.uniforms.px.value.set(1 / pw, 1 / ph); down.uniforms.first.value = i ? 0 : (L.threshold ?? 1.1); E.blit(down, c.a); from = c.a.texture; pw = c.a.width; ph = c.a.height; });
    for (let i = chain.length - 2; i >= 0; i--) { const c = chain[i], n = chain[i + 1], deep = i === chain.length - 2 ? n.a : n.b; up.uniforms.t.value = deep.texture; up.uniforms.own.value = c.a.texture; up.uniforms.px.value.set(1 / deep.width, 1 / deep.height); up.uniforms.mixin.value = .9; E.blit(up, c.b); }
    const u = last.uniforms; u.t.value = now; u.glow.value = chain[0].b.texture; u.res.value.set(E.w, E.h); u.time.value = E.time; u.bloom.value = L.bloom ?? .06; u.vignette.value = L.vignette ?? .3; u.exposure.value = L.exposure ?? 1; u.dim.value = L.dim ?? 1; u.grain.value = L.grain ?? .012; E.blit(last, null);
    E.stats = { calls: g.info.render.calls, triangles: g.info.render.triangles, pixels: E.w * E.h };
  };

  /* get a scene onto the graphics card before anyone sees it: compile without blocking, then draw it once, tiny */
  E.warm = async S => { try { await E.gl.compileAsync(S.scene, S.camera); } catch (e) { /* older browsers compile on first use */ } if (!E.tiny) E.tiny = target(48, 27, { depthBuffer: true }); const g = E.gl; S.before && S.before(g); g.setRenderTarget(E.tiny); g.clear(); g.render(S.scene, S.camera); g.setRenderTarget(null); S.live = true; };
  /* hand a scene's memory back; it returns by itself the next time the scene is drawn */
  E.sleep = S => { S.scene.traverse(o => { if (o.geometry) o.geometry.dispose(); const m = o.material; if (m) for (const k of ['map', 'emissiveMap']) if (m[k]) m[k].dispose(); if (m && m.uniforms) for (const k in m.uniforms) { const v = m.uniforms[k].value; if (v && v.isTexture && !v.isRenderTargetTexture) v.dispose(); } if (o.shadow && o.shadow.map) { o.shadow.map.dispose(); o.shadow.map = null; } }); S.live = false; };

  /* ---------- the pointer, smoothed ---------- */
  const P = E.pointer; let tx = 0, ty = 0;
  addEventListener('pointermove', e => { P.px = e.clientX; P.py = e.clientY; tx = e.clientX / innerWidth * 2 - 1; ty = -(e.clientY / innerHeight * 2 - 1); P.seen = true; P.touch = e.pointerType !== 'mouse'; }, { passive: true });
  addEventListener('pointerdown', e => { P.px = e.clientX; P.py = e.clientY; P.down = true; P.touch = e.pointerType !== 'mouse'; }, { passive: true }); addEventListener('pointerup', () => { P.down = false; }, { passive: true }); addEventListener('pointercancel', () => { P.down = false; }, { passive: true });
  E.follow = dt => { const k = 1 - Math.exp(-dt * 5), x = P.x, y = P.y; P.x = lerp(P.x, tx, k); P.y = lerp(P.y, ty, k); P.vx = (P.x - x) / Math.max(dt, 1e-3); P.vy = (P.y - y) / Math.max(dt, 1e-3); };
})();
