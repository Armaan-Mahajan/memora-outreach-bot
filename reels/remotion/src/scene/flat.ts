// The labels of a scene, without drawing it: runs a shot's draw() with a stand-in that keeps labels, measures and traces and
// works out where they land on screen. The words layer draws them sharp over the finished picture.
import { type M34, type P2, type V3, ID, apply, frame, len, mix, mul, sub } from './math.ts';
import { camOf, project } from './cam.ts';
import { moment, shotAt } from './clock.ts';
import type { Cam, DimOpts, Draw, Frame, LabelOpts, Resolved, Scene, TraceOpts } from './types.ts';

export type Mark =
  | ({ kind: 'label'; text: string; at: P2 } & LabelOpts)
  | ({ kind: 'dim'; text: string; a: P2; b: P2 } & DimOpts)
  | ({ kind: 'trace'; pts: P2[] } & TraceOpts);

const NEAR = .05;
/** the first share k of a path */
export const part = (pts: V3[], k: number): V3[] => { if (k >= 1) return pts; const L = pts.slice(1).map((p, i) => len(sub(p, pts[i]))); let left = k * L.reduce((a, b) => a + b, 0); const out = [pts[0]];
  for (let i = 0; i < L.length && left > 1e-9; i++) { out.push(L[i] <= left ? pts[i + 1] : mix(pts[i], pts[i + 1], left / L[i])); left -= L[i]; } return out; };

const flat = (cam: Cam, marks: Mark[]): Draw => {
  let at: M34 = ID; const none = () => {};
  const px = (p: V3) => project(apply(at, p), cam);
  const g = { label: (text: string, p: V3, o: LabelOpts = {}) => { const q = px(p); if ((o.k ?? 1) > 0 && q[2] > NEAR) marks.push({ ...o, kind: 'label', text, at: [q[0], q[1]], k: o.k ?? 1 }); },
    dim: (a: V3, b: V3, text: string, o: DimOpts = {}) => { const A = px(a), B = px(b); if ((o.k ?? 1) > 0 && A[2] > NEAR && B[2] > NEAR) marks.push({ ...o, kind: 'dim', text, a: [A[0], A[1]], b: [B[0], B[1]], k: o.k ?? 1 }); },
    trace: (pts: V3[], o: TraceOpts = {}) => { const k = o.k ?? 1; if (k <= 0) return; const P = part(o.close ? [...pts, pts[0]] : pts, k).map(px).filter(q => q[2] > NEAR).map(q => [q[0], q[1]] as P2); if (P.length > 1) marks.push({ ...o, kind: 'trace', pts: P, k }); },
    group: (f: Frame, fn: () => void) => { const was = at; at = mul(at, frame(f)); fn(); at = was; } };
  return new Proxy(g, { get: (o, name) => (o as Record<string | symbol, unknown>)[name] ?? none }) as unknown as Draw; };

/** the shot of a scene file, or a message that says what is missing */
export const shotOf = (scene: Scene, id: string) => { const s = scene[id]; if (!s) throw new Error(`scene: shot "${id}" of plan.json is not in scene.ts (it has: ${Object.keys(scene).join(', ')})`); return s; };
export const labelsAt = (scene: Scene, R: Resolved, T: number): Mark[] => {
  const shot = shotOf(scene, shotAt(R, T).id), s = moment(R, T), marks: Mark[] = [];
  shot.draw(flat(camOf(shot, s), marks), s); return marks; };
