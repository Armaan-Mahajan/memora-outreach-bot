// Camera maths for the kit's 3D layer (three.tsx). Pure functions of time, no imports, so node can test them
// (tools/test_cam3d.mjs). World units are plane units: a point (x, y, 0) is the plane value (x, y); z comes out of the
// screen. The 3D canvas covers the stage band (STAGE3D) and its centre pixel is (540, 835).
export type V3 = [number, number, number];
/** A camera orbiting `target`: azimuth about +y, elevation toward +y (radians), vertical field of view (degrees). */
export type Cam = { target: V3; az: number; el: number; fov: number; dist: number };
export type PlaneLike = { cx: number; cy: number; unit: number };
export type Moment = { at: number; dur: number };

export const STAGE3D = { top: 340, h: 990, w: 1080 };
const CX = STAGE3D.w / 2, CY = STAGE3D.top + STAGE3D.h / 2, HALF_H = STAGE3D.h / 2;
/** The flat camera's lens: narrow enough that the view is all but orthographic, so solids keep their plane positions. */
const FLAT_FOV = 2;
/** Slow drift of the flat camera (radians, peak). At this angle a point on the plane moves under a pixel. */
export const DRIFT = 0.03;
/** Where the 3D moment's camera goes at its peak (radians, degrees). A gentle swing that shows the solids' depth
 *  without turning a flat diagram edge-on. */
export const MOMENT_PEAK = { az: 0.55, el: 0.42, fov: 30 };

const tanHalf = (fovDeg: number) => Math.tan((fovDeg * Math.PI) / 360);
const distFor = (framing: number, fov: number) => framing / (2 * tanHalf(fov));
/** World height visible at the target's distance. */
export const framingOf = (c: Cam) => 2 * c.dist * tanHalf(c.fov);

/** Face-on camera for a flat topic: plane point (x, y, 0) lands on the pixel Plane.p(x, y) gives, with a slow drift. */
export const flatCam = (P: PlaneLike, t: number, drift = DRIFT): Cam => {
  const framing = STAGE3D.h / P.unit;
  return { target: [(CX - P.cx) / P.unit, (P.cy - CY) / P.unit, 0], az: drift * Math.sin(0.21 * t),
    el: drift * Math.sin(0.17 * t + 1), fov: FLAT_FOV, dist: distFor(framing, FLAT_FOV) }; };

/** Perspective orbit for 3D topics: give `dist`, or `framing` (world height visible at the target). */
export const orbitCam = (o: { az: number; el: number; fov?: number; dist?: number; framing?: number; target?: V3 }): Cam => {
  const fov = o.fov ?? 35;
  return { target: o.target ?? [0, 0, 0], az: o.az, el: o.el, fov, dist: o.dist ?? distFor(o.framing ?? 10, fov) }; };

/** The moment's peak, seen from the flat camera's target with the same framing. */
export const momentPeak = (flat: Cam): Cam => ({ ...flat, az: MOMENT_PEAK.az, el: MOMENT_PEAK.el, fov: MOMENT_PEAK.fov,
  dist: distFor(framingOf(flat), MOMENT_PEAK.fov) });

const ease = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
/** 0 → 1 → 0 across the moment (eased out over 40%, held 20%, eased back over 40%); 0 outside. `end` (the reel's
 *  END_AT) clamps it so the camera is back to flat before the end card. */
export const momentK = (t: number, m: Moment | null | undefined, end = Infinity): number => {
  if (!m) return 0;
  const dur = Math.min(m.dur, end - m.at); if (dur <= 0) return 0;
  const u = (t - m.at) / dur; if (u <= 0 || u >= 1) return 0;
  return u < 0.4 ? ease(u / 0.4) : u <= 0.6 ? 1 : ease((1 - u) / 0.4); };

/** Why a flat topic's moment won't do (FORMAT.md "3D": 2–3 s, inside the reel), or null. Stage3D refuses to render one,
 *  so a short last line can't shrink the swing to a flicker or remove it without anyone noticing. */
export const momentProblem = (m: Moment | null | undefined, end = Infinity): string | null => {
  if (!m) return null;
  const d = Math.max(0, Math.min(m.dur, end - m.at));
  return d >= 2 - 1e-6 && d <= 3 + 1e-6 ? null : `the 3D moment lasts ${d.toFixed(2)} s inside the reel; it must last 2–3 s ` +
    '(FORMAT.md "3D"): start it earlier, or put it on a longer line; it is cut off at END_AT'; };

export type CamSpec = 'flat' | { az: number; el: number; fov?: number; dist?: number; framing?: number; target?: V3 } | ((t: number) => Cam);
/** The camera a <Stage3D> uses at time t: its spec, swung to the moment's peak by momentK. 2D layers call it too, to pin
 *  labels to 3D points with project(). */
export const camAt = (P: PlaneLike, spec: CamSpec, t: number, moment?: Moment | null, end = Infinity): Cam => {
  const base = spec === 'flat' ? flatCam(P, t) : typeof spec === 'function' ? spec(t) : orbitCam(spec);
  const k = momentK(t, moment, end);
  return k > 0 ? blendCam(base, momentPeak(base), k) : base; };

/** Blend two cameras: angles and target linearly, lens geometrically, keeping the framing smooth (a dolly zoom). */
export const blendCam = (a: Cam, b: Cam, k: number): Cam => {
  if (k <= 0) return a; if (k >= 1) return b;
  const l = (x: number, y: number) => x + (y - x) * k;
  const fov = a.fov * Math.pow(b.fov / a.fov, k);
  return { target: [l(a.target[0], b.target[0]), l(a.target[1], b.target[1]), l(a.target[2], b.target[2])],
    az: l(a.az, b.az), el: l(a.el, b.el), fov, dist: distFor(l(framingOf(a), framingOf(b)), fov) }; };

/** The camera's position and basis. */
export const basis = (c: Cam) => {
  const d: V3 = [Math.cos(c.el) * Math.sin(c.az), Math.sin(c.el), Math.cos(c.el) * Math.cos(c.az)];
  const pos: V3 = [c.target[0] + c.dist * d[0], c.target[1] + c.dist * d[1], c.target[2] + c.dist * d[2]];
  const fw: V3 = [-d[0], -d[1], -d[2]];
  const rl = Math.hypot(fw[2], fw[0]) || 1;                     // right = normalize(forward × +y)
  const right: V3 = [-fw[2] / rl, 0, fw[0] / rl];
  const up: V3 = [right[1] * fw[2] - right[2] * fw[1], right[2] * fw[0] - right[0] * fw[2], right[0] * fw[1] - right[1] * fw[0]];
  return { pos, fw, right, up }; };

/** Frame pixel where a world point appears (for pinning 2D labels to 3D points). */
export const project = (c: Cam, p: V3): [number, number] => {
  const { pos, fw, right, up } = basis(c);
  const d = [p[0] - pos[0], p[1] - pos[1], p[2] - pos[2]];
  const dot = (a: number[], b: number[]) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const z = dot(d, fw), f = HALF_H / tanHalf(c.fov);
  return [CX + (f * dot(d, right)) / z, CY - (f * dot(d, up)) / z]; };
