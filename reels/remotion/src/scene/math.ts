// Vectors, frames and easings for scenes. No three.js in here: the words layer and the tests use it too.
export type V3 = [number, number, number];
export type P2 = [number, number];
export const V0: V3 = [0, 0, 0];
export const add = (a: V3, b: V3, k = 1): V3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
export const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const times = (a: V3, k: number): V3 => [a[0] * k, a[1] * k, a[2] * k];
export const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const len = (a: V3) => Math.hypot(a[0], a[1], a[2]);
export const unit = (a: V3): V3 => times(a, 1 / (len(a) || 1));
/** the point a share k of the way from a to b */
export const mix = (a: V3, b: V3, k: number): V3 => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
export const DEG = Math.PI / 180;
export type Axis = 'x' | 'y' | 'z' | V3;
const AXES = { x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] } as const;
/** v turned by deg degrees about an axis through the origin (counter-clockwise when the axis points at you) */
export const rot = (v: V3, axis: Axis, deg: number): V3 => {
  const u = unit((typeof axis === 'string' ? AXES[axis] : axis) as V3), c = Math.cos(deg * DEG), s = Math.sin(deg * DEG), w = cross(u, v), d = dot(u, v) * (1 - c);
  return [v[0] * c + w[0] * s + u[0] * d, v[1] * c + w[1] * s + u[1] * d, v[2] * c + w[2] * s + u[2] * d]; };
/** a point on a circle about the y axis: angle in degrees, radius, height */
export const polar = (deg: number, r: number, y = 0): V3 => [r * Math.cos(deg * DEG), y, r * Math.sin(deg * DEG)];

// ---- frames: where a group stands (3 rows of 4: turn and size, then place)
/** one turn, ['y', 30], or several after each other */
export type Turn = [Axis, number] | [Axis, number][];
const turns = (t: Turn = []) => (typeof t[1] === 'number' ? [t] : t) as [Axis, number][];
export type Frame = { at?: V3; turn?: Turn; size?: number | V3 };
export type M34 = number[];
export const ID: M34 = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];
export const frame = (f: Frame): M34 => {
  const s = typeof f.size === 'number' ? [f.size, f.size, f.size] : f.size ?? [1, 1, 1], at = f.at ?? V0;
  const col = ([[s[0], 0, 0], [0, s[1], 0], [0, 0, s[2]]] as V3[]).map(c => turns(f.turn).reduce((v, [a, d]) => rot(v, a, d), c));
  return [0, 1, 2].flatMap(r => [col[0][r], col[1][r], col[2][r], at[r]]); };
export const mul = (a: M34, b: M34): M34 => [0, 4, 8].flatMap(r => [0, 1, 2, 3].map(c => a[r] * b[c] + a[r + 1] * b[c + 4] + a[r + 2] * b[c + 8] + (c === 3 ? a[r + 3] : 0)));
export const apply = (m: M34, p: V3): V3 => [0, 4, 8].map(r => m[r] * p[0] + m[r + 1] * p[1] + m[r + 2] * p[2] + m[r + 3]) as V3;

// ---- time and shape: k runs 0 → 1
export type Ease = (k: number) => number;
export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
/** how far t is from a to b, 0 … 1 */
export const prog = (t: number, a: number, b: number) => clamp((t - a) / (b - a || 1e-9));
export const smooth: Ease = k => { k = clamp(k); return k * k * (3 - 2 * k); };
export const in3: Ease = k => clamp(k) ** 3;
export const out3: Ease = k => 1 - (1 - clamp(k)) ** 3;
export const out5: Ease = k => 1 - (1 - clamp(k)) ** 5;
export const io: Ease = k => { k = clamp(k); return k < .5 ? 4 * k * k * k : 1 - (2 - 2 * k) ** 3 / 2; };
/** lands a little past the end, then settles */
export const back: Ease = k => { k = clamp(k) - 1; return 1 + k * k * (2.7 * k + 1.7); };
/** quick at the cut and still moving at the next one: what cameras use */
export const glide: Ease = k => .45 * clamp(k) + .55 * out3(k);
/** the shudder after something lands t seconds ago */
export const hit = (t: number, size = 1) => t < 0 ? 0 : size * Math.exp(-9 * t) * Math.sin(70 * t);
/** a push that starts at once and dies away: 1 at t = 0 */
export const pulse = (t: number, fade = .35) => t < 0 ? 0 : Math.exp(-t / fade);

// ---- chance that is the same on every frame
/** number i of a fixed random list, 0 ≤ x < 1; another seed is another list */
export const rand = (i: number, seed = 0) => { let h = Math.imul(Math.floor(i) + 1, 374761393) ^ Math.imul(seed + 11, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); h = Math.imul(h ^ (h >>> 16), 2246822519); return ((h ^ (h >>> 15)) >>> 0) / 4294967296; };
/** a slow wander between −1 and 1 */
export const noise = (seed: number, t: number) => { const p = (i: number) => rand(i, seed) * 2 * Math.PI; return .5 * Math.sin(1.9 * t + p(1)) + .3 * Math.sin(3.1 * t + p(2)) + .2 * Math.sin(.83 * t + p(3)); };
