/* marbles.js: every trace on its own. The jar is memory. Load the traces together and it fills to the brim before any work starts;
 * let them through one at a time and it stays almost empty, however many arrive. */
(function () {
  'use strict';
  const T = window.THREE, E = window.Engine, K = window.Kit3; if (!T || !E) return;
  const { lerp, smooth, clamp } = E, S = E.scenes.marbles = { name: 'marbles', ready: false, look: { bloom: .06, vignette: .25, exposure: 1, threshold: 1.1, grain: .008 }, mode: 'stream', held: 0, peak: 0, done: 0 };
  const R = .20, JAR = 1.16, TOP = 6.6, GATE = 3.4, ROOM = 170, MAX = 420, RING = 2.35, OUT = 1.16, v = (x, y, z) => new T.Vector3(x, y, z); let balls = [], mesh, tone, sign, bars = [], gate, ring, flash = 0, next = 0, open = 0, hatch = 0;
  const inn = new T.CatmullRomCurve3([v(-9.6, 8.9, -1.2), v(-6.4, 8.45, -.7), v(-3.4, 7.95, -.25), v(-1.0, 7.55, 0), v(-.55, 7.42, 0)]), out = new T.CatmullRomCurve3([v(.10, OUT, 0), v(.9, 1.0, .02), v(3.0, .74, .15), v(6.0, .52, .5), v(11.5, .34, 1.4)]);

  S.build = () => {
    S.scene = new T.Scene(); S.camera = new T.PerspectiveCamera(27, 1, .5, 140); S.scene.environment = K.studio([[0, 34, 2, 40, 9, 3.2], [-30, 10, 16, 5, 34, 5.0, .3], [30, 12, 10, 5, 34, 4.2, -.4], [6, 6, 44, 9, 30, 1.5], [0, 8, -44, 60, 5, 1.3]], .03, 512); S.scene.environmentIntensity = 1.15; const root = S.root = new T.Group(); S.scene.add(root);
    const steel = K.metal({ set: { color: 0xb6bbc0, roughness: .20 }, scale: 40, grain: .5 }), dark = K.plain(0x101215, .3, { clearcoat: 1, clearcoatRoughness: .08 }), put = (g, m, x = 0, y = 0, z = 0) => { const o = new T.Mesh(g, m); o.position.set(x, y, z); root.add(o); return o; };
    // two rails for the way in, two for the way out, on slim posts
    const rails = (curve, n) => { for (const s of [-1, 1]) { const pts = []; for (let i = 0; i <= 60; i++) { const k = i / 60, p = curve.getPoint(k), t = curve.getTangent(k), side = v(-t.z, 0, t.x).normalize(); pts.push(p.addScaledVector(side, s * .125).add(v(0, -R - .02, 0))); } put(new T.TubeGeometry(new T.CatmullRomCurve3(pts), 160, .034, 12), steel); } for (let i = 0; i < n; i++) { const p = curve.getPoint((i + .35) / n), h = p.y - R - .06; put(new T.CylinderGeometry(.05, .05, h, 20), dark, p.x, h / 2, p.z); put(K.box(.10, .05, .38, .02), dark, p.x, h, p.z); } }; rails(inn, 4); rails(out, 5);
    // the jar and its stand
    const wall = []; for (const [r, y] of [[.30, GATE - .36], [.36, GATE - .30], [.62, GATE - .05], [.95, GATE + .22], [JAR + .02, GATE + .62], [JAR + .05, GATE + 1.0], [JAR + .05, TOP], [JAR + .09, TOP + .06], [JAR + .02, TOP + .08], [JAR - .02, TOP]]) wall.push(new T.Vector2(r, y)); const curve = new T.SplineCurve(wall), jar = S.jar = new T.Mesh(new T.LatheGeometry(curve.getPoints(80), 96), K.glass()); jar.renderOrder = 3; S.scene.add(jar);
    for (let i = 0; i < 3; i++) { const a = i / 3 * Math.PI * 2 + .5, x = Math.cos(a) * 1.5, z = Math.sin(a) * 1.5; put(new T.CylinderGeometry(.055, .055, GATE + 1.35, 20), dark, x, (GATE + 1.35) / 2, z); } const hoop = put(new T.TorusGeometry(1.5, .05, 14, 90), dark, 0, GATE + 1.32, 0); hoop.rotation.x = Math.PI / 2; const inner = put(new T.TorusGeometry(JAR + .09, .035, 14, 90), steel, 0, GATE + 1.32, 0); inner.rotation.x = Math.PI / 2; for (let i = 0; i < 3; i++) { const a = i / 3 * Math.PI * 2 + .5, o = put(K.box(.32, .05, .05, .02), dark, Math.cos(a) * 1.36, GATE + 1.32, Math.sin(a) * 1.36); o.rotation.y = -a; }
    // the hatch under the jar, the ring that does the work, the cup that catches
    gate = new T.Group(); for (const s of [-1, 1]) { const g = new T.Group(), o = new T.Mesh(new T.CylinderGeometry(.34, .34, .05, 40, 1, false, s > 0 ? -Math.PI / 2 : Math.PI / 2, Math.PI), steel); g.add(o); g.userData.s = s; gate.add(g); } gate.position.set(0, GATE - .40, 0); root.add(gate); S.ringLight = new T.MeshBasicMaterial({ color: 0xffffff }); ring = put(new T.TorusGeometry(.42, .035, 18, 90), S.ringLight, 0, RING, 0); ring.rotation.x = Math.PI / 2; const shell = put(new T.TorusGeometry(.50, .055, 18, 90), dark, 0, RING, 0); shell.rotation.x = Math.PI / 2; const arm = put(K.box(1.05, .07, .07, .02), dark, -1.02, RING, 0); arm.rotation.y = .3;
    // memory, as a column of light, and in words
    const col = new T.Group(); col.position.set(-2.55, 0, .7); col.rotation.y = .25; const back = new T.Mesh(K.box(.46, 3.7, .14, .05), dark); back.position.y = 5.0; col.add(back); const leg = new T.Mesh(new T.CylinderGeometry(.05, .05, 3.2, 20), dark); leg.position.y = 1.6; col.add(leg); for (let i = 0; i < 24; i++) { const m = new T.MeshBasicMaterial({ color: 0x111111 }), o = new T.Mesh(K.box(.30, .10, .03, .012, 2), m); o.position.set(0, 3.32 + i * .146, .075); o.userData.live = true; col.add(o); bars.push(m); } root.add(col);
    const board = S.board = new T.Group(); board.position.set(3.95, 5.9, -.9); board.rotation.y = -.10; sign = K.sign(1100, 300); const box = new T.Mesh(K.box(4.2, 1.24, .14, .05), dark), face = new T.Mesh(new T.PlaneGeometry(4.03, 1.10), sign.material); face.position.z = .075; face.userData.live = true; board.add(box, face); const pole = new T.Mesh(new T.CylinderGeometry(.06, .06, 5.4, 20), dark); pole.position.set(0, -3.3, -.02); board.add(pole); root.add(board);
    K.shade(root); face.castShadow = false; K.merge(board, [face]); K.merge(root, [ring, gate, board]);
    const g = new T.SphereGeometry(R, 40, 26), m = new T.MeshPhysicalMaterial({ color: 0xffffff, roughness: .10, metalness: 0, clearcoat: 1, clearcoatRoughness: .02 }); m.customProgramCacheKey = () => 'marble'; m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tone; varying vec4 vT; varying vec3 vR;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvT=tone; vR=position;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vT; varying vec3 vR;').replace('#include <color_fragment>', '#include <color_fragment>\n{ vec3 q=normalize(vR); float s=sin(q.x*3.+q.y*5.+sin(q.z*4.+q.x*2.)*1.4+vT.w*30.); float f=fwidth(s)+1e-5; float b=smoothstep(.15-f,.15+f,s); vec3 dull=mix(vec3(.42,.44,.47),vec3(.20,.21,.23),b), live=mix(vT.rgb,vT.rgb*.30+vec3(.02),b); diffuseColor.rgb=mix(dull,live,step(.5,fract(vT.w*.5)*2.)); }'); }; mesh = new T.InstancedMesh(g, m, MAX); tone = new T.InstancedBufferAttribute(new Float32Array(MAX * 4), 4); g.setAttribute('tone', tone); mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false; S.scene.add(mesh);
    K.sun(S.scene, [-7, 15, 9], [0, 3, 0], 9.5, 3.4, 0xfff0df); const rim = new T.DirectionalLight(0xbfd2ff, 2.6); rim.position.set(9, 8, -9); S.scene.add(rim); S.glow = new T.PointLight(0xffffff, 0, 6, 1.8); S.glow.position.set(0, RING, .6); S.scene.add(S.glow);
    S.camera.position.set(0, 6, 20); S.camera.lookAt(0, 3, 0); S.camera.updateProjectionMatrix(); E.mirror(S, 0, []); S.floor = K.floor(S, { size: 180, strength: .95, rough: 1.8, reach: 38, color: 0x020203, pool: [.4, .3, 8.5, .045], warm: 0xf6efe6 }); const catcher = S.catcher = new T.Mesh(new T.PlaneGeometry(60, 60), new T.ShadowMaterial({ opacity: .55 })); catcher.rotation.x = -Math.PI / 2; catcher.position.y = .004; catcher.receiveShadow = true; S.scene.add(S.floor, catcher); S.ready = true; S.size();
  };
  S.size = () => { S.tall = K.offset(S.camera, .19); S.board.position.set(...(S.tall ? [.2, 10.6, -1.4] : [3.95, 5.9, -.9])); };
  const INK = [[.86, .88, .92], [1.0, .42, .06], [.10, .36, 1.0]];
  const spawn = () => { if (balls.length >= MAX - 2) return; balls.push({ p: v(0, 0, 0), q: v(0, 0, 0), k: 0, s: 'in', fast: S.mode === 'batch', src: Math.floor(Math.random() * 3), seed: Math.random() * .98, roll: Math.random() * 6 }); };

  /* spheres under gravity inside a jar: each step moves them, then pushes apart whatever overlaps */
  const cells = new Map(), KEY = (a, b, c) => a * 73856 + b * 1931 + c;
  function physics(dt) {
    const live = balls.filter(b => b.s === 'jar' || b.s === 'fall'), sub = 3, h = dt / sub; for (let s = 0; s < sub; s++) {
      for (const b of live) { const vx = (b.p.x - b.q.x) * .998, vy = (b.p.y - b.q.y) * .999, vz = (b.p.z - b.q.z) * .998; b.q.copy(b.p); b.p.x += vx; b.p.y += vy - 11 * h * h; b.p.z += vz; }
      for (let it = 0; it < 3; it++) {
        cells.clear(); const G = R * 2.02; for (const b of live) { b.cx = Math.floor(b.p.x / G) + 20; b.cy = Math.floor(b.p.y / G); b.cz = Math.floor(b.p.z / G) + 20; const k = KEY(b.cx, b.cy, b.cz), l = cells.get(k); l ? l.push(b) : cells.set(k, [b]); }
        for (const b of live) for (let x = -1; x <= 1; x++) for (let y = -1; y <= 1; y++) for (let z = -1; z <= 1; z++) { const l = cells.get(KEY(b.cx + x, b.cy + y, b.cz + z)); if (!l) continue; for (const o of l) { if (o === b || o.id > b.id) continue; const dx = b.p.x - o.p.x, dy = b.p.y - o.p.y, dz = b.p.z - o.p.z, d2 = dx * dx + dy * dy + dz * dz; if (d2 < 4 * R * R && d2 > 1e-9) { const d = Math.sqrt(d2), m = (2 * R - d) / d * .5; b.p.x += dx * m; b.p.y += dy * m; b.p.z += dz * m; o.p.x -= dx * m; o.p.y -= dy * m; o.p.z -= dz * m; } } }
        for (const b of live) wall(b);
      }
    }
  }
  const radius = y => y > GATE + 1 ? JAR : y > GATE - .3 ? lerp(.33, JAR, Math.pow(smooth(GATE - .42, GATE + 1.05, y), .8)) : .33;
  function wall(b) { if (b.s !== 'jar') return; const r = Math.hypot(b.p.x, b.p.z), y = b.p.y, slope = y < GATE + 1 && y > GATE - .3 ? .55 : 0, m = radius(y) - R * (1 + slope * .35); if (r > m) { const k = m / r, push = r - m; b.p.x *= k; b.p.z *= k; if (slope) b.p.y += push * slope; b.q.x = lerp(b.q.x, b.p.x, .04); b.q.z = lerp(b.q.z, b.p.z, .04); } if (hatch < .5 && b.p.y < GATE - .38 + R) { b.p.y = GATE - .38 + R; b.q.y = lerp(b.q.y, b.p.y, .3); } }

  let id = 0; S.tick = dt => {
    next -= dt; if (next <= 0) { spawn(); balls[balls.length - 1].id = ++id; next = S.mode === 'batch' ? .064 : .44; }
    const held = balls.filter(b => b.s === 'jar').length; S.held = held; S.peak = Math.max(S.peak, held); if (S.mode === 'batch') { if (held >= ROOM) S.pour = true; if (held < 3) S.pour = false; } else S.pour = true; hatch = lerp(hatch, S.pour ? 1 : 0, 1 - Math.exp(-dt * 12)); flash = Math.max(0, flash - dt * 5);
    for (const b of balls) {
      if (b.s === 'in') { b.k += dt * (b.fast ? .74 : .30) * (.8 + b.k * .4); b.roll += dt * 9; inn.getPointAt(Math.min(1, b.k), b.p); if (b.k >= 1) { b.s = 'jar'; b.q.copy(b.p).sub(b.fast ? v(.035, -.002, (Math.random() - .5) * .02) : v(.0125, .03, 0)); } }
      else if (b.s === 'jar' && b.p.y < GATE - .55) { b.s = 'fall'; }
      else if (b.s === 'fall') { if (!b.read && b.p.y < RING) { b.read = true; flash = 1; S.done++; S.ondone && S.ondone(); } const r = Math.hypot(b.p.x, b.p.z); if (r > .2) { b.p.x *= .2 / r; b.p.z *= .2 / r; } if (b.p.y < OUT + .02) { b.s = 'out'; b.k = 0; b.from = b.p.clone(); } }
      else if (b.s === 'out') { b.k += dt * (.40 + b.k * .30); b.roll -= dt * 12; out.getPointAt(Math.min(1, b.k), b.p); if (b.k < .06) b.p.lerp(b.from, 1 - b.k / .06); }
    }
    physics(dt); balls = balls.filter(b => !(b.s === 'out' && b.k >= 1) && b.p.y > -2);
  };
  const M = new T.Matrix4(), Q = new T.Quaternion(), EU = new T.Euler(), ONE = v(1, 1, 1);
  S.update = (dt, now) => {
    if (!S.warm) { S.warm = true; for (let i = 0; i < 240; i++) S.tick(1 / 60); } S.tick(Math.min(dt, 1 / 40)); let n = 0; for (const b of balls) { EU.set(b.roll * .3 + b.p.x * 4, b.seed * 6, b.roll + b.p.y * 3); Q.setFromEuler(EU); mesh.setMatrixAt(n, M.compose(b.p, Q, ONE)); const c = INK[b.src]; tone.setXYZW(n, b.read ? .05 : c[0], b.read ? .72 : c[1], b.read ? .28 : c[2], b.seed + (b.read || b.src ? 1 : 0)); n++; } mesh.count = n; mesh.instanceMatrix.needsUpdate = tone.needsUpdate = true;
    gate.children.forEach(g => { g.position.x = g.userData.s * hatch * .36; }); S.ringLight.color.setRGB(1.0 + flash * 2, 2.6 + flash * 4, 1.6 + flash * 2.4); S.glow.intensity = 4 + flash * 16; S.glow.color.setRGB(.5, 1, .68); const f = S.held / ROOM, hot = f > .7; bars.forEach((m, i) => { const on = (i + .5) / 24 < Math.max(f, S.held ? .03 : 0); m.color.setRGB(...(on ? hot ? [4, .5, .15] : i > 16 ? [3, 1.6, .2] : [.2, 2.6, .9] : [.022, .025, .028])); });
    sign.write(`${S.held} IN MEMORY`, S.mode === 'batch' ? (S.pour ? 'now working through them' : 'waiting for the rest') : `never more than ${Math.max(1, S.peak)}`, S.mode === 'batch' && hot ? '#ff6a55' : '#f4f6f7', f);
    const P = E.pointer, c = S.camera, a = -.16 + P.x * .16 + Math.sin(now * .13) * .03, el = .13 - P.y * .07, r = S.tall ? 39 : 23, m = S.tall ? [.2, 5.4, 0] : [.8, 4.35, 0]; c.position.set(m[0] + Math.sin(a) * Math.cos(el) * r, m[1] + Math.sin(el) * r, m[2] + Math.cos(a) * Math.cos(el) * r); c.lookAt(...m);
  };
  S.set = mode => { S.mode = mode; S.peak = 0; };
  S.before = () => E.mirror(S, 0, [S.floor, S.catcher]);
})();
