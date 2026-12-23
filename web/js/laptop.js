/* laptop.js: the opening. A closed laptop on black; your cursor is the lamp. Open it, and the camera goes in. */
(function () {
  'use strict';
  const T = window.THREE, E = window.Engine, K = window.Kit3; if (!T || !E) return;
  const { lerp, smooth, clamp } = E, RAD = Math.PI / 180, OPEN = 111 * RAD;
  const S = E.scenes.laptop = { name: 'laptop', ready: false, state: 'closed', t: 0, look: { bloom: .05, vignette: .12, exposure: 1, threshold: 1.2, grain: .010 } };
  const v = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z);
  let base, lid, sweep, glow, ink, over, floor, lights = [], content = null, d;

  /* the words printed on the keys */
  function legends(keys, x0, z0, w, h) {
    const px = 150; return K.canvas(Math.round(w * px), Math.round(h * px), (c, cw, ch) => {
      c.fillStyle = '#060607'; c.fillRect(0, 0, cw, ch); c.fillStyle = '#e9ebec'; c.textBaseline = 'middle';
      for (const k of keys) {
        const x = (k.x - x0) * px, y = (-k.y - z0) * px, kw = k.w * px, kh = k.h * px, tri = (a) => { c.save(); c.translate(x, y); c.rotate(a); c.beginPath(); c.moveTo(-.13 * px, .1 * px); c.lineTo(.13 * px, .1 * px); c.lineTo(0, -.11 * px); c.fill(); c.restore(); };
        if (k.t === 'up') tri(0); else if (k.t === 'down') tri(Math.PI); else if (k.t === 'left') tri(-Math.PI / 2); else if (k.t === 'right') tri(Math.PI / 2);
        else if (k.t.length === 1) { c.textAlign = 'center'; c.font = `450 ${.62 * px}px "Mona Sans"`; c.fillText(k.t, x, y + .03 * px); }
        else if (/^F\d/.test(k.t)) { c.textAlign = 'center'; c.font = `480 ${.3 * px}px "Mona Sans"`; c.fillText(k.t, x, y); }
        else if (k.t) { const right = ['delete', 'return'].includes(k.t) || (k.t === 'shift' && k.x > 0); c.textAlign = right ? 'right' : 'left'; c.font = `450 ${.36 * px}px "Mona Sans"`; c.fillText(k.t, x + (right ? 1 : -1) * (kw / 2 - .2 * px), y + kh / 2 - .34 * px); }
      }
    });
  }
  const plate = (w, h, r) => { const s = new T.Shape(), x = -w / 2, y = -h / 2; s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0); s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2); s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI); s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5); return s; };

  S.build = () => {
    const M = K.model('laptop'); d = M.size; S.scene = new T.Scene(); S.camera = new T.PerspectiveCamera(24, 1, 4, 900);
    S.scene.environment = K.studio([[0, 60, -30, 90, 30, 2.6], [0, 52, -95, 150, 44, 1.5], [-70, 24, 10, 10, 70, 5, .3], [70, 20, 0, 8, 70, 3.4, -.4], [0, 13, 90, 120, 7, 1.6]], .010, 512); S.scene.environmentIntensity = .62;
    const alu = K.metal(), aluLid = K.metal(), black = K.plain(0x050506, .55), glass = K.plain(0x010102, .06, { clearcoat: 1, clearcoatRoughness: .02, envMapIntensity: .8 }), mark = new T.MeshPhysicalMaterial({ color: 0xe9ebee, metalness: 1, roughness: .10, envMapIntensity: 1.5 });
    const add = (to, part, m) => { const o = new T.Mesh(K.part('laptop', part), m); to.add(o); return o; };
    base = new T.Group(); add(base, 'base', alu); add(base, 'pad', K.metal({ set: { color: 0xb9bbbe, roughness: .30 }, grain: .5 })); add(base, 'groove', K.plain(0x0a0a0b, .8)); add(base, 'hinge', K.plain(0x070708, .42)); S.scene.add(base);
    // the keyboard: one plate, one mesh of caps, one sheet of legends
    const keys = M.keys, x0 = Math.min(...keys.map(k => k.x - k.w / 2)) - .1, x1 = Math.max(...keys.map(k => k.x + k.w / 2)) + .1, z0 = -Math.max(...keys.map(k => k.y + k.h / 2)) - .1, z1 = -Math.min(...keys.map(k => k.y - k.h / 2)) + .1;
    const bed = new T.Mesh(new T.PlaneGeometry(x1 - x0, z1 - z0), K.plain(0x040405, .7)); bed.rotation.x = -Math.PI / 2; bed.position.set((x0 + x1) / 2, d.base - .125, (z0 + z1) / 2); base.add(bed);
    const caps = keys.map(k => { const g = new T.ExtrudeGeometry(plate(k.w - .07, k.h - .07, .15), { depth: .08, bevelEnabled: true, bevelThickness: .035, bevelSize: .035, bevelSegments: 3, curveSegments: 6 }); g.rotateX(-Math.PI / 2); g.translate(k.x, d.base - .115, -k.y); return g; });
    const cap = T.mergeGeometries(caps), p = cap.attributes.position, uv = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i++) { uv[i * 2] = (p.getX(i) - x0) / (x1 - x0); uv[i * 2 + 1] = 1 - (p.getZ(i) - z0) / (z1 - z0); } cap.setAttribute('uv', new T.BufferAttribute(uv, 2));
    const top = legends(keys, x0, z0, x1 - x0, z1 - z0); base.add(new T.Mesh(cap, new T.MeshPhysicalMaterial({ map: top, emissiveMap: top, emissive: 0xffffff, emissiveIntensity: 0, roughness: .62, envMapIntensity: .3, specularIntensity: .35 }))); S.caps = base.children[base.children.length - 1].material;
    // speaker holes, drawn by a formula so they are round at any size
    const holes = new T.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, vertexShader: 'varying vec2 q; void main(){ q=position.xy; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 q; void main(){ vec2 g=q/.115; float row=floor(g.y); g.x+=mod(row,2.)*.5; vec2 f=fract(g)-.5; float r=length(f), a=length(fwidth(q))*6.2+.001, k=1.-smoothstep(.27-a,.27+a,r); float far=clamp(fwidth(q.x)*12.2,0.,1.); gl_FragColor=vec4(vec3(.004),mix(k,.23,far)*.95); }' });
    for (const s of [-1, 1]) { const o = new T.Mesh(new T.PlaneGeometry(.92, z1 - z0 - .3), holes); o.rotation.x = -Math.PI / 2; o.position.set(s * 14.42, d.base + .003, (z0 + z1) / 2); base.add(o); }
    // dark insides for the ports
    for (const [x, z, w] of [[-1, -5.6, .84], [-1, -3.9, .84], [-1, -7.55, 1.3], [1, -5.6, .84], [1, -3.95, .34]]) { const o = new T.Mesh(new T.BoxGeometry(.4, .34, w), black); o.position.set(x * (d.w / 2 - .34), d.base * .52, z); base.add(o); }
    // the lid turns about its hinge
    lid = new T.Group(); const [hy, hz] = d.hinge; lid.position.set(0, hz, -hy); const inner = new T.Group(); inner.position.set(0, -hz, hy); lid.add(inner); S.scene.add(lid);
    add(inner, 'lid', aluLid); add(inner, 'mark', mark); add(inner, 'gasket', black); add(inner, 'glass', glass); S.glassPane = glass; const [sw, sh, edge] = d.screen;
    const screen = S.screen = new T.Group(); screen.rotation.x = Math.PI / 2; screen.position.set(0, d.base + d.gap - .016, d.d / 2 - edge - sh / 2); inner.add(screen);
    const lens = new T.Mesh(new T.CircleGeometry(.07, 32), K.plain(0x0b0f18, .1)); lens.position.set(0, sh / 2 + .36, .002); screen.add(lens);
    glow = new T.RectAreaLight(0xdfe6ff, 0, sw, sh); glow.position.z = .05; glow.rotation.y = Math.PI; screen.add(glow);
    // what is on the screen goes over the finished picture, so its white is the page's white
    over = S.over = new T.Scene(); ink = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShaderMaterial({ transparent: true, depthTest: false, uniforms: { t: { value: null }, on: { value: 0 }, wipe: { value: 0 } }, vertexShader: 'varying vec2 q; void main(){ q=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 q; uniform sampler2D t; uniform float on,wipe; void main(){ vec4 c=texture2D(t,q); float edge=q.x+(q.y-.5)*.12, a=1.-smoothstep(wipe-.22,wipe,edge); float hot=exp(-(edge-wipe+.10)*(edge-wipe+.10)/.0049)*step(.001,wipe)*(1.-smoothstep(1.1,1.25,wipe)); gl_FragColor=vec4(c.rgb*(1.+hot*.6),c.a*a*on); }' })); ink.matrixAutoUpdate = false; over.add(ink);
    // lamps: one large and soft overhead, a thin one on each side, and one that follows the cursor
    lights = [K.lamp(S.scene, [0, 44, -30], [0, 0, 2], 60, 16, 1.7), K.lamp(S.scene, [-46, 14, -10], [0, 1, 0], 4, 44, 3.2, 0xfff1e2), K.lamp(S.scene, [46, 12, -14], [0, 1, 0], 4, 44, 2.2, 0xe2ecff)];
    sweep = K.lamp(S.scene, [0, 30, 6], [0, 0, 0], 3.2, 46, 6);
    floor = K.floor((E.mirror(S, 0, []), S), { size: 700, strength: .55, rough: 0, reach: 95, color: 0x000000 }); S.scene.add(floor); S.ready = true; S.size(E.W, E.H);
  };

  /* where the camera stands for each part of the shot */
  const pose = {};
  S.size = (W, H) => {
    const c = S.camera; c.aspect = W / H; c.updateProjectionMatrix(); const half = Math.tan(c.fov * RAD / 2), wide = half * c.aspect, tall = c.aspect < .9;
    const fit = (w, h) => Math.max(w / 2 / wide, h / 2 / half);
    pose.shut = { az: -27, el: 27, r: fit(tall ? 38 : 58, tall ? 30 : 32), at: v(0, tall ? 1 : .2, tall ? 1 : 1.5) }; pose.open = { az: -6, el: 13, r: fit(tall ? 38 : 60, tall ? 40 : 36), at: v(0, 9.2, -5) };
    // the last frame: square on to the screen, at the distance where it fills the window
    lid.rotation.x = -OPEN; S.scene.updateMatrixWorld(true); const [sw, sh] = d.screen, w = Math.min(sw, sh * c.aspect) * .985, m = S.screen.matrixWorld, at = v().setFromMatrixPosition(m), n = v(0, 0, 1).transformDirection(m), up = v(0, 1, 0).transformDirection(m);
    pose.in = { at, n, up, r: w / 2 / wide, w, h: w / c.aspect }; content = null; if (S.state === 'open') S.write();
  };
  const spot = (p, dx = 0, dy = 0) => { const a = (p.az + dx) * RAD, e = (p.el + dy) * RAD; return v(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)).multiplyScalar(p.r).add(p.at); };

  /* draw the page's own words onto the laptop's screen, at the size they will have when the camera arrives */
  S.write = () => {
    const root = document.querySelector(S.source || '#top .hello'); if (!root) return; const k = E.ratio, W = E.W, H = E.H, box = root.closest('.stick').getBoundingClientRect(); content = Type.read([...root.querySelectorAll('h1,h2,p')]).map(l => ({ ...l, x: l.x - box.left, y: l.y - box.top }));
    const c = document.createElement('canvas'); c.width = Math.min(8192, Math.round(W * k)); c.height = Math.round(c.width * H / W); Type.paint(c.getContext('2d'), content, c.width / W); const t = new T.CanvasTexture(c); t.colorSpace = T.NoColorSpace; t.premultiplyAlpha = false; t.anisotropy = E.sharp; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; const u = ink.material.uniforms; u.t.value && u.t.value.dispose(); u.t.value = t;
  };

  const lidCurve = x => { x = clamp(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  const FULL = 3.7;
  S.open = () => { if (S.state !== 'closed') return; S.state = 'opening'; S.t = 0; S.write(); if (S.onopen) S.onopen(); };
  S.jump = () => { S.state = 'open'; S.t = FULL; };
  S.length = FULL;
  /* the last page opens the same laptop by scrolling */
  S.wind = (t, source) => { S.scrub = true; S.t = clamp(t, 0, FULL); const was = S.source; S.source = source; S.state = S.t <= 0 ? 'closed' : S.t >= FULL ? 'open' : 'opening'; if (was !== source || !content) S.write(); };
  S.unwind = () => { if (!S.scrub) return; S.scrub = false; S.source = null; S.state = 'open'; S.t = FULL; content = null; };
  S.update = (dt, time) => {
    const P = E.pointer, c = S.camera; if (S.state === 'opening' && !S.scrub) { S.t = Math.min(FULL, S.t + dt); if (S.t >= FULL) { S.state = 'open'; S.onarrive && S.onarrive(); } }
    const t = S.t, turn = lidCurve(t / 1.75), k1 = smooth(0, 1.95, t), k2 = smooth(1.45, FULL, t); lid.rotation.x = -OPEN * turn;
    const idle = P.seen && !P.touch ? 0 : 1, lean = (1 - k1) * (E.reduced ? 0 : 1), px = lerp(P.x, Math.sin(time * .5) * .9, idle), py = lerp(P.y, Math.cos(time * .37) * .4, idle);
    const a = spot(pose.shut, px * 7 * lean, -py * 4 * lean), b = spot(pose.open), lead = smooth(0, 1.1, t), at = pose.shut.at.clone().lerp(pose.open.at, k1).setY(lerp(pose.shut.at.y, pose.open.at.y, lead)), from = spot({ az: lerp(pose.shut.az + px * 7 * lean, pose.open.az, k1), el: lerp(pose.shut.el - py * 4 * lean, pose.open.el, k1), r: lerp(pose.shut.r, pose.open.r, k1) + pose.shut.r * .10 * Math.sin(Math.PI * smooth(.1, 1.9, t)), at });
    c.up.set(0, 1, 0); c.position.copy(from); c.lookAt(at);
    if (k2 > 0) { const I = pose.in, q0 = c.quaternion.clone(), rel = from.clone().sub(I.at), r0 = rel.length(), dir = rel.normalize().lerp(I.n, k2).normalize(), r = Math.exp(lerp(Math.log(r0), Math.log(I.r), k2)); c.position.copy(I.at).addScaledVector(dir, r); c.up.copy(I.up); const end = new T.Matrix4().lookAt(I.at.clone().add(I.n), I.at, I.up), q1 = new T.Quaternion().setFromRotationMatrix(end), aim = new T.Quaternion().setFromRotationMatrix(new T.Matrix4().lookAt(c.position, I.at, v(0, 1, 0).lerp(I.up, k2).normalize())); c.quaternion.copy(q0).slerp(aim, smooth(0, .45, k2)).slerp(q1, k2 * k2); }
    // the cursor's lamp slides over the lid; everything else fades as the screen takes over
    const dark = 1 - smooth(.55, .96, k2); sweep.position.set(px * 25, 27 + py * 8, 4 - py * 14); sweep.lookAt(px * 9, 0, 0); sweep.intensity = 7 * lerp(1, .35, k1) * dark; lights[0].intensity = lerp(1.7, .8, turn) * dark; lights[1].intensity = 3.2 * dark; lights[2].intensity = 2.2 * dark; S.scene.environmentIntensity = .62 * dark; S.glassPane.envMapIntensity = .8 * dark;
    const lit = smooth(.62, 1.5, t); glow.intensity = lit * .9 * dark; S.caps.emissiveIntensity = lit * .55 * dark; floor.material.uniforms.strength.value = .55 * dark;
    const u = ink.material.uniforms; u.on.value = smooth(1.0, 1.35, t); u.wipe.value = S.state === 'closed' ? 0 : lerp(0, 1.45, smooth(1.05, 2.75, t)); const I = pose.in; S.scene.updateMatrixWorld(true); ink.matrix.copy(S.screen.matrixWorld).multiply(new T.Matrix4().makeTranslation(0, 0, .004)).multiply(new T.Matrix4().makeScale(I.w, I.h, 1)); ink.visible = S.state !== 'closed' && turn > .5;
  };
  S.before = () => E.mirror(S, 0, [floor]);
})();
