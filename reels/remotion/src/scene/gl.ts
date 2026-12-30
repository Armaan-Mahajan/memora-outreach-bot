// Draws a scene with three.js. A shot's draw() is run again for every frame: each call puts an object into a pool of its form
// and material, so hundreds of objects cost a handful of draw calls. Nothing is kept from the frame before.
import * as THREE from 'three';
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js';
import { type Frame, type M34, type P2, type Turn, type V3, ID, add, apply, cross, frame, len, lerp, mix, mul, sub, unit } from './math.ts';
import { camOf, sweep } from './cam.ts';
import { moment, shotAt } from './clock.ts';
import { shotOf } from './flat.ts';
import { type Skin, color, skin } from './look.ts';
import { type Loader, type Shape, makeMaterials } from './materials.ts';
import { type Form, FORMS } from './shapes.ts';
import { carve } from './carve.ts';
import { type Built, buildPlace, from } from './places.ts';
import * as sky from './sky.ts';
import type { Cam, Draw, Look, Mood, Paint, Planet, Resolved, Scene } from './types.ts';

const col = (c: string, k = 1) => new THREE.Color(color(c)).multiplyScalar(k);
const loader = (asset: (n: string) => string): Loader => { const tl = new THREE.TextureLoader(), hl = new RGBELoader().setDataType(THREE.FloatType), kept: Record<string, Promise<THREE.Texture>> = {};
  return { tex: (n, o = {}) => kept[n] ??= tl.loadAsync(asset(n)).then(t => { if (o.srgb !== false) t.colorSpace = THREE.SRGBColorSpace; if (o.repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t; }),
    light: (r, n, [keep, tint, cap]) => kept[n + keep + tint + cap] ??= hl.loadAsync(asset(n)).then(t => { const d = t.image.data as unknown as Float32Array, s = d.length / (t.image.width * t.image.height); let mean = 0; for (let i = 0; i < d.length; i += s * 7) mean += Math.min(cap, d[i + 1]); mean *= 7 * s / d.length; const lift = .34 * mean;   // a little light from everywhere, so metal never mirrors pure black
      for (let i = 0; i < d.length; i += s) { const l = d[i] * .2126 + d[i + 1] * .7152 + d[i + 2] * .0722, c = Math.min(1, cap / Math.max(l, 1e-6)); for (let j = 0; j < 3; j++) d[i + j] = ((l + (d[i + j] - l) * keep) * c + lift) * tint[j]; }
      t.mapping = THREE.EquirectangularReflectionMapping; const p = new THREE.PMREMGenerator(r), e = p.fromEquirectangular(t).texture; p.dispose(); t.dispose(); return e; }) }; };

/** objects of one form and material */
class Pool { mesh: THREE.InstancedMesh; n = 0; idle = 0; cap = 0; constructor(public geo: THREE.BufferGeometry, public mat: THREE.Material, public root: THREE.Group, public solid: boolean, public order: number) { this.grow(8); }
  grow(cap: number) { const old = this.mesh, m = new THREE.InstancedMesh(this.geo, this.mat, cap); m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3), 3); if (old) { m.instanceMatrix.array.set(old.instanceMatrix.array); m.instanceColor.array.set(old.instanceColor!.array); this.root.remove(old); old.dispose(); }
    m.frustumCulled = false; m.castShadow = this.solid; m.receiveShadow = this.solid; m.renderOrder = this.order; this.mesh = m; this.cap = cap; this.root.add(m); }
  put(m: M34, c: THREE.Color) { if (this.n === this.cap) this.grow(this.cap * 4); this.mesh.instanceMatrix.array.set([m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0, m[3], m[7], m[11], 1], this.n * 16); this.mesh.instanceColor!.array.set([c.r, c.g, c.b], this.n * 3); this.n++; }
  close() { this.idle = this.n ? 0 : this.idle + 1; this.mesh.count = this.n; this.mesh.visible = this.n > 0; this.mesh.instanceMatrix.needsUpdate = this.mesh.instanceColor!.needsUpdate = true; } }

