/* car.js: a saloon made of two smooth lofts. Glass, panel gaps and lamps are formulas in the shader, so they stay sharp however close you look. */
(function () {
  'use strict';
  const T = window.THREE, K = window.Kit3; if (!T) return;
  // cubic B-spline through a list of numbers, or of points
  const spline = (list, t, closed) => {
    const n = list.length, span = closed ? n : n - 1, x = Math.min(t, .999999) * span, i = Math.floor(x), f = x - i, at = k => list[closed ? (k + n * 4) % n : Math.max(0, Math.min(n - 1, k))];
    const w = [(1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f * f + 4) / 6, (-3 * f ** 3 + 3 * f * f + 3 * f + 1) / 6, f ** 3 / 6], p = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    return Array.isArray(p[0]) ? p[0].map((_, k) => w.reduce((s, q, j) => s + q * p[j][k], 0)) : w.reduce((s, q, j) => s + q * p[j], 0);
  };
  /* rows: one list per measurement, along the car. ring: a station's measurements to its outline, half of it, bottom to top */
  K.loft = (rows, ring, along = 72, around = 64) => {
    const P = [], I = [], names = Object.keys(rows);
    for (let i = 0; i <= along; i++) {
      const u = i / along, m = {}; names.forEach(k => { m[k] = spline(rows[k], u); }); const half = ring(m), loop = [...half.map(([y, z]) => [y, z]), ...half.slice(1, -1).reverse().map(([y, z]) => [-y, z])];
      for (let j = 0; j < around; j++) { const [y, z] = spline(loop, j / around, true); P.push(m.x, z, y); }
    }
    for (let i = 0; i < along; i++) for (let j = 0; j < around; j++) { const a = i * around + j, b = i * around + (j + 1) % around, c = a + around, d = b + around; I.push(a, b, c, b, d, c); }
    for (const end of [0, along]) { const s = P.length / 3, o = end * around; let y = 0, z = 0; for (let j = 0; j < around; j++) { y += P[(o + j) * 3 + 1]; z += P[(o + j) * 3 + 2]; } P.push(P[o * 3], y / around, z / around); for (let j = 0; j < around; j++) { const a = o + j, b = o + (j + 1) % around; end ? I.push(a, b, s) : I.push(b, a, s); } }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); return g;
  };
  const twice = a => [a[0], a[0], ...a.slice(1, -1), a[a.length - 1], a[a.length - 1]], rows = o => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, twice(v)]));

  /* nose at +x, wheels on y = 0 */
  const lower = () => K.loft(rows({
    x: [2.38, 2.36, 2.22, 1.92, 1.42, .80, .10, -.70, -1.42, -1.95, -2.24, -2.37, -2.39],
    w: [.60, .74, .87, .93, .945, .935, .925, .93, .955, .935, .87, .76, .64],
    t: [.52, .66, .77, .83, .86, .87, .875, .88, .885, .86, .80, .70, .58],
    b: [.33, .24, .19, .17, .17, .16, .16, .16, .17, .19, .25, .33, .42],
    m: [.50, .50, .52, .55, .58, .59, .60, .61, .63, .65, .66, .67, .68],
    s: [.60, .65, .72, .80, .88, .925, .94, .955, .975, .985, .98, .95, .88],
    c: [.60, .68, .77, .87, .965, 1.01, 1.0, 1.0, 1.02, 1.045, 1.04, .985, .88] }),
    q => [[0, q.b], [q.w * .5, q.b], [q.w * .93, q.b], [q.w * .985, q.b + .10], [q.w, q.m], [q.w, q.m + .04], [q.t + .02, q.s - .02], [q.t, q.s], [q.t * .90, q.s * .35 + q.c * .65], [q.t * .5, q.c], [0, q.c]], 96, 72);
  const cabin = () => K.loft(rows({
    x: [1.12, 1.05, .62, .16, -.22, -.72, -1.18, -1.60, -1.98, -2.04], w: [.60, .76, .83, .845, .845, .84, .82, .78, .70, .58], t: [.55, .68, .645, .61, .60, .60, .59, .60, .62, .52],
    b: [.80, .82, .84, .86, .87, .88, .89, .90, .92, .92], h: [.93, 1.0, 1.225, 1.40, 1.455, 1.465, 1.42, 1.27, 1.075, .98] }),
    q => [[0, q.b - .15], [q.w, q.b - .15], [q.w, q.b + .02], [q.w * .995, q.b + .08], [(q.w + q.t) / 2 + .02, (q.b + q.h) / 2 + .05], [q.t + .035, q.h - .075], [q.t - .01, q.h - .02], [q.t * .6, q.h], [0, q.h + .006]], 72, 56);

  K.carShape = () => {
    const parts = [lower(), cabin()], P = [], N = [], C = [], I = []; let v = 0; parts.forEach((g, k) => { const n = g.attributes.position.count; P.push(...g.attributes.position.array); N.push(...g.attributes.normal.array); for (let i = 0; i < n; i++) C.push(k); for (const i of g.index.array) I.push(i + v); v += n; });
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('top', new T.Float32BufferAttribute(C, 1)); g.setIndex(I); return g;
  };
  K.AXLE = [1.42, -1.42]; K.WHEEL = .345;
  /* per car: colour from instanceColor; brake: how hard it is braking */
  K.carPaint = () => {
    const m = new T.MeshPhysicalMaterial({ color: 0xffffff, roughness: .30, metalness: .15, clearcoat: 1, clearcoatRoughness: .04 }); m.customProgramCacheKey = () => 'carpaint';
    m.onBeforeCompile = s => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float top; attribute float brake; varying vec3 vR,vNr; varying float vT,vB;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvR=position; vNr=normal; vT=top; vB=brake;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        varying vec3 vR,vNr; varying float vT,vB; float cglass=0., clamp1=0., cglow=0.; vec3 cemit=vec3(0.);
        float band(float d,float w){ float f=fwidth(d)+1e-5; return 1.-smoothstep(w-f,w+f,abs(d)); } float inside(float d){ float f=fwidth(d)+1e-5; return smoothstep(-f,f,d); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
        { float x=vR.x, y=vR.y, z=abs(vR.z); vec3 n=normalize(vNr);
          // wheel arches are real holes
          vec2 a=vec2(abs(x)-1.42,y-.345); if(z>.62&&length(a)<.405&&vT<.5) discard;
          float rim=band(length(a)-.415,.012)*step(.62,z)*(1.-vT);
          // glass: the side windows between the pillars, the windscreen, the rear window
          float side=smoothstep(.45,.6,abs(n.z));
          float slope=1.40-(x-.10)*.52; float win=inside(y-.985)*inside(1.355-y)*inside(slope-y+ .015-.10*step(.2,x))*inside(1.93+x*1.0-(y-1.0)*.95-.28)*inside(.88-x-(y-1.)*1.18);
          win*=1.-band(x+.52,.030)*side; win*=1.-band(x+1.34,.022)*side;
          float front=inside(x-.06-(1.40-y)*.35)*inside(.60+ (1.40-y)*.26-z)*inside(y-1.0)*inside(1.385-y);
          float back=inside(-1.20-x-(1.38-y)*.35)*inside(.52+(1.38-y)*.16-z)*inside(y-1.085)*inside(1.375-y);
          cglass=vT*clamp(win*side+front*(1.-side)+back*(1.-side),0.,1.);
          // the gaps between panels, the sill, the bumpers
          float gap=side*(1.-vT)*step(.30,y)*(band(x-.98,.006)+band(x+.52,.006)+band(x+1.18,.006)*step(.66,y));
          gap+=(1.-side)*(1.-vT)*step(.5,n.y)*(band(z-.70,.006)*step(1.05,x)*step(x,2.2)+band(z-.66,.006)*step(x,-2.02)*step(-2.32,x)+band(x-1.06,.006)*step(z,.70)+band(x+2.03,.006)*step(z,.66)); gap+=rim;
          float low=1.-smoothstep(.235,.250,y); low=max(low,step(2.0,abs(x))*(1.-inside(y-.33))*(1.-vT));
          // lamps: slim blades at the front, a full-width bar at the back
          float f1=step(1.9,x)*inside(y-.615)*inside(.70-y)*inside(z-.42)*(1.-vT), r1=step(x,-1.95)*inside(y-.795)*inside(.865-y)*(1.-vT), r2=r1*inside(z-.40);
          float grille=step(2.0,x)*inside(y-.33)*inside(.47-y)*inside(.58-z)*(1.-vT);
          diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.004),clamp(gap,0.,1.)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.010),clamp(low+grille,0.,1.)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.006,.008,.010),cglass);
          float slats=.6+.4*smoothstep(.3,.5,abs(fract(z*30.)-.5)); cemit=f1*vec3(9.,8.6,7.6)*slats+r1*vec3(.9,.03,.015)+r2*vec3(3.0,.07,.03)*(1.+vB*3.); clamp1=clamp(low+grille,0.,1.); }`)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(mix(roughnessFactor,.55,clamp1),.03,cglass);')
        .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor*=1.-max(cglass,clamp1);')
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=cemit;');
    }; return m;
  };
  /* tyre and rim in one shape; the shader tells rubber from metal by its distance from the hub */
  K.wheelShape = () => new T.CylinderGeometry(K.WHEEL, K.WHEEL, .235, 48, 1).rotateX(Math.PI / 2);
  K.wheelPaint = () => { const m = new T.MeshPhysicalMaterial({ color: 0xffffff, roughness: .5, metalness: 0 }); m.customProgramCacheKey = () => 'wheel'; m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vR;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvR=position;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vR; float rimy=0.;').replace('#include <color_fragment>', `#include <color_fragment>
      { float r=length(vR.xy), a=atan(vR.y,vR.x), f=fwidth(r)+1e-5; float spoke=abs(fract(a/6.28318*7.)-.5)*2.; float s=smoothstep(.30,.36,spoke+(.24-r)*1.2); float ring=smoothstep(.205-f,.205+f,r)*(1.-smoothstep(.245-f,.245+f,r)), hub=1.-smoothstep(.05,.05+f,r); rimy=step(.11,abs(vR.z))*max(max(ring,hub),(1.-smoothstep(.215,.215+f,r))*(1.-s)); diffuseColor.rgb=mix(vec3(.012),vec3(.55,.57,.60),rimy); }`).replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor=rimy;').replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(.8,.28,rimy);'); }; return m; };
})();
