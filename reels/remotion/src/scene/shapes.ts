// The geometry behind g.ball, g.box, g.tube …: built once per form and kept; stretching and placing is per object.
import * as THREE from 'three';
import { type P2, type V3, add, clamp, cross, dot, len, sub, unit } from './math.ts';

const buf = (pos: number[] | Float32Array, idx: number[], nor?: number[] | Float32Array) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); if (nor) g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); else g.computeVertexNormals(); return g; };

/** a unit block as corner signs; aOff is where the rounded edge goes (materials.ts bevel) */
const box = () => { const pos: number[] = [], off: number[] = [], nor: number[] = [], idx: number[] = [];
  // each face is a grid: the flat part between the corners (offset 0) and three steps of rounding towards its neighbours
  const lean = [1, 2 / 3, 1 / 3, 0].map(t => Math.tan(t * Math.PI / 4)), line: [number, number][] = [...lean.map(t => [-1, -t] as [number, number]), ...lean.slice().reverse().map(t => [1, t] as [number, number])], L = line.length;
  for (let ax = 0; ax < 3; ax++) for (const s of [-1, 1]) { const u = (ax + 1) % 3, v = (ax + 2) % 3, at = pos.length / 3;
    for (const [cu, tu] of line) for (const [cv, tv] of line) { const p: V3 = [0, 0, 0], o: V3 = [0, 0, 0]; p[ax] = s / 2; p[u] = cu / 2; p[v] = cv / 2; o[ax] = s; o[u] = tu; o[v] = tv; const d = unit(o); pos.push(...p); off.push(...d); nor.push(...d); }
    for (let i = 0; i < L - 1; i++) for (let j = 0; j < L - 1; j++) { const a = at + i * L + j, b = a + L; s > 0 ? idx.push(a, b, a + 1, b, b + 1, a + 1) : idx.push(a, a + 1, b, b, a + 1, b + 1); } }
  const g = buf(pos, idx, nor); g.setAttribute('aOff', new THREE.Float32BufferAttribute(off, 3)); return g; };

/** a coin with softly rounded edges, radius 1, h thick, hole of radius r0 */
const coin = (h: number, r0: number) => { const b = Math.min(.12 * h, .03, (1 - r0) * .3), e = b * .05, P: THREE.Vector2[] = []; const p = (x: number, y: number) => P.push(new THREE.Vector2(x, y));
  const arc = (cx: number, cy: number, a0: number) => { for (let i = 0; i <= 4; i++) { const a = a0 + i / 4 * Math.PI / 2; p(cx + b * Math.cos(a), cy + b * Math.sin(a)); } }; const x0 = r0 > 0 ? r0 + b : 0;
  p(x0, -h / 2); p(1 - b - e, -h / 2); arc(1 - b, -h / 2 + b, -Math.PI / 2); p(1, -h / 2 + b + e); p(1, h / 2 - b - e); arc(1 - b, h / 2 - b, 0); p(1 - b - e, h / 2); p(x0, h / 2);
  if (r0 > 0) { arc(r0 + b, h / 2 - b, Math.PI / 2); p(r0, h / 2 - b - e); p(r0, -h / 2 + b + e); arc(r0 + b, -h / 2 + b, Math.PI); p(x0, -h / 2); }
  return new THREE.LatheGeometry(P, 96); };