/** lines and blobs of light: strips and squares that face the camera. How much they cover what is behind them follows their brightness (in a
 * reflection a faint edge would count as solid black), and what is under water is not in the reflection (uWet: drawing that one) */
const lights = (root: THREE.Group) => { const cap = 1200; const make = (strip: boolean) => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = 0;
  const A = new THREE.InstancedBufferAttribute(new Float32Array(3 * cap), 3), B = new THREE.InstancedBufferAttribute(new Float32Array(3 * cap), 3), C = new THREE.InstancedBufferAttribute(new Float32Array(4 * cap), 4); g.setAttribute('aA', A); g.setAttribute('aB', B); g.setAttribute('aC', C);
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, side: THREE.DoubleSide, uniforms: { uWet: { value: 0 } }, blending: THREE.CustomBlending, blendEquation: strip ? THREE.MaxEquation : THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
    vertexShader: strip ? `uniform float uWet; attribute vec3 aA, aB; attribute vec4 aC; varying vec2 vU; varying vec4 vC; varying float vS; void main(){ float W = floor(aC.a) / 1000.; vS = fract(aC.a) * 10.; vec3 A=aA, B=aB; if(uWet>.5){ if(max(A.y,B.y)<=0.) W=0.; else if(A.y<0.) A=mix(B,A,B.y/(B.y-A.y)); else if(B.y<0.) B=mix(A,B,A.y/(A.y-B.y)); } vec3 a=(modelViewMatrix*vec4(A,1.)).xyz, b=(modelViewMatrix*vec4(B,1.)).xyz; float near=-.12; if(a.z>near && b.z<near) a=mix(b,a,(near-b.z)/(a.z-b.z)); if(b.z>near && a.z<near) b=mix(a,b,(near-a.z)/(b.z-a.z));
        vec3 p=mix(a,b,position.y); vec3 s=normalize(cross(b-a,p)); p+=s*position.x*W; p*=1.-.03*W/max(length(p),.3); vU=position.xy; vC=aC; gl_Position=projectionMatrix*vec4(p,1.); }`
      : `uniform float uWet; attribute vec3 aA, aB; attribute vec4 aC; varying vec2 vU; varying vec4 vC; varying float vS; void main(){ vS = 4.; vec4 p = modelViewMatrix * vec4(aA, 1.); p.xy += (position.xy * vec2(1., 2.) - vec2(0., 1.)) * aB.x * (uWet > .5 && aA.y <= 0. ? 0. : 1.); vU = position.xy * vec2(1., 2.) - vec2(0., 1.); vC = aC; gl_Position = projectionMatrix * p; }`,
    fragmentShader: strip ? `varying vec2 vU; varying vec4 vC; varying float vS; void main(){ float x=abs(vU.x); float f=exp(-x*x*vS)*(1.-x*x); vec3 c=vC.rgb*f; gl_FragColor=vec4(c,min(1.,max(c.r,max(c.g,c.b))));\n#include <colorspace_fragment>\n }`
      : `varying vec2 vU; varying vec4 vC; varying float vS; void main(){ float r=length(vU); if (r>=1.) discard; float f=(exp(-r*r*vS)*.75+exp(-r*r*30.)*.6)*(1.-r*r); vec3 c=vC.rgb*f; gl_FragColor=vec4(c,min(1.,max(c.r,max(c.g,c.b))));\n#include <colorspace_fragment>\n }` }));
  m.frustumCulled = false; m.renderOrder = 20; root.add(m); let n = 0; return { mesh: m, open: () => { n = 0; }, add: (a: V3, b: V3, c: THREE.Color, w: number) => { if (n >= cap) throw new Error(`scene: more than ${cap} beams in one frame`); A.setXYZ(n, ...a); B.setXYZ(n, ...b); C.setXYZW(n, c.r, c.g, c.b, w); n++; }, close: () => { g.instanceCount = n; m.visible = n > 0; A.needsUpdate = B.needsUpdate = C.needsUpdate = true; } }; };
  return { strips: make(true), blobs: make(false) }; };

