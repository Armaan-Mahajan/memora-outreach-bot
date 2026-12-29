// The materials. One kind of shader for everything lit, so a new object costs nothing to set up; colour is per object.
import * as THREE from 'three';
import { MATS, type Skin } from './look.ts';

export type Loader = { tex: (name: string, o?: { srgb?: boolean; repeat?: boolean }) => Promise<THREE.Texture>; light: (r: THREE.WebGLRenderer, name: string, cast: [number, [number, number, number], number]) => Promise<THREE.Texture> };
export type Shape = { box?: boolean; double?: boolean; flat?: boolean; paint?: boolean };

/** size of an instance, for textures and bevels that keep their scale when an object is stretched */
const SIZE = `
#ifdef USE_INSTANCING
  vec3 sc = vec3(length(instanceMatrix[0].xyz), length(instanceMatrix[1].xyz), length(instanceMatrix[2].xyz));
#else
  vec3 sc = vec3(1.);
#endif
`;

/** wood and stone keep the size of their grain on any object; the grain runs along the longest side */
const grain = (s: THREE.WebGLProgramParametersWithUniforms, map: THREE.Texture, per: number) => {
  s.uniforms.uGrain = { value: map };
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vG; varying vec3 vGn;').replace('#include <begin_vertex>', `#include <begin_vertex>
    { ${SIZE} vec3 p = transformed * sc, n = normal; vG = sc.x > sc.y && sc.x > sc.z ? p.yxz : sc.z > sc.y ? p.xzy : p; vGn = abs(sc.x > sc.y && sc.x > sc.z ? n.yxz : sc.z > sc.y ? n.xzy : n);
      #ifdef USE_INSTANCING
        vG.xz += fract(instanceMatrix[3].xz * 3.7) * 5.;
      #endif
    }`);
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uGrain; varying vec3 vG; varying vec3 vGn;').replace('#include <map_fragment>', `
    vec2 gq = vGn.x > vGn.y && vGn.x > vGn.z ? vG.yz : vGn.z > vGn.y ? vG.yx : vG.xz; diffuseColor.rgb *= texture2D(uGrain, gq * vec2(.16, .42) * ${per.toFixed(2)}).rgb;`); };

/** a block whose edges keep the same softness at any size: the geometry holds corner signs, the shader puts them in place */
const bevel = (s: THREE.WebGLProgramParametersWithUniforms) => {
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aOff;')
    .replace('#include <beginnormal_vertex>', `${SIZE} vec3 objectNormal = normal * sc;`)
    .replace('#include <begin_vertex>', `float bv = min(.045 + .012 * min(sc.x, min(sc.y, sc.z)), .24 * min(sc.x, min(sc.y, sc.z))); vec3 transformed = (position * (sc - 2. * bv) + aOff * bv) / sc;`); };

/** glass, water, ice: clear in the middle, bright at the edge, highlights at full strength */
const clear = (s: THREE.WebGLProgramParametersWithUniforms) => {
  s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `
    float rim = pow(1. - abs(dot(normalize(vViewPosition), normal)), 2.2); vec3 spec = reflectedLight.directSpecular + reflectedLight.indirectSpecular;
    diffuseColor.a = clamp(diffuseColor.a + rim * .55 * (1. - diffuseColor.a) + max(spec.r, max(spec.g, spec.b)) * .8, 0., 1.);
    #include <opaque_fragment>`); };

/** clay: pressed by hand. Dents, and colour that is not quite even; it all sticks to the piece */
const clay = (s: THREE.WebGLProgramParametersWithUniforms) => {
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vK;').replace('#include <begin_vertex>', `#include <begin_vertex>
    { ${SIZE} vK = transformed * sc; }`);
  s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
    varying vec3 vK;
    float kh(vec3 p){ p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
    float kn(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(kh(i), kh(i + vec3(1,0,0)), f.x), mix(kh(i + vec3(0,1,0)), kh(i + vec3(1,1,0)), f.x), f.y), mix(mix(kh(i + vec3(0,0,1)), kh(i + vec3(1,0,1)), f.x), mix(kh(i + vec3(0,1,1)), kh(i + vec3(1,1,1)), f.x), f.y), f.z); }
    float kheight(vec3 p){ float w = clamp(1. - length(fwidth(p)) * 26., 0., 1.); return .013 * kn(p * 2.6) + .009 * kn(p * 6.7 + 4.) + .0055 * kn(p * 19.); }`)
    .replace('#include <color_fragment>', `#include <color_fragment>
    diffuseColor.rgb *= .93 + .14 * kn(vK * 1.7 + 9.); diffuseColor.rgb *= .97 + .06 * kn(vK * 24.);`)
    .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
    { float h = kheight(vK); vec3 P = -vViewPosition, sx = dFdx(P), sy = dFdy(P), a = cross(sy, normal), b = cross(normal, sx); float det = dot(sx, a); vec3 gr = sign(det) * (dFdx(h) * a + dFdy(h) * b); normal = normalize(abs(det) * normal - gr); }`); };

export const makeMaterials = (maps: { wood: THREE.Texture; stone: THREE.Texture }) => {
  const kept = new Map<string, { m: THREE.Material; used: number }>(); let now = 0;
  const make = (k: Skin, o: Shape): THREE.Material => {
    if (k.mat === 'glow') return new THREE.MeshBasicMaterial({ color: '#ffffff', toneMapped: false, transparent: k.opacity < 1, opacity: k.opacity, side: o.double ? THREE.DoubleSide : THREE.FrontSide });
    const d = MATS[k.mat], see = k.opacity < 1, m = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: k.rough, metalness: d.metal, transparent: see, opacity: k.opacity, depthWrite: !see || k.opacity > .85,
      side: o.double ? THREE.DoubleSide : THREE.FrontSide, flatShading: !!o.flat, vertexColors: !!o.paint });
    m.userData.env = d.env ?? 1; if (k.glow > 0) { m.emissive = new THREE.Color(k.color); m.emissiveIntensity = k.glow; }
    const wet = k.mat === 'glass' || k.mat === 'water' || k.mat === 'ice';
    if (d.map || o.box || wet || k.mat === 'clay') { m.onBeforeCompile = s => { if (d.map) grain(s, maps[d.map], d.map === 'wood' ? 1 : .8); if (o.box) bevel(s); if (wet) clear(s); if (k.mat === 'clay') clay(s); }; m.customProgramCacheKey = () => `${d.map ?? ''}|${!!o.box}|${wet}|${k.mat === 'clay'}|${!!o.paint}`; }
    return m; };
  return {
    get: (k: Skin, o: Shape = {}): [string, THREE.Material] => { const op = Math.round(k.opacity * 50) / 50, gl = Math.round(k.glow * 20) / 20;
      const key = `${k.mat}|${op}|${gl ? gl + k.color : 0}|${k.rough}|${o.box ? 'b' : ''}${o.double ? 'd' : ''}${o.flat ? 'f' : ''}${o.paint ? 'p' : ''}`; let e = kept.get(key); if (!e) kept.set(key, e = { m: make({ ...k, opacity: op, glow: gl }, o), used: now }); e.used = now; return [key, e.m]; },
    /** the place's light, a little more of it on metals: a material only takes its own share if it holds the map itself */
    light: (env: THREE.Texture, k: number) => { for (const e of kept.values()) if (e.used === now) { const m = e.m as THREE.MeshStandardMaterial; if (!m.isMeshStandardMaterial) continue; if (m.envMap !== env) { const first = !m.envMap; m.envMap = env; if (first) m.needsUpdate = true; } m.envMapIntensity = (m.userData.env as number) * k; } },
    /** drops what the last frames did not use */
    tidy: () => { now++; if (kept.size > 160) for (const [k, e] of kept) if (now - e.used > 40) { e.m.dispose(); kept.delete(k); } } }; };
export type Materials = ReturnType<typeof makeMaterials>;