/** smooths a path that has few points */
export const curve = (pts: V3[], closed = false): V3[] => pts.length > 40 || pts.length < 3 ? pts : new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p)), closed, 'centripetal').getPoints(Math.min(220, pts.length * 9)).slice(0, closed ? -1 : undefined).map(p => [p.x, p.y, p.z] as V3);
const tube = (path: V3[], r: number, closed: boolean) => { const n = path.length, seg = 14, pos: number[] = [], nor: number[] = [], idx: number[] = [];
  const tan = path.map((_, i) => unit(sub(path[closed ? (i + 1) % n : Math.min(n - 1, i + 1)], path[closed ? (i + n - 1) % n : Math.max(0, i - 1)]))); let u = unit(Math.abs(tan[0][1]) < .9 ? cross(tan[0], [0, 1, 0]) : cross(tan[0], [1, 0, 0]));
  const frames = tan.map(t => { u = unit(add(u, t, -dot(u, t))); return [u, cross(t, u)] as const; });
  // a closed tube has to meet itself without a twist
  const back = closed ? Math.atan2(dot(unit(add(frames[n - 1][0], tan[0], -dot(frames[n - 1][0], tan[0]))), frames[0][1]), dot(frames[n - 1][0], frames[0][0])) : 0;
  path.forEach((p, i) => { const [a, b] = frames[i], w = -back * i / n; for (let j = 0; j <= seg; j++) { const q = j / seg * 2 * Math.PI + w, d = add(add([0, 0, 0], a, Math.cos(q)), b, Math.sin(q)); pos.push(...add(p, d, r)); nor.push(...d); } });
  const row = seg + 1; for (let i = 0; i < (closed ? n : n - 1); i++) for (let j = 0; j < seg; j++) { const a = i * row + j, b = (i + 1) % n * row + j; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  if (!closed) for (const [i, s] of [[0, -1], [n - 1, 1]] as const) { const c = pos.length / 3; pos.push(...path[i]); nor.push(...add([0, 0, 0], tan[i], s)); for (let j = 0; j <= seg; j++) { const k = i * row + j; pos.push(pos[3 * k], pos[3 * k + 1], pos[3 * k + 2]); nor.push(...add([0, 0, 0], tan[i], s)); } for (let j = 1; j <= seg; j++) s > 0 ? idx.push(c, c + j + 1, c + j) : idx.push(c, c + j, c + j + 1); }
  return buf(pos, idx, nor); };

const sheet = (P: Float32Array, nu: number, nv: number) => { const idx: number[] = []; for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const a = i * (nv + 1) + j, b = a + nv + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  const g = buf(P, idx), N = g.attributes.normal as THREE.BufferAttribute; const same = (a: number, b: number) => Math.hypot(P[3 * a] - P[3 * b], P[3 * a + 1] - P[3 * b + 1], P[3 * a + 2] - P[3 * b + 2]) < 1e-4;
  const join = (a: number, b: number) => { if (a === b || !same(a, b)) return; const v = new THREE.Vector3(N.getX(a) + N.getX(b), N.getY(a) + N.getY(b), N.getZ(a) + N.getZ(b)).normalize(); N.setXYZ(a, v.x, v.y, v.z); N.setXYZ(b, v.x, v.y, v.z); };
  for (let i = 0; i <= nu; i++) join(i * (nv + 1), i * (nv + 1) + nv); for (let j = 0; j <= nv; j++) join(j, nu * (nv + 1) + j); return g; };   // a surface that closes on itself has no seam

const slab = (o: P2[], h: number, holes: P2[][]) => { const s = new THREE.Shape(o.map(p => new THREE.Vector2(p[0], -p[1]))); for (const q of holes) s.holes.push(new THREE.Path(q.map(p => new THREE.Vector2(p[0], -p[1]))));
  const b = Math.min(.02, h * .2), g = new THREE.ExtrudeGeometry(s, { depth: h - 2 * b, bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelOffset: -b, bevelSegments: 2, curveSegments: 1 }); g.rotateX(-Math.PI / 2); g.translate(0, b, 0); return g; };
const solid = (pts: V3[], faces: number[][]) => { const c = pts.reduce((a, p) => add(a, p, 1 / pts.length), [0, 0, 0] as V3), pos: number[] = [], nor: number[] = [], idx: number[] = [];
  for (const f0 of faces) { let f = f0; const n0 = cross(sub(pts[f[1]], pts[f[0]]), sub(pts[f[2]], pts[f[0]])); if (dot(n0, sub(pts[f[0]], c)) < 0) f = [...f].reverse();   // faces look outward whatever way round they were written
    const n = unit(cross(sub(pts[f[1]], pts[f[0]]), sub(pts[f[2]], pts[f[0]]))), at = pos.length / 3; for (const i of f) { pos.push(...pts[i]); nor.push(...n); } for (let i = 1; i < f.length - 1; i++) idx.push(at, at + i, at + i + 1); }
  return buf(pos, idx, nor); };

const hash = (a: ArrayLike<number>) => { let h = 2166136261; for (let i = 0; i < a.length; i++) { h ^= Math.round(a[i] * 4096); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); };
export type Form = [string, () => THREE.BufferGeometry];
export const FORMS = {
  ball: (): Form => ['ball', () => new THREE.SphereGeometry(1, 48, 32)], dot: (): Form => ['dot', () => new THREE.SphereGeometry(1, 16, 11)],
  rod: (): Form => ['rod', () => { const g = new THREE.CylinderGeometry(1, 1, 1, 28, 1, false); g.translate(0, .5, 0); return g; }], cone: (): Form => ['cone', () => { const g = new THREE.ConeGeometry(1, 1, 36, 1, false); g.translate(0, .5, 0); return g; }],
  box: (): Form => ['box', box], flat: (): Form => ['flat', () => new THREE.PlaneGeometry(1, 1)],
  ring: (thick: number): Form => { const t = +clamp(thick, .001, 1).toPrecision(3); return [`ring${t}`, () => { const g = new THREE.TorusGeometry(1, t, t > .15 ? 28 : 14, 120); g.rotateX(Math.PI / 2); return g; }]; },
  coin: (h: number, hole: number): Form => { const a = +h.toPrecision(3), b = +hole.toPrecision(3); return [`coin${a}/${b}`, () => coin(a, b)]; },
  tube: (pts: V3[], r: number, closed: boolean): Form => { const p = curve(pts, closed); return [`tube${r.toFixed(4)}${closed}${p.length}${hash(p.flat())}`, () => tube(p, r, closed)]; },
  sheet: (f: (u: number, v: number) => V3, nu: number, nv: number): Form => { const P = new Float32Array((nu + 1) * (nv + 1) * 3); for (let i = 0, k = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) { const p = f(i / nu, j / nv); P[k++] = p[0]; P[k++] = p[1]; P[k++] = p[2]; } return [`sheet${nu}/${nv}${hash(P)}`, () => sheet(P, nu, nv)]; },
  slab: (o: P2[], h: number, holes: P2[][]): Form => [`slab${h.toFixed(4)}${o.length}${hash(o.flat())}${holes.map(q => hash(q.flat())).join()}`, () => slab(o, h, holes)],
  turned: (p: P2[]): Form => [`turned${p.length}${hash(p.flat())}`, () => new THREE.LatheGeometry(p.map(q => new THREE.Vector2(Math.max(0, q[0]), q[1])), 96)],
  solid: (pts: V3[], faces: number[][]): Form => [`solid${hash(pts.flat())}${hash(faces.flat())}`, () => solid(pts, faces)] };
export const wide = (p: P2[]) => Math.max(...p.map(q => len([q[0], 0, q[1]])));