const UP = new THREE.Vector3(0, 1, 0);
/** a unit shape standing on a, reaching b, r wide */
const along = (a: V3, b: V3, r: number): M34 => { const d = sub(b, a), L = len(d) || 1e-6, q = new THREE.Quaternion().setFromUnitVectors(UP, new THREE.Vector3(...unit(d))), x = new THREE.Vector3(1, 0, 0).applyQuaternion(q), z = new THREE.Vector3(0, 0, 1).applyQuaternion(q); const k = 1 / L; void k;
  return [x.x * r, d[0], z.x * r, a[0], x.y * r, d[1], z.y * r, a[1], x.z * r, d[2], z.z * r, a[2]]; };
/** a flat round shape at a point, facing an axis */
const facing = (at: V3, axis: V3, r: number): M34 => { const m = along([0, 0, 0], unit(axis), 1); return [m[0] * r, m[1] * r, m[2] * r, at[0], m[4] * r, m[5] * r, m[6] * r, at[1], m[8] * r, m[9] * r, m[10] * r, at[2]]; };

const GLOBES: Record<Exclude<Planet, 'sun'>, { files: [string, string?, string?]; air?: string; bump: number; edge: number; bright?: number; tilt: number; rings?: boolean }> = {
  earth: { files: ['earth.jpg', 'earth-night.jpg', 'clouds.jpg'], air: '#5aa8ff', bump: 1.2, edge: .10, bright: 1.75, tilt: 23.4 }, moon: { files: ['moon.jpg'], bump: 3.2, edge: .015, bright: 1.25, tilt: 1.5 }, mars: { files: ['mars.jpg'], air: '#e0a070', bump: 1.6, edge: .05, bright: 1.55, tilt: 25.2 },
  jupiter: { files: ['jupiter.jpg'], bump: .1, edge: .07, bright: 1.35, tilt: 3.1 }, saturn: { files: ['saturn.jpg'], bump: 0, edge: .07, bright: 1.35, tilt: 26.7, rings: true } };

