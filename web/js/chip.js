/* chip.js: the first page and the last. A processor in the dark; your cursor is the lamp. Its lid comes off, and my name is in the silicon.
 *
 * The whole shot is worked out from one number, so it can play by itself (S.open), or run forwards and backwards under the
 * scroll bar (S.shut). The name is read from the page's own heading, letter by letter, so the two always lie on top of each other.
 */
(function () {
  'use strict';
  const T = window.THREE, E = window.Engine, K = window.Kit3; if (!T || !E) return;
  const { clamp, lerp, smooth } = E, RAD = Math.PI / 180;
  const S = E.scenes.chip = { name: 'chip', ready: false, state: 'closed', t: 0, look: { bloom: .075, vignette: .30, exposure: 1, threshold: 1.1, grain: .009 } };
  // half sizes of the board, the lid, its raised part and the silicon; then heights. One unit is about 6 mm
  const BOARD = 5, LID = 4.12, STEP = 3.55, DX = 2.08, DZ = 1.72, TOP = .60, SEAT = .40;
  const FULL = 2.8, HERE = 2.3;                                               // seconds: the whole opening, and when the page's words join in
  const U = { focus: { value: 0 }, lit: { value: 0 }, wave: { value: -1 }, tName: { value: null }, boxN: { value: new T.Vector4(0, 0, 3, 1.4) }, lampP: { value: new T.Vector3(0, 6, 0) }, glow: { value: 0 } };
  /* the square code on the lid: https://shashank-builds-ai.github.io/ as a 29 by 29 QR code, one number per row */
  const CODE = '1fcaf27f 10537241 1748205d 174f825d 175b6e5d 1046be41 1fd5557f 0009af00 15457b12 062219c9 0c779427 0e971ea2 105b3beb 070781c9 08ea547b 08a7cf2a 09695ccb 0eb351cd 10458993 09a838fa 117f09f0 00149b17 1fc45b5b 1044ed18 175f79f3 17445037 175bd639 10407fd2 1fdf899b'.split(' ').map(r => parseInt(r, 16));
  const PALE = 770;                                                           // the square the code stands on, where the laser left the metal pale and matt, so a phone can read it
  let lid, print, pale, marks = {}, floor, lamps = [], rim, parts = [], R0 = 21, R1 = 5.4, see = 2.5, tall = false, hover = 0, seated = true, thud = 0;

  const round = (w, d, r) => { const s = new T.Shape(); s.moveTo(-w + r, -d); s.lineTo(w - r, -d); s.absarc(w - r, -d + r, r, -Math.PI / 2, 0); s.lineTo(w, d - r); s.absarc(w - r, d - r, r, 0, Math.PI / 2); s.lineTo(-w + r, d); s.absarc(-w + r, d - r, r, Math.PI / 2, Math.PI); s.lineTo(-w, -d + r); s.absarc(-w + r, -d + r, r, Math.PI, Math.PI * 1.5); return s; };
  // a flat slab from y0 to y1, with softened edges
  const slab = (w, d, y0, y1, r, b = .03, seg = 3) => { const g = new T.ExtrudeGeometry(round(w - b, d - b, r), { depth: y1 - y0 - 2 * b, bevelEnabled: true, bevelThickness: b, bevelSize: b, bevelSegments: seg, curveSegments: 10 }); g.rotateX(-Math.PI / 2); g.translate(0, y0 + b, 0); g.deleteAttribute('uv'); return g; };

  /* silicon. Real chips are cut into blocks of fine parallel lines, and lines that fine split light into colours: that is worked out here, not painted */
  function silicon() {
    const m = new T.MeshPhysicalMaterial({ color: 0x1a1d24, roughness: .16, metalness: 1 }); m.customProgramCacheKey = () => 'die';
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, U); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vD,vWp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvD=position; vWp=(modelMatrix*vec4(position,1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vD,vWp; uniform float focus,lit,wave; uniform sampler2D tName; uniform vec4 boxN; uniform vec3 lampP;
        float h1(float n){ return fract(sin(n*12.9898)*43758.5453); } float h2(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
        vec3 bmp(vec3 x){ return max(1.-x*x,0.); }
        // light that has travelled u nanometres further from one line than from the next: which colours add up
        vec3 split(float u){ vec3 c=vec3(0.); for(int n=1;n<=4;n++){ float y=u/float(n)/300.-1.3333; c+=bmp(vec3(3.2*(y-.78),3.4*(y-.48),3.6*(y-.20)))/(1.+.25*float(n)); } return c; }
        // the floor plan: a rectangle cut in two, again and again, and the same few blocks repeated over the chip like real cores
        vec4 plan(vec2 p,vec2 cell,out float edge){ vec2 id=floor(p/cell), f=p-id*cell; f=mix(f,cell-f,mod(id,2.)); vec2 lo=vec2(0.),hi=cell; float s=.371; edge=min(min(f.x,cell.x-f.x),min(f.y,cell.y-f.y));
          for(int i=0;i<5;i++){ vec2 z=hi-lo; float c=.20+.60*h1(s*91.7+float(i)*7.3); if(z.x>z.y*(.75+.5*h1(s*13.1+float(i)))){ float x=lo.x+z.x*c; edge=min(edge,abs(f.x-x)); if(f.x<x){hi.x=x; s=fract(s*7.13+.171);}else{lo.x=x; s=fract(s*5.71+.533);} } else { float y=lo.y+z.y*c; edge=min(edge,abs(f.y-y)); if(f.y<y){hi.y=y; s=fract(s*6.37+.313);}else{lo.y=y; s=fract(s*4.91+.717);} } }
          return vec4(s,f-lo,hi.x-lo.x); }`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          if(vD.y>${(TOP - .01).toFixed(3)}){ vec2 p=vD.xz+vec2(${DX.toFixed(2)},${DZ.toFixed(2)}); float px=length(fwidth(p)), edge; vec4 b=plan(p,vec2(${(DX * 2 / 10).toFixed(4)},${(DZ * 2 / 7).toFixed(4)}),edge); float s=b.x;
            float side=min(min(p.x,${(DX * 2).toFixed(2)}-p.x),min(p.y,${(DZ * 2).toFixed(2)}-p.y)); float frame=smoothstep(.10,.13,side); float kind=h1(s*71.3), dir=h1(s*31.7); vec2 t2=dir<.45?vec2(1.,0.):dir<.9?vec2(0.,1.):normalize(vec2(1.,.6)); vec3 tg=vec3(t2.x,0.,t2.y); float d=mix(760.,2350.,h1(s*57.1));
            vec2 lc=b.yz; float cells=kind<.55?mix(.62,1.,step(.22,fract(lc.x*64.))*step(.18,fract(lc.y*96.))):kind<.8?mix(.55,1.,step(.35,fract(dot(lc,t2.yx)*82.))):.55+.45*h2(floor(lc*120.)); cells=mix(cells,.8,smoothstep(.0035,.010,px));
            float street=smoothstep(.0045+px*.4,.0085+px*1.1,edge); vec3 V=normalize(cameraPosition-vWp), c=vec3(0.), foil=vec3(0.);
            vec3 at[4]; at[0]=lampP; at[1]=vec3(-7.,5.5,-4.); at[2]=vec3(8.,4.,3.5); at[3]=vec3(-1.5,9.,7.); float w[4]; w[0]=.62; w[1]=.62; w[2]=.42; w[3]=.36;
            for(int i=0;i<4;i++){ vec3 H=normalize(at[i]-vWp)+V; c+=split(abs(dot(H,tg))*d)*w[i]; foil+=split(abs(dot(H,vec3(.8644,0.,.5026)))*(1500.+260.*sin(vD.x*.9+vD.z*1.3)))*w[i]; }
            float tone=.45+.75*h1(s*19.9); vec3 die=c*cells*street*tone*frame; float metal=(1.-street)*frame;
            vec2 n=(vD.xz-boxN.xy)/boxN.zw, uv=vec2(n.x+.5,.5-n.y); float nm=texture2D(tName,uv).r, soft=texture2D(tName,uv,4.6).r;
            float r=length(vD.xz*vec2(.8,1.)), front=exp(-pow((r-wave)*5.5,2.)), after=smoothstep(wave+.05,wave-.55,r);
            float lum=dot(foil,vec3(.3,.55,.15)); vec3 ink=(vec3(.34,.345,.36)+foil*1.02+.30*(1.-smoothstep(0.,.6,lum)))*mix(cells,1.,.80)*mix(.86,1.,street);
            vec3 back=die*mix(.62,.017,focus)+metal*vec3(.55,.78,1.)*front*1.7*(1.-.6*focus)+metal*vec3(.05,.06,.075)*(1.-focus);
            float on=lit*after; totalEmissiveRadiance+=mix(back,ink*1.02,nm*on)+ink*soft*on*.055*(1.-nm)+nm*front*vec3(.8,.9,1.)*.9*lit; }`)
        .replace('#include <opaque_fragment>', `if(vD.y>${(TOP - .01).toFixed(3)}) outgoingLight=totalEmissiveRadiance+(outgoingLight-totalEmissiveRadiance)*mix(1.,.10,focus);\n#include <opaque_fragment>`);
    }; return m;
  }

  /* drawings in white on black, as sharp as this window needs */
  const sheet = (n, draw) => { const t = K.canvas(n, n, c => { c.fillStyle = '#000'; c.fillRect(0, 0, n, n); c.scale(n / 2048, n / 2048); c.fillStyle = c.strokeStyle = '#fff'; c.textBaseline = 'alphabetic'; draw(c, 2048); }); t.colorSpace = T.NoColorSpace; return t; };
  /* gold lines under the lacquer, running out from the silicon to the edge */
  const gold = (c, W) => {
    const u = W / (BOARD * 2), at = v => W / 2 + v * u; let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }; c.strokeStyle = '#9a9a9a'; c.lineCap = c.lineJoin = 'round';
    for (let q = 0; q < 4; q++) { c.save(); c.translate(W / 2, W / 2); c.rotate(q * Math.PI / 2); const from = (q % 2 ? 2.05 : 3.42) * u, half = (q % 2 ? 3.2 : 1.75) * u, n = q % 2 ? 58 : 36; for (let i = 0; i < n; i++) { const a = (i / (n - 1) * 2 - 1) * half, b = a * (q % 2 ? 1.32 : 2.35) + (rnd() - .5) * 5, out = 4.72 * u - (i % 3) * 14, bend = from + 24 + Math.abs(b - a) * .15 + (half - Math.abs(a)) * .16; c.lineWidth = i % 5 ? 2.6 : 4.4; c.beginPath(); c.moveTo(from, a); c.lineTo(bend, a); c.lineTo(Math.min(out, bend + Math.abs(b - a)), b); c.lineTo(out, b); c.stroke(); c.fillStyle = '#d0d0d0'; c.beginPath(); c.arc(out, b, 5.4, 0, 7); c.fill(); } c.restore(); }
    c.fillStyle = '#fff'; for (let i = 0; i < 46; i++) for (const e of [-1, 1]) { const v = (i / 45 * 2 - 1) * 4.5; c.fillRect(at(v) - 7, at(e * 4.86) - 11, 14, 22); c.fillRect(at(e * 4.86) - 11, at(v) - 7, 22, 14); } c.beginPath(); c.moveTo(at(-4.62), at(4.62)); c.lineTo(at(-4.30), at(4.62)); c.lineTo(at(-4.62), at(4.30)); c.fill(); for (const [x, z] of [[4.45, 4.45], [4.45, -4.45], [-4.45, -4.45]]) { c.beginPath(); c.arc(at(x), at(z), 15, 0, 7); c.fill(); }
  };
  /* what the laser burnt into the lid */
  const dot = (c, w) => { c.beginPath(); c.arc(w - 190, 190, 46, 0, 7); c.fill(); };
  const front = (c, w) => {
    c.font = '700 330px "Mona Wide"'; c.fillText('SN', 118, 430); c.font = '540 104px "Mona Sans"'; c.fillText(String(new Date().getFullYear()), 130, 590); c.font = '560 126px "Mona Sans"'; c.fillText('AI/ML engineer', 128, w - 256); c.font = '540 97px "Mona Sans"'; c.fillText('shashank-builds-ai', 130, w - 126); dot(c, w);
    const n = CODE.length, q = PALE / (n + 6), at = w - 104 - PALE + q * 3; CODE.forEach((row, y) => { for (let x = 0; x < n; x++) if (row >> (n - 1 - x) & 1) c.fillRect(at + x * q, at + y * q, q + .6, q + .6); });
  };
  const back = (c, w) => { c.textAlign = 'center'; c.font = '600 372px "Mona Sans"'; c.fillText('Let\u2019s talk', w / 2, w / 2 + 120); dot(c, w); };

  S.build = () => {
    S.scene = new T.Scene(); S.camera = new T.PerspectiveCamera(24, 1, .3, 260); S.scene.environment = K.studio([[-8, 34, -30, 60, 8, 3.6], [-46, 14, 10, 6, 44, 2.6, .3], [46, 12, -6, 6, 34, 2.0, -.5], [10, 44, 14, 26, 10, .8]], .010, 256); S.scene.environmentIntensity = .8;
    const add = (g, m) => { const o = new T.Mesh(g, m); S.scene.add(o); return o; }, fine = window.SMALL ? 1024 : E.w > 4200 ? 4096 : 2048;
    // the board, with its gold, and the dark glassy layer that carries the silicon
    add(slab(BOARD, BOARD, .05, SEAT, .22, .025), K.plain(0x0b1110, .34, { clearcoat: .7, clearcoatRoughness: .22 }));
    const lines = add(new T.PlaneGeometry(BOARD * 2, BOARD * 2), new T.MeshPhysicalMaterial({ color: 0xd9a24a, metalness: 1, roughness: .30, transparent: true, alphaMap: sheet(fine, gold), depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 })); lines.rotation.x = -Math.PI / 2; lines.position.y = SEAT + .003;
    add(slab(3.42, 2.02, SEAT, SEAT + .055, .04, .012, 2), K.plain(0x0c0e14, .10, { clearcoat: 1, clearcoatRoughness: .05, metalness: .5 }));
    add(slab(DX, DZ, SEAT + .055, TOP, .035, .010, 2), silicon());
    // six stacks of memory, and the small parts round the edge
    const mem = []; for (const x of [-1, 1]) for (const z of [-1, 0, 1]) { const g = slab(.53, .50, SEAT + .055, TOP - .005, .03, .012, 2); g.translate(x * 2.74, 0, z * 1.18); mem.push(g); } add(T.mergeGeometries(mem), K.plain(0x101217, .20, { clearcoat: 1, clearcoatRoughness: .08 }));
    const spots = []; for (let i = 0; i < 15; i++) for (const e of [-1, 1]) { const v = (i / 14 * 2 - 1) * 3.9; spots.push([v, e * 4.52, 0], [e * 4.52, v, 1]); } for (let i = 0; i < 26; i++) for (const e of [-1, 1]) spots.push([(i / 25 * 2 - 1) * 3.05, e * 2.62, 1], [(i / 25 * 2 - 1) * 3.05, e * 2.98, 1]);
    parts = [new T.InstancedMesh(new T.RoundedBoxGeometry(.15, .11, .13, 1, .02), K.plain(0x6e5a45, .42), spots.length), new T.InstancedMesh(T.mergeGeometries([-1, 1].map(s => { const g = new T.RoundedBoxGeometry(.055, .122, .142, 1, .018); g.translate(s * .092, 0, 0); return g; })), K.metal({ set: { color: 0xc9cbce, roughness: .3 }, grain: .2 }), spots.length)]; const M = new T.Matrix4(); spots.forEach(([x, z, r], i) => { M.makeRotationY(r ? Math.PI / 2 : 0); M.setPosition(x, SEAT + .058, z); parts.forEach(o => o.setMatrixAt(i, M)); }); S.scene.add(...parts);
    // the lid: nickel over copper
    lid = new T.Group(); lid.add(new T.Mesh(T.mergeGeometries([slab(LID, LID, SEAT + .02, SEAT + .27, .42, .05, 5), slab(STEP, STEP, SEAT + .20, SEAT + .72, .40, .06, 6)]), K.metal({ set: { color: 0xb9bbbf, roughness: .30 }, grain: .8, scale: 34 }))); marks = { front: sheet(fine, front), back: sheet(fine, back) };
    print = new T.Mesh(new T.PlaneGeometry(STEP * 2 - .16, STEP * 2 - .16), new T.MeshPhysicalMaterial({ color: 0x17181a, metalness: .3, roughness: .8, transparent: true, alphaMap: marks.front, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 })); print.rotation.x = -Math.PI / 2; print.position.y = SEAT + .723; print.renderOrder = 1; lid.add(print); const u = (STEP * 2 - .16) / 2048, side = PALE * u, off = STEP - .08 - 104 * u - side / 2; pale = new T.Mesh(new T.PlaneGeometry(side, side), new T.MeshPhysicalMaterial({ color: 0xbabdc3, roughness: .92, emissive: 0xf2f5ff, emissiveIntensity: .17, polygonOffset: true, polygonOffsetFactor: -1 })); pale.rotation.x = -Math.PI / 2; pale.position.set(off, SEAT + .7215, off); lid.add(pale); S.scene.add(lid);
    // light that gets out from under the lid as it lifts
    rim = add(new T.PlaneGeometry(LID * 2 + 1.6, LID * 2 + 1.6), new T.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, blending: T.AdditiveBlending, vertexShader: 'varying vec2 p; void main(){ p=position.xy; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `varying vec2 p; uniform float glow; void main(){ vec2 q=abs(p)-vec2(${(LID - .42).toFixed(2)}); float d=length(max(q,0.))-.42; float a=exp(-max(d,0.)*5.)*smoothstep(-.5,0.,d); float h=atan(p.y,p.x)*.9+length(p)*.5; vec3 c=.55+.45*cos(6.2832*(h+vec3(0.,.33,.67))); gl_FragColor=vec4(mix(vec3(1.),c,.72)*a*glow,1.); }` })); rim.rotation.x = -Math.PI / 2; rim.position.y = SEAT + .02; rim.renderOrder = 2;
    lamps = [K.lamp(S.scene, [-3, 10, -10], [0, 0, 0], 16, 2.6, 6, 0xeef3ff), K.lamp(S.scene, [-12, 5, 5], [0, 0, 0], 2, 8, 2.6, 0xfff0de), K.lamp(S.scene, [0, 9, 5], [0, .5, 0], 3.5, 3.5, 1.2)];
    E.mirror(S, 0, []); floor = K.floor(S, { size: 120, strength: .40, rough: 2.0, reach: 34, y: 0 }); S.scene.add(floor); S.ready = true; S.size(E.W, E.H);
  };
  S.size = (W, H) => { const c = S.camera, t = Math.tan(c.fov * RAD / 2); c.aspect = W / H; c.updateProjectionMatrix(); tall = c.aspect < .9; see = Math.min(2.55, DX * 1.86 / c.aspect); R1 = see / 2 / t; R0 = tall ? 7.1 / (t * c.aspect) : Math.max(7.9 / (t * c.aspect), 6.25 / t); S.write(); };

  /* read the heading where the browser put it, and write it into the silicon at the size it has once the camera has arrived */
  S.write = () => {
    const head = document.querySelector('#top .hello h1'); if (!head || !S.ready) return; const box = head.closest('.stick').getBoundingClientRect(), list = Type.read([head]).map(l => ({ ...l, x: l.x - box.left, y: l.y - box.top, top: l.top - box.top, ink: '#fff' })); if (!list.length) return; const pad = 44, x0 = Math.min(...list.map(l => l.x)) - pad, x1 = Math.max(...list.map(l => l.x + l.w)) + pad, y0 = Math.min(...list.map(l => l.top)) - pad, y1 = Math.max(...list.map(l => l.top + l.h)) + pad, k = see / E.H, q = Math.min(E.ratio * 1.2, 8192 / (x1 - x0));
    const c = document.createElement('canvas'); c.width = Math.round((x1 - x0) * q); c.height = Math.round((y1 - y0) * q); const x = c.getContext('2d'); x.fillStyle = '#000'; x.fillRect(0, 0, c.width, c.height); Type.paint(x, list, q, x0, y0); const t = new T.CanvasTexture(c); t.colorSpace = T.NoColorSpace; t.anisotropy = E.sharp; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter;
    if (U.tName.value) U.tName.value.dispose(); U.tName.value = t; U.boxN.value.set(((x0 + x1) / 2 - E.W / 2) * k, ((y0 + y1) / 2 - E.H / 2) * k, (x1 - x0) * k, (y1 - y0) * k);
  };

  const ease = t => { t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10); };
  /* k: 0 beside the chip, 1 close above the silicon. rise: how far the lid is off. The rest is light */
  const opening = t => ({ k: ease((t - .30) / 2), rise: smooth(0, .16, t) * .12 + Math.pow(clamp((t - .22) / 1.15), 2.1), wave: lerp(-.4, 3.6, smooth(1.35, 2.65, t)), lit: smooth(1.3, 1.5, t), focus: smooth(1.25, 2.35, t), glow: .9 * smooth(0, .12, t) * (1 - smooth(.35, .95, t)), side: -1, last: 0 });
  const ending = u => { const f = clamp((u - .34) / .60); return { k: 1 - ease(u * 1.02), rise: Math.pow(1 - f, 2.1), wave: -1, lit: 0, focus: 0, glow: .6 * smooth(.74, .90, u) * (1 - smooth(.93, 1, u)), side: tall ? -1 : 1, last: smooth(.15, .95, u) }; };

  S.open = () => { if (S.state !== 'closed') return; S.state = 'opening'; S.t = 0; S.write(); if (S.onopen) S.onopen(); };
  S.jump = () => { S.state = 'open'; S.t = FULL; };
  /* the last page: 0 is close above the silicon, 1 is shut, with the last words on the lid */
  S.shut = u => { if (S.last === undefined || S.last === null) { S.last = u; seated = u > .94; print.material.alphaMap = marks.back; pale.visible = false; } S.last = clamp(u); };
  /* and back to the first page */
  S.front = () => { if (S.last === undefined || S.last === null) return; S.last = null; print.material.alphaMap = marks.front; pale.visible = true; S.jump(); };
  const under = (px, py) => { const q = new T.Vector3(px / E.W * 2 - 1, -(py / E.H * 2 - 1), .5).unproject(S.camera).sub(S.camera.position).normalize(), d = (TOP - S.camera.position.y) / q.y; return [S.camera.position.x + q.x * d, S.camera.position.z + q.z * d]; };

  S.update = (dt, time) => {
    const P = E.pointer, c = S.camera, calm = E.reduced ? 0 : 1, end = S.last !== undefined && S.last !== null, seen = P.seen && !P.touch;
    if (!end && S.state !== 'closed') { S.t = Math.min(FULL, S.t + dt); if (S.state === 'opening' && S.t >= HERE) { S.state = 'open'; S.onarrive && S.onarrive(); } }
    const p = end ? ending(S.last) : opening(S.state === 'closed' ? 0 : S.t), rest = end ? S.last >= .999 : S.state === 'closed', at = seen && rest ? under(P.px, P.py) : [99, 99]; hover = lerp(hover, rest && Math.abs(at[0]) < LID && Math.abs(at[1]) < LID ? 1 : 0, 1 - Math.exp(-dt * 7)); const { k } = p, up = p.rise + hover * .075 * (1 - k);
    U.focus.value = p.focus; U.lit.value = p.lit; U.wave.value = p.wave; U.glow.value = p.glow + (rest ? hover * .42 + (.05 + .05 * Math.sin(time * 1.3)) * calm : 0);
    if (end) { const on = S.last > .94; if (on && !seated && calm) { thud = 1; dispatchEvent(new CustomEvent('sound', { detail: 'shut' })); } seated = on; } thud = Math.max(0, thud - dt * 5);
    lid.visible = up < .98; lid.position.set(-up * up * 3.2, up * 7.2, -up * up * 7.5); lid.rotation.set(-up * .85, 0, up * .32); rim.visible = U.glow.value > .004;
    const ix = seen ? P.x : Math.sin(time * .31) * .6, iy = seen ? P.y : Math.sin(time * .26 + 1) * .45, far = R0 * (1 + p.last * (tall ? .04 : .20)), az = lerp((tall ? p.side * 38 : p.side * 30) + ix * 8 * calm, 0, k) * RAD, el = lerp((tall ? 47 : 41 - 5 * p.last) + iy * -4 * calm, 90, k) * RAD, R = Math.exp(lerp(Math.log(far), Math.log(R1), k)), ty = lerp((tall ? .2 : -.62) - p.last * far * (tall ? .075 : .058), TOP, k);
    c.position.set(Math.sin(az) * Math.cos(el) * R + ix * .22 * k * calm, ty + Math.sin(el) * R + thud * .03, Math.cos(az) * Math.cos(el) * R - iy * .16 * k * calm); c.up.set(-Math.sin(az) * Math.sin(el), Math.cos(el), -Math.cos(az) * Math.sin(el)); c.lookAt(0, ty, 0); c.updateMatrixWorld();
    // the cursor is a lamp over the chip: it slides along the lid, and changes the colours in the silicon
    U.lampP.value.set(lerp(ix * 6, ix * 4.2 + Math.sin(time * .4) * .5 * calm, k), 5.5, lerp(-iy * 5, -iy * 3.4 + 1.2, k)); lamps[0].position.x = -3 + ix * 7; lamps[0].lookAt(0, 0, 0); lamps[0].intensity = lerp(6, .6, k) * (tall ? .5 : 1); lamps[1].intensity = lerp(2.6, .3, k); lamps[2].position.set(ix * 6, 9, 5 - iy * 4); lamps[2].lookAt(0, .5, 0); lamps[2].intensity = lerp(1.2, .2, k); floor.visible = k < .8;
  };
  S.before = () => { if (floor.visible) E.mirror(S, 0, [floor, rim, ...parts]); };
})();
