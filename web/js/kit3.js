/* kit3.js: what the 3D scenes are made of. Models from Python, a photo studio to light them, and a few honest materials. */
(function () {
  'use strict';
  const T = window.THREE; if (!T) return;
  const models = {}, K = window.Kit3 = {};
  window.MODEL = (name, data) => { models[name] = data; };
  const bytes = s => { const b = atob(s), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a.buffer; };
  K.model = name => models[name];

  /* a part of a model, turned from Blender's z-up into the page's y-up */
  K.part = (name, part) => {
    const d = models[name].parts[part], q = new Uint16Array(bytes(d.p)), m = new Int8Array(bytes(d.n)), i = d.wide ? new Uint32Array(bytes(d.i)) : new Uint16Array(bytes(d.i)), n = q.length / 3, p = new Float32Array(n * 3), r = new Float32Array(n * 3);
    for (let k = 0; k < n; k++) { const x = d.lo[0] + q[k * 3] / 65535 * d.span[0], y = d.lo[1] + q[k * 3 + 1] / 65535 * d.span[1], z = d.lo[2] + q[k * 3 + 2] / 65535 * d.span[2]; p[k * 3] = x; p[k * 3 + 1] = z; p[k * 3 + 2] = -y; const l = Math.hypot(m[k * 3], m[k * 3 + 1], m[k * 3 + 2]) || 1; r[k * 3] = m[k * 3] / l; r[k * 3 + 1] = m[k * 3 + 2] / l; r[k * 3 + 2] = -m[k * 3 + 1] / l; }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('normal', new T.BufferAttribute(r, 3)); g.setIndex(new T.BufferAttribute(i, 1)); return g;
  };

  /* a studio: a dark room with soft lamps, seen only in reflections. lamps: [x, y, z, width, height, brightness, warmth] */
  K.studio = (lamps, room = .012, size = 256) => {
    const s = new T.Scene(); s.background = new T.Color(room, room, room * 1.04);
    for (const [x, y, z, w, h, power, warm = 0] of lamps) { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(power * (1 + warm * .12), power, power * (1 - warm * .16)), side: T.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); }
    const gen = new T.PMREMGenerator(Engine.gl), was = Engine.gl.getRenderTarget(), t = gen.fromScene(s, .012, .1, 500, { size }); Engine.gl.setRenderTarget(was); gen.dispose(); return t.texture;
  };
  K.lamp = (scene, at, to, w, h, power, color = 0xffffff) => { const l = new T.RectAreaLight(color, power, w, h); l.position.set(...at); l.lookAt(...to); scene.add(l); return l; };

  /* blasted, anodised aluminium. The grain is always about two pixels wide: from across the room or with your nose on it, at 720p or at 8K, it never turns into blotches */
  K.metal = (o = {}) => {
    const m = new T.MeshPhysicalMaterial({ color: 0xc6c8cb, metalness: 1, roughness: .36, ...o.set }); const grain = o.grain ?? 1, scale = (o.scale ?? 46).toFixed(1); m.customProgramCacheKey = () => 'metal' + grain + '/' + scale;
    m.onBeforeCompile = s => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRaw;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvRaw=position;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vRaw; vec3 g3(vec3 p){ p=fract(p*vec3(.1031,.1030,.0973)); p+=dot(p,p.yxz+33.33); return fract((p.xxy+p.yxx)*p.zyx); }
        vec3 gn(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(g3(i),g3(i+vec3(1,0,0)),f.x),mix(g3(i+vec3(0,1,0)),g3(i+vec3(1,1,0)),f.x),f.y),mix(mix(g3(i+vec3(0,0,1)),g3(i+vec3(1,0,1)),f.x),mix(g3(i+vec3(0,1,1)),g3(i+vec3(1,1,1)),f.x),f.y),f.z)-.5; }`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n float px=length(fwidth(vRaw))*${scale}+1e-5, oct=clamp(log2(.62/px),0.,6.), lo=exp2(floor(oct)); vec3 dust=mix(gn(vRaw*${scale}*lo),gn(vRaw*${scale}*lo*2.),fract(oct))*exp(-max(0.,px-.62)*1.1); roughnessFactor=clamp(roughnessFactor+${(grain * .10).toFixed(3)}*dust.x+${(grain * .006).toFixed(3)}*gn(vRaw*.7).y,.05,1.);`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n normal=normalize(normal+${(grain * .05).toFixed(3)}*dust);`);
    }; return m;
  };
  K.plain = (color, roughness = .5, o = {}) => new T.MeshPhysicalMaterial({ color, roughness, metalness: 0, ...o });
  K.box = (w, h, d, r = .1, seg = 3) => new T.RoundedBoxGeometry(w, h, d, seg, Math.min(r, w / 2.01, h / 2.01, d / 2.01));

  /* clear glass: what it reflects is added, what is behind it is dimmed by just that much */
  K.glass = (o = {}) => { const m = new T.MeshPhysicalMaterial({ color: 0x000000, roughness: .02, metalness: 0, ior: 1.5, transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, side: T.DoubleSide, forceSinglePass: false, ...o }); m.customProgramCacheKey = () => 'glass'; m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', 'float gf=.045+.955*pow(1.-abs(dot(normalize(vViewPosition),normal)),5.); gl_FragColor=vec4(outgoingLight+vec3(.010,.013,.015),clamp(gf+.03,0.,1.));'); }; return m; };
  /* an LED sign: the scenes say what is happening in their own words */
  K.sign = (w = 1024, h = 256) => { const c = document.createElement('canvas'); const q = Math.min(3, Math.max(1, Math.ceil((Engine.w || 1920) / 1900))); c.width = w * q; c.height = h * q; const map = new T.CanvasTexture(c); map.colorSpace = T.SRGBColorSpace; map.anisotropy = Engine.sharp || 1; let was = ''; return { map, material: new T.MeshBasicMaterial({ map, color: new T.Color(3, 3, 3) }), write(line, sub, tone = '#f4f6f7', fill = -1) { const key = [line, sub, tone, Math.round(fill * 80)].join('|'); if (key === was) return; was = key; const x = c.getContext('2d'); x.setTransform(q, 0, 0, q, 0, 0); x.globalAlpha = 1; x.fillStyle = '#020303'; x.fillRect(0, 0, w, h); x.fillStyle = tone; x.textBaseline = 'middle'; const m = h * .17; let z = h * .41; x.font = `700 ${z}px "Mona Wide"`; const wide = x.measureText(line).width; if (wide > w - m * 2) { z *= (w - m * 2) / wide; x.font = `700 ${z}px "Mona Wide"`; } x.fillText(line, m, h * (fill < 0 ? .39 : .36)); x.font = `500 ${h * .175}px "Geist Mono"`; x.globalAlpha = .88; x.fillText(sub, m, h * (fill < 0 ? .73 : .67)); if (fill >= 0) { x.globalAlpha = .22; x.fillRect(m, h * .84, w - m * 2, h * .055); x.globalAlpha = 1; x.fillRect(m, h * .84, (w - m * 2) * Math.min(1, fill), h * .055); } map.needsUpdate = true; } }; };

  /* a floor that reflects what stands on it. rough: how fast the reflection softens; strength: how much there is */
  K.floor = (S, o = {}) => {
    const m = new T.ShaderMaterial({ uniforms: { t: { value: null }, m: { value: S.glassMatrix }, eye: { value: new T.Vector3() }, tint: { value: new T.Color(o.color ?? 0x000000) }, strength: { value: o.strength ?? .5 }, rough: { value: o.rough ?? 0 }, reach: { value: o.reach ?? 60 }, mid: { value: new T.Vector3(...(o.mid || [0, 0, 0])) }, pool: { value: new T.Vector4(...(o.pool || [0, 0, 1, 0])) }, warm: { value: new T.Color(o.warm ?? 0xffffff) } },
      vertexShader: 'varying vec3 w; void main(){ vec4 p=modelMatrix*vec4(position,1.); w=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }',
      fragmentShader: `varying vec3 w; uniform sampler2D t; uniform mat4 m; uniform vec3 eye,tint,mid; uniform float strength,rough,reach; uniform vec4 pool; uniform vec3 warm;
        float hh(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); } float nn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hh(i),hh(i+vec2(1,0)),f.x),mix(hh(i+vec2(0,1)),hh(i+vec2(1,1)),f.x),f.y); }
        void main(){ vec4 q=m*vec4(w,1.); vec2 uv=q.xy/q.w; float c=clamp(normalize(eye-w).y,0.,1.), f=mix(.045,1.,pow(1.-c,5.)); vec3 r=vec3(0.); if(rough<.05) r=textureLod(t,uv,0.).rgb; else { vec2 px=exp2(rough)/vec2(textureSize(t,0)); float a=hh(gl_FragCoord.xy)*6.283; for(int i=0;i<10;i++){ float k=(float(i)+.5)/10., g=a+float(i)*2.4; r+=textureLod(t,uv+vec2(cos(g),sin(g))*sqrt(k)*px*1.5,max(0.,rough-1.)).rgb; } r*=.1; } float fade=1.-smoothstep(reach*.45,reach,distance(w.xz,mid.xz)); float spot=pool.w*exp(-dot(w.xz-pool.xy,w.xz-pool.xy)/(pool.z*pool.z)); float wear=.80+.40*nn(w.xz*1.7)*nn(w.xz*.35+7.); gl_FragColor=vec4((tint+warm*spot*wear+r*f*strength*4.*(.75+.5*nn(w.xz*.9+3.)))*fade,1.); }` });
    const f = new T.Mesh(new T.PlaneGeometry(o.size ?? 400, o.size ?? 400), m); f.rotation.x = -Math.PI / 2; f.position.y = o.y ?? 0; f.onBeforeRender = (g, s, c) => { m.uniforms.t.value = S.glass && S.glass.texture; m.uniforms.m.value = S.glassMatrix; m.uniforms.eye.value.setFromMatrixPosition(c.matrixWorld); }; return f;
  };
  /* pull a flat outline along a path. path: t -> Vector3; outline: [[sideways, up], ...]; for rails, belts, pipes and roads */
  K.sweep = (path, outline, n = 80, closed = true, along = 1) => {
    const P = [], N = [], U = [], I = [], m = outline.length, up = new T.Vector3(0, 1, 0), a = new T.Vector3(), b = new T.Vector3(), t = new T.Vector3(), side = new T.Vector3(); let len = 0, was = null;
    const norms = outline.map((p, i) => { const q = outline[closed ? (i + m - 1) % m : Math.max(0, i - 1)], r = outline[closed ? (i + 1) % m : Math.min(m - 1, i + 1)], x = r[0] - q[0], y = r[1] - q[1], l = Math.hypot(x, y) || 1; return [y / l, -x / l]; });
    for (let i = 0; i <= n; i++) { const k = i / n, p = path(k); a.copy(path(Math.max(0, k - .002))); b.copy(path(Math.min(1, k + .002))); t.copy(b).sub(a).normalize(); side.crossVectors(t, up).normalize(); if (was) len += p.distanceTo(was); was = p.clone(); outline.forEach(([x, y], j) => { P.push(p.x + side.x * x, p.y + y, p.z + side.z * x); N.push(side.x * norms[j][0], norms[j][1], side.z * norms[j][0]); U.push(j / (m - 1), len * along); }); }
    for (let i = 0; i < n; i++) for (let j = 0; j < (closed ? m : m - 1); j++) { const p = i * m + j, q = i * m + (j + 1) % m; I.push(p, q, p + m, q, q + m, p + m); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setIndex(I); return g;
  };
  /* one lamp that casts soft shadows over an area */
  K.sun = (scene, at, to, span, power, color = 0xffffff, size = window.SMALL ? 1024 : 2048) => { const l = new T.DirectionalLight(color, power); l.position.set(...at); l.target.position.set(...to); l.castShadow = true; l.shadow.mapSize.set(size, size); const c = l.shadow.camera; c.left = c.bottom = -span; c.right = c.top = span; c.near = .5; c.far = 80; l.shadow.bias = -.0004; l.shadow.normalBias = .02; l.shadow.radius = 5; scene.add(l, l.target); return l; };
  K.shade = o => { o.traverse(m => { if (m.isMesh) { m.castShadow = m.receiveShadow = true; } }); return o; };
  /* point the picture at the free part of the window: right of the words on a wide screen, above them on a tall one */
  K.offset = (c, right = .19, up = .19) => { const W = Engine.W, H = Engine.H, tall = W / H < .9; c.aspect = W / H; c.setViewOffset(W, H, tall ? 0 : -W * right, tall ? H * up : 0, W, H); c.updateProjectionMatrix(); return tall; };

  /* everything that never moves becomes one mesh per material, so a scene costs tens of draws and not hundreds */
  K.merge = (root, live = []) => {
    root.updateWorldMatrix(true, true); const back = root.matrixWorld.clone().invert(), bins = new Map(), M = new T.Matrix4(), R = new T.Matrix3(), a = new T.Vector3();
    const walk = o => { if (o !== root && (live.includes(o) || o.userData.live || !o.visible)) return; if (o.isMesh && !o.isInstancedMesh && o !== root && !Object.keys(o.geometry.attributes).some(k => !['position', 'normal', 'uv'].includes(k))) { const key = [o.material.uuid, o.castShadow, o.receiveShadow, o.renderOrder].join(); if (!bins.has(key)) bins.set(key, []); bins.get(key).push(o); } o.children.slice().forEach(walk); }; walk(root);
    for (const list of bins.values()) {
      if (list.length < 2) continue; let n = 0, m = 0; for (const o of list) { const g = o.geometry; n += g.attributes.position.count; m += g.index ? g.index.count : g.attributes.position.count; }
      const P = new Float32Array(n * 3), N = new Float32Array(n * 3), U = list.some(o => o.geometry.attributes.uv) ? new Float32Array(n * 2) : null, I = n > 65535 ? new Uint32Array(m) : new Uint16Array(m); let v = 0, k = 0;
      for (const o of list) { const g = o.geometry, p = g.attributes.position, q = g.attributes.normal, u = g.attributes.uv; M.multiplyMatrices(back, o.matrixWorld); R.getNormalMatrix(M); const flip = M.determinant() < 0;
        for (let i = 0; i < p.count; i++) { a.fromBufferAttribute(p, i).applyMatrix4(M).toArray(P, (v + i) * 3); a.fromBufferAttribute(q, i).applyMatrix3(R).normalize().toArray(N, (v + i) * 3); if (U && u) { U[(v + i) * 2] = u.getX(i); U[(v + i) * 2 + 1] = u.getY(i); } }
        const c = g.index ? g.index.count : p.count, at = i => v + (g.index ? g.index.getX(i) : i); for (let i = 0; i < c; i += 3) { I[k++] = at(i); I[k++] = at(flip ? i + 2 : i + 1); I[k++] = at(flip ? i + 1 : i + 2); } v += p.count; }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setAttribute('normal', new T.BufferAttribute(N, 3)); if (U) g.setAttribute('uv', new T.BufferAttribute(U, 2)); g.setIndex(new T.BufferAttribute(I, 1)); const f = list[0], o = new T.Mesh(g, f.material); o.castShadow = f.castShadow; o.receiveShadow = f.receiveShadow; o.renderOrder = f.renderOrder; list.forEach(x => x.parent.remove(x)); root.add(o);
    } return root;
  };

  /* text or drawings as a texture, as large as asked */
  K.canvas = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = Engine.sharp || 1; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; return t; };
})();