export type Stage = { draw: (scene: Scene, R: Resolved, T: number, out: CanvasRenderingContext2D, samples?: number) => Promise<number> };
export function makeStage(asset: (n: string) => string, W: number, H: number): Stage {
  const gl = document.createElement('canvas'); gl.width = W; gl.height = H; const r = new THREE.WebGLRenderer({ canvas: gl, antialias: true, preserveDrawingBuffer: true }); r.setPixelRatio(1); r.setSize(W, H, false);
  let broken = ''; r.debug.onShaderError = (c, prog, vs, fs) => { const why = [vs, fs].map(x => c.getShaderInfoLog(x) ?? '').join(' ').trim() || c.getProgramInfoLog(prog) || '?'; const line = +(/ERROR: 0:(\d+)/.exec(why)?.[1] ?? 0), src = (c.getShaderInfoLog(fs) ? c.getShaderSource(fs) : c.getShaderSource(vs))!.split('\n'); broken ||= `a shader does not compile: ${why.slice(0, 400)}\n${src.slice(Math.max(0, line - 4), line + 2).join('\n').slice(0, 1200)}`; };
  r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; r.toneMapping = THREE.ACESFilmicToneMapping; const L = loader(asset), px = H / 1920, res = new THREE.Vector2(W, H);
  const world = new THREE.Scene(), root = new THREE.Group(), cam = new THREE.PerspectiveCamera(40, W / H, .05, 1500); world.add(root);
  const mirror = new THREE.WebGLRenderTarget(W >> 1, H >> 1, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }), near = new THREE.WebGLRenderTarget(256, 256), soft = new THREE.WebGLRenderTarget(256, 256);
  let mats: ReturnType<typeof makeMaterials>; const ready = Promise.all([L.tex('mat/wood.jpg', { repeat: true }), L.tex('mat/stone.jpg', { repeat: true })]).then(([wood, stone]) => { mats = makeMaterials({ wood, stone }); });

  // ---- light
  const key = new THREE.DirectionalLight('#fff', 1), fills = [new THREE.DirectionalLight(), new THREE.DirectionalLight()], lamp = new THREE.PointLight('#fff', 0, 0, 1.6); key.castShadow = true; key.shadow.mapSize.set(1536, 1536); key.shadow.bias = -.0005; world.add(key, key.target, ...fills, lamp);
  const catcher = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShadowMaterial({ opacity: .5, depthWrite: false })); catcher.rotation.x = -Math.PI / 2; catcher.position.y = .004; catcher.receiveShadow = true; catcher.renderOrder = -4;
  // the soft dark where things stand on the ground: their height seen from below, blurred
  const below = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), depth = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: `varying float vZ; void main(){ vec4 p = vec4(position, 1.);\n#ifdef USE_INSTANCING\n p = instanceMatrix * p;\n#endif\n gl_Position = projectionMatrix * modelViewMatrix * p; vZ = gl_Position.z * .5 + .5; }`, fragmentShader: `varying float vZ; void main(){ float k = 1. - clamp(vZ, 0., 1.); gl_FragColor = vec4(k * k, 0., 0., 1.); }` });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: { uIn: { value: near.texture } }, vertexShader: `varying vec2 vU; void main(){ vU = uv; gl_Position = vec4(position.xy, 0., 1.); }`, fragmentShader: `uniform sampler2D uIn; varying vec2 vU; void main(){ float s = 0., w = 0.; for (int i = -4; i <= 4; i++) for (int j = -4; j <= 4; j++) { vec2 o = vec2(float(i), float(j)); float k = exp(-dot(o, o) * .11); s += texture2D(uIn, vU + o * .0062).r * k; w += k; } gl_FragColor = vec4(s / w, 0., 0., 1.); }`, depthTest: false, depthWrite: false })); quad.frustumCulled = false; const flatScene = new THREE.Scene(); flatScene.add(quad);
  const foot = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uIn: { value: soft.texture }, uM: { value: new THREE.Matrix4() }, uK: { value: .6 } }, vertexShader: `varying vec2 vU; uniform mat4 uM; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vec4 q = uM * w; vU = q.xy * .5 + .5; gl_Position = projectionMatrix * viewMatrix * w; }`, fragmentShader: `uniform sampler2D uIn; uniform float uK; varying vec2 vU; void main(){ gl_FragColor = vec4(0., 0., 0., texture2D(uIn, vU).r * uK); }` })); foot.rotation.x = -Math.PI / 2; foot.position.y = .008; foot.renderOrder = -3; world.add(catcher, foot);

  // ---- things
  const pools = new Map<string, Pool>(), geos = new Map<string, { g: THREE.BufferGeometry; used: number }>(), glow = lights(root); let tickNo = 0;
  const cards = new Map<string, { o: THREE.Mesh; used: boolean }>(), globes = new Map<string, { b: ReturnType<typeof sky.planet> | ReturnType<typeof sky.sunBall>; used: boolean }>(); let wait: Promise<unknown>[] = [], mood: Mood = {}, at: M34 = ID;
  const put = (form: Form, k: Skin, m: M34, o: Shape = {}, tint?: string) => { if (k.opacity <= .01) return; const [mk, mt] = mats.get(k, o), id = form[0] + '#' + mk; let p = pools.get(id);
    if (!p) { let e = geos.get(form[0]); if (!e) geos.set(form[0], e = { g: form[1](), used: tickNo }); pools.set(id, p = new Pool(e.g, mt, root, k.mat !== 'glow' && k.opacity > .85 && k.glow < .25, k.opacity < 1 ? 3 : 0)); } const e = geos.get(form[0])!; e.used = tickNo;
    p.put(mul(at, m), col(tint ?? k.color, k.mat === 'glow' ? 1.05 + .55 * (k.glow || .5) : 1)); };
  const world3 = (p: V3) => apply(at, p), scale = () => Math.cbrt(Math.abs(at[0] * (at[5] * at[10] - at[6] * at[9]) - at[1] * (at[4] * at[10] - at[6] * at[8]) + at[2] * (at[4] * at[9] - at[5] * at[8])));
  const g: Draw = {
    ball: (p, s, l) => put(FORMS.ball(), skin(l), frame({ at: p, size: s })),
    rod: (a, b, s, l) => put(FORMS.rod(), skin(l), along(a, b, s)),
    pill: (a, b, s, l) => { const k = skin(l); put(FORMS.rod(), k, along(a, b, s)); put(FORMS.ball(), k, frame({ at: a, size: s })); put(FORMS.ball(), k, frame({ at: b, size: s })); },
    box: (p, s, l, turn) => put(FORMS.box(), skin(l), frame({ at: p, turn, size: s }), { box: true }),
    ring: (p, s, thick, l, axis = [0, 1, 0]) => put(FORMS.ring(thick / s), skin(l), facing(p, axis, s)),
    disc: (p, s, h, l, axis = [0, 1, 0], hole = 0) => put(FORMS.coin(h / s, hole / s), skin(l), facing(p, axis, s)),
    cone: (a, b, s, l) => put(FORMS.cone(), skin(l), along(a, b, s)),
    arrow: (a, b, s, l) => { const k = skin(l), d = sub(b, a), n = len(d); if (n < 1e-4) return; const h = Math.min(6 * s, .5 * n), m = mix(a, b, 1 - h / n); put(FORMS.rod(), k, along(a, add(m, d, .02 / n), s)); put(FORMS.cone(), k, along(m, b, 2.5 * s * Math.min(1, h / (6 * s)))); },
    tube: (pts, s, l, closed = false) => { if (pts.length > 1) put(FORMS.tube(pts, s, closed), skin(l), ID); },
    slab: (o, h, l, holes = []) => put(FORMS.slab(o, h, holes), skin(l), ID),
    sculpt: (key, d, tint, lo, hi, step, l) => put(['sculpt' + key, () => carve(d, tint, lo, hi, step)], skin(l), ID, { paint: true }),
    sheet: (f, l, n = [48, 48]) => put(FORMS.sheet(f, n[0], n[1]), skin(l), ID, { double: true }),
    turned: (p, l) => put(FORMS.turned(p), skin(l), ID, { double: true }),
    solid: (p, f, l) => put(FORMS.solid(p, f), skin(l), ID),
    dots: (pts, s, l, colors) => { const k = skin(l), big = pts.length < 60; pts.forEach((p, i) => put(big ? FORMS.ball() : FORMS.dot(), k, frame({ at: p, size: typeof s === 'number' ? s : s[i] }), {}, colors?.[i])); },
    beam: (a, b, w, c = 'amber', k = 1) => { if (k <= .003) return; const A = world3(a), B = world3(b), z = w * scale(), hot = col(c).lerp(new THREE.Color(1, 1, 1), .45).multiplyScalar(1.7 * k), halo = col(c).multiplyScalar(.55 * k); glow.strips.add(A, B, halo, Math.max(1, Math.round(z * 5200)) + .7); glow.strips.add(A, B, hot, Math.max(1, Math.round(z * 1000)) + .32); },
    glow: (p, s, c = 'amber', k = 1) => { if (k > .003) glow.blobs.add(world3(p), [s * scale(), 0, 0], col(c, k), 0); },
    card: (p, w, h, id, paint: Paint, o = {}) => { const per = o.px ?? 160, cw = Math.min(2048, Math.round(w * per)), ch = Math.min(2048, Math.round(h * per)), kid = `${id}|${cw}|${ch}|${o.lit !== false}`; let c = cards.get(kid);
      if (!c) { const cv = document.createElement('canvas'); cv.width = cw; cv.height = ch; paint(cv.getContext('2d')!, cw, ch); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
        const m = o.lit === false ? new THREE.MeshBasicMaterial({ map: t, transparent: true, side: THREE.DoubleSide, toneMapped: false }) : new THREE.MeshStandardMaterial({ map: t, transparent: true, alphaTest: .02, roughness: .8, side: THREE.DoubleSide }); const q = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), m); q.castShadow = q.receiveShadow = o.lit !== false; q.matrixAutoUpdate = false; q.frustumCulled = false; q.renderOrder = 2; root.add(q); cards.set(kid, c = { o: q, used: false }); }
      c.used = true; (c.o.material as THREE.MeshBasicMaterial).opacity = o.opacity ?? 1; c.o.visible = (o.opacity ?? 1) > .01; const m = mul(at, frame({ at: p, turn: o.turn, size: [w, h, 1] })); c.o.matrix.set(m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8], m[9], m[10], m[11], 0, 0, 0, 1); },
    planet: (name, p, s, o = {}) => { let e = globes.get(name); if (!e) { if (name === 'sun') globes.set(name, e = { b: sky.sunBall(), used: false }); else { const d = GLOBES[name]; if (!d) throw new Error(`scene: there is no planet "${name}". Planets: ${Object.keys(GLOBES).join(', ')}, sun`);
        wait.push(Promise.all(d.files.map(f => f ? L.tex('planets/' + f, { repeat: true }) : undefined)).then(([map, night, clouds]) => { const b = sky.planet({ map: map!, night, clouds, air: d.air, bump: d.bump, edge: d.edge, bright: d.bright, rings: d.rings }); b.g.matrixAutoUpdate = false; root.add(b.g); globes.set(name, { b, used: false }); })); return; } e.b.g.matrixAutoUpdate = false; root.add(e.b.g); }
      e.used = true; const tilt = o.tilt ?? (name === 'sun' ? 0 : GLOBES[name].tilt), m = mul(at, frame({ at: p, turn: [['y', o.spin ?? 0], ['z', -tilt]], size: s })); e.b.g.matrix.set(m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8], m[9], m[10], m[11], 0, 0, 0, 1); e.b.g.visible = true;
      if (name === 'sun') { glow.blobs.add(world3(p), [s * scale() * 2, 0, 0], new THREE.Color(1, .50, .14).multiplyScalar(1.5), 0); glow.blobs.add(world3(p), [s * scale() * 5, 0, 0], new THREE.Color(1, .36, .10).multiplyScalar(.42), 0); } else (e.b.u.uSun.value as THREE.Vector3).set(...(o.sun ? unit(o.sun) : sunward)); if (name === 'saturn') put(FORMS.coin(.004, .56), skin({ mat: 'matte', color: '#d9c49a', opacity: .8 }), mul(frame({ at: p, turn: [['z', -tilt]] }), frame({ size: s * 2.25 }))); },
    group: (f: Frame, fn) => { const was = at; at = mul(at, frame(f)); try { fn(); } finally { at = was; } },
    mood: m => { mood = { ...mood, ...m }; }, label: () => {}, dim: () => {}, trace: () => {} };

  // ---- places
  const places = new Map<string, Promise<Built>>(); let here: Built | null = null, sunward: V3 = [1, 0, 0];
  const go = async (name: string) => { let b = places.get(name); if (!b) places.set(name, b = buildPlace(name, r, L, mirror.texture, res, px)); const p = await b; if (p !== here) { if (here) world.remove(here.around); world.add(p.around); world.environment = p.env; here = p; } return p; };
  const point = (c: Cam, jx: number, jy: number) => { cam.fov = c.fov; cam.position.set(...c.pos); cam.up.set(...(c.up ?? [0, 1, 0])); cam.lookAt(...c.look); if (c.roll) cam.rotateZ(-c.roll * Math.PI / 180); if (jx || jy) cam.setViewOffset(W, H, jx, jy, W, H); else cam.clearViewOffset(); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); };
  const lightUp = (p: Built, reach: number, mid: V3) => { const d = p.def, k = mood.dark ?? 0, lean = mood.tint ? mood.lean ?? .5 : 0, tint = mood.tint ? col(mood.tint) : new THREE.Color(1, 1, 1); world.environmentIntensity = d.env * lerp(1, .36, k);
    const set = (l: THREE.DirectionalLight, v: typeof d.key, dim: number, share: number) => { l.color.set(v[3]).lerp(tint, lean * share); l.intensity = v[2] * lerp(1, dim, k); }; set(key, d.key, .24, .5); fills.forEach((f, i) => { set(f, d.fill[i], .9, 1); f.position.set(...from(d.fill[i])).multiplyScalar(20); });
    const s = from(d.key); sunward = s; key.target.position.set(...mid); key.position.set(...add(mid, s, reach * 3)); const c = key.shadow.camera; Object.assign(c, { left: -reach, right: reach, top: reach, bottom: -reach, near: reach * .2, far: reach * 6 }); c.updateProjectionMatrix(); key.shadow.normalBias = reach * .0045; key.updateMatrixWorld(); key.target.updateMatrixWorld();
    lamp.intensity = 0; if (mood.lamp) { lamp.position.set(...mood.lamp.at); lamp.color.copy(col(mood.lamp.color ?? 'cream')); lamp.intensity = 30 * (mood.lamp.k ?? 1); }
    const gain = (d.gain ?? [1, 1, 1]).map((v, i) => v * lerp(1, .62, k) * lerp(1, [tint.r, tint.g, tint.b][i] / Math.max(tint.r, tint.g, tint.b, .01), lean * .55)) as V3; sky.dimAll(p.around, k, gain); for (const e of globes.values()) if (e.used) for (const m of e.b.mats) { m.uniforms.uDark.value = 0; } if (p.photo) p.photo.uniforms.uEye.value = (d.eye ?? 6);
    const onPhoto = d.ground === 'photo' || d.ground === 'mirror', grounded = d.ground !== 'none' && d.ground !== 'sea' && !mood.bare; catcher.visible = onPhoto && grounded; (catcher.material as THREE.ShadowMaterial).opacity = (d.shade ?? .5) * lerp(1, .5, k); catcher.scale.set(reach * 3, reach * 3, 1); foot.visible = grounded; if (p.ground) p.ground.visible = !mood.bare; };
  /** how far the light has to reach in this shot, the same for the whole shot so that shadows stand still */
  const reachOf = (scene: Scene, R: Resolved, id: string): [number, V3] => { const b = R.shots.find(s => s.id === id)!, cs = [0, .5, .999].map(k => scene[id].cam(moment(R, b.at + k * (b.end - b.at)))); const size = Math.max(...cs.map(c => len(sub(c.pos, c.look)) * Math.tan(c.fov * Math.PI / 360))); const reach = [7, 10, 15, 24, 40, 70].find(v => v >= size * 1.25) ?? 120, m = cs[1].look; return [reach, [Math.round(m[0]), Math.round(Math.max(0, m[1])), Math.round(m[2])]]; };
  const reaches = new Map<string, [number, V3]>();
  const hold = (o: THREE.Object3D[], fn: () => void) => { const was = o.map(x => x.visible); o.forEach(x => { x.visible = false; }); fn(); o.forEach((x, i) => { x.visible = was[i]; }); };

  const one = async (scene: Scene, R: Resolved, T: number, jx: number, jy: number) => {
    const b = shotAt(R, T), shot = shotOf(scene, b.id), p = await go(b.place), s = moment(R, T); let k = reaches.get(R.slug + b.id); if (!k) reaches.set(R.slug + b.id, k = reachOf(scene, R, b.id));
    for (let again = 0; ; again++) { tickNo++; for (const q of pools.values()) q.n = 0; for (const c of cards.values()) { c.used = false; c.o.visible = false; } for (const e of globes.values()) { e.used = false; e.b.g.visible = false; } glow.strips.open(); glow.blobs.open(); mood = {}; at = ID; wait = []; shot.draw(g, s); if (!wait.length || again > 3) break; await Promise.all(wait); }
    for (const [id, q] of pools) { q.close(); if (q.idle > 60) { root.remove(q.mesh); q.mesh.dispose(); pools.delete(id); } } for (const [id, e] of geos) if (tickNo - e.used > 90) { e.g.dispose(); geos.delete(id); } glow.strips.close(); glow.blobs.close();
    point(camOf(shot, s), jx, jy); lightUp(p, k[0], k[1]); mats.light(p.env, world.environmentIntensity); mats.tidy(); sky.tick(p.around, T); for (const e of globes.values()) if (e.b.u.uT) e.b.u.uT.value = T; for (const e of globes.values()) if (e.b.u.uShift) e.b.u.uShift.value = T * .0012;
    const extras = [glow.strips.mesh, glow.blobs.mesh, catcher, foot, p.around] as THREE.Object3D[];
    if (foot.visible) { const S = Math.min(k[0], 14), H0 = S * .34; Object.assign(below, { left: -S, right: S, top: S, bottom: -S, near: 0, far: H0 }); below.position.set(k[1][0], -.01, k[1][2]); below.up.set(0, 0, 1); below.lookAt(k[1][0], 1, k[1][2]); below.updateProjectionMatrix(); below.updateMatrixWorld(); foot.position.set(k[1][0], .008, k[1][2]); foot.scale.set(2 * S, 2 * S, 1);
      const fu = (foot.material as THREE.ShaderMaterial).uniforms; (fu.uM.value as THREE.Matrix4).multiplyMatrices(below.projectionMatrix, below.matrixWorldInverse); const thin = [...pools.values()].filter(q => !q.solid).map(q => q.mesh as THREE.Object3D); hold([...extras, ...thin], () => { const sh = r.shadowMap.enabled; r.shadowMap.enabled = false; world.overrideMaterial = depth; const env = world.environment; r.setClearColor(0, 1); r.setRenderTarget(near); r.clear(); r.render(world, below); world.overrideMaterial = null; world.environment = env; r.setRenderTarget(soft); r.render(flatScene, below); r.setRenderTarget(null); r.shadowMap.enabled = sh; }); }
    if ((p.def.ground === 'sea' || p.def.ground === 'mirror') && !mood.bare) hold([catcher, foot, p.around, ...(p.def.ground === 'sea' ? [] : [])], () => { const wet = (x: number) => { for (const l of [glow.strips, glow.blobs]) (l.mesh.material as THREE.ShaderMaterial).uniforms.uWet.value = x; }; root.scale.y = -1; wet(1); r.setClearColor(0, 0); r.setRenderTarget(mirror); r.clear(); r.render(world, cam); r.setRenderTarget(null); root.scale.y = 1; wet(0); });
    r.setClearColor(0, 1); r.render(world, cam); if (broken) throw new Error(broken); return shot; };

  return { draw: async (scene, R, T, out, samples) => { await ready; const b = shotAt(R, T), shot = shotOf(scene, b.id); const camAt = (x: number) => camOf(shot, moment(R, Math.min(Math.max(x, b.at), b.end - 1e-4)));
    const slide = sweep(camAt, T), n = samples ?? shot.blur ?? (slide < 14 ? 1 : slide < 30 ? 2 : 3);
    for (let i = 0; i < n; i++) { const t = n > 1 ? Math.min(Math.max(b.at, T + ((i + .5) / n - .5) * .5 / 30), b.end - 1e-4) : T; await one(scene, R, t, n > 1 ? (i * .618) % 1 - .5 : 0, n > 1 ? (i * .382 + .5) % 1 - .5 : 0); out.globalAlpha = 1 / (i + 1); out.drawImage(gl, 0, 0, W, H, 0, 0, out.canvas.width, out.canvas.height); }
    out.globalAlpha = 1; return n; } }; }
