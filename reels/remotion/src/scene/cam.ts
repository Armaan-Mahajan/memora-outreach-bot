// Cameras. A shot's camera is a function of its moment; it always moves. No three.js in here.
import { type Ease, type V3, DEG, add, clamp, cross, dot, glide, len, lerp, mix, noise, rot, sub, times, unit } from './math.ts';
import type { Cam, S, Shot } from './types.ts';

export const W = 1080, H = 1920;
/** the part of the screen the picture's subject belongs in: under the captions, above the mark */
export const AREA = { top: 480, bottom: 1440 };
const TALL = AREA.bottom - AREA.top;

export type Num = number | [number, number];
const num = (v: Num | undefined, d: number, k: number) => v === undefined ? d : typeof v === 'number' ? v : lerp(v[0], v[1], k);
const vec = (v: V3 | [V3, V3], k: number): V3 => Array.isArray(v[0]) ? mix(v[0] as V3, v[1] as V3, k) : v as V3;

export type Orbit = { look: V3 | [V3, V3]; size: Num; az?: Num; el?: Num; fov?: Num; roll?: Num; ease?: Ease };
/** Looks at a point from around it. size: how many units tall the picture area is at that point (bigger = further away);
 *  az, el: the side and the height it looks from, in degrees; fov: the lens (20 flat … 60 dramatic). A pair [from, to] moves. */
export const orbit = (o: Orbit) => (s: Pick<S, 'k'>): Cam => {
  const k = (o.ease ?? glide)(s.k), look = vec(o.look, k), fov = num(o.fov, 34, k), az = num(o.az, 90, k) * DEG, el = num(o.el, 8, k) * DEG;
  const d = num(o.size, 6, k) / Math.tan(fov * DEG / 2);
  return { look, fov, roll: num(o.roll, 0, k), pos: add(look, [Math.cos(el) * Math.cos(az), Math.sin(el), Math.cos(el) * Math.sin(az)], d),
    up: [-Math.sin(el) * Math.cos(az), Math.cos(el), -Math.sin(el) * Math.sin(az)] }; };
/** From straight above: flat, like a drawing. spin turns the picture. */
export const top = (o: { look: V3 | [V3, V3]; size: Num; spin?: Num; ease?: Ease }) => orbit({ look: o.look, size: o.size, az: o.spin ?? [86, 96], el: 90, fov: 15, ease: o.ease });
/** A straight move from one camera to another. */
export const rail = (o: { from: Cam; to: Cam; ease?: Ease }) => (s: Pick<S, 'k'>): Cam => {
  const k = (o.ease ?? glide)(s.k), { from: a, to: b } = o;
  return { pos: mix(a.pos, b.pos, k), look: mix(a.look, b.look, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll ?? 0, b.roll ?? 0, k), up: unit(mix(a.up ?? [0, 1, 0], b.up ?? [0, 1, 0], k)) }; };
/** Between two cameras, swinging round what they look at (never through it). */
export const blend = (a: Cam, b: Cam, k: number): Cam => {
  if (k <= 0) return a; if (k >= 1) return b;
  const A = sub(a.pos, a.look), B = sub(b.pos, b.look), ua = unit(A), ub = unit(B), w = Math.acos(clamp(dot(ua, ub), -1, 1)), look = mix(a.look, b.look, k);
  const dir = w < 1e-4 ? ua : add(times(ua, Math.sin((1 - k) * w) / Math.sin(w)), ub, Math.sin(k * w) / Math.sin(w));
  return { look, pos: add(look, unit(dir), Math.exp(lerp(Math.log(len(A)), Math.log(len(B)), k))), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll ?? 0, b.roll ?? 0, k), up: unit(mix(a.up ?? [0, 1, 0], b.up ?? [0, 1, 0], k)) }; };

/** right, up and forward of a camera */
export const basis = (c: Cam): { r: V3; u: V3; f: V3 } => {
  const f = unit(sub(c.look, c.pos)); let r = cross(f, c.up ?? [0, 1, 0]); if (len(r) < 1e-6) r = cross(f, [0, 0, 1]); r = unit(r); let u = cross(r, f);
  if (c.roll) { r = rot(r, f, c.roll); u = rot(u, f, c.roll); }
  return { r, u, f }; };
/** The hand that holds the camera: every shot breathes a little, also when nothing else moves. */
export const drift = (c: Cam, T: number, amount = 1): Cam => { if (!amount) return c;
  const { r, u } = basis(c), d = len(sub(c.pos, c.look)) * amount;
  const pos = add(add(c.pos, r, noise(11, T) * .010 * d), u, noise(12, T) * .006 * d), look = add(add(c.look, r, noise(13, T) * .0016 * d), u, noise(14, T) * .0016 * d);
  return { ...c, pos, look, roll: (c.roll ?? 0) + noise(15, T) * .35 * amount }; };
/** the camera of a shot at a moment, hand and all: what is drawn and what labels are placed with */
export const camOf = (shot: Shot, s: S): Cam => drift(shot.cam(s), s.T, shot.hand ?? 1);

/** where a point lands on the 1080 × 1920 screen, and how far in front of the camera it is (behind: below 0) */
export const project = (p: V3, c: Cam): [number, number, number] => {
  const { r, u, f } = basis(c), v = sub(p, c.pos), z = dot(v, f), k = (H / 2) / Math.tan(c.fov * DEG / 2) / (Math.abs(z) < 1e-6 ? 1e-6 : z);
  return [W / 2 + k * dot(v, r), H / 2 - k * dot(v, u), z]; };
/** how many pixels the subject (a box the size of the picture area, near side and far side) slides from this frame to the next, at most */
export const sweep = (camAt: (T: number) => Cam, T: number): number => {
  const a = camAt(T), b = camAt(T + 1 / 30), { r, u, f } = basis(a), h = len(sub(a.pos, a.look)) * Math.tan(a.fov * DEG / 2) / 2; let most = 0;
  for (const x of [-.7, .7]) for (const y of [-.9, .9]) for (const z of [-.7, .7]) { const p = add(add(add(a.look, r, x * h), u, y * h), f, z * h), A = project(p, a), B = project(p, b); most = Math.max(most, Math.hypot(A[0] - B[0], A[1] - B[1])); }
  return most; };
