// Pieces of clay people are made of: rolled limbs, hands, and the way a sleeve bends.
import { type V3, add, clamp, cross, dot, len, lerp, sub, times, unit } from './math.ts';
import type { Draw, Look } from './types.ts';
import { type Dist, egg, lin, rodd, smin } from './sculpt.ts';
export const clay = (color: string, rough?: number): Look => ({ mat: 'clay', color, ...(rough ? { rough } : {}) });
/** a colour on its way to another one */
export const shade = (hex: string, k: number, to = [70, 20, 16]) => '#' + [1, 3, 5].map((i, j) => Math.round(lerp(parseInt(hex.slice(i, i + 2), 16), to[j], k)).toString(16).padStart(2, '0')).join('');
/** a smooth way through points */
export const through = (P: number[][], t: number): number[] => { const n = P.length - 1, x = clamp(t) * n, i = Math.min(n - 1, Math.floor(x)), f = x - i, a = P[Math.max(0, i - 1)], b = P[i], c = P[i + 1] ?? b, d = P[Math.min(n, i + 2)]; return b.map((_, j) => .5 * (2 * b[j] + (c[j] - a[j]) * f + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * f * f + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * f ** 3)); };
/** a rolled piece: a path that is thicker here and thinner there, with round ends; flat below 1 presses it; o.coarse for people far away */
export const limb = (g: Draw, pts: V3[], r: number[], look: Look, o: { n?: [number, number]; flat?: number; up?: V3; coarse?: boolean } = {}) => { const [nu, nv] = (o.n ?? [16, 26]).map(x => o.coarse ? Math.max(8, Math.round(x * .55)) : x), C: V3[] = [], F: [V3, V3][] = [], Q: number[] = [], total = pts.slice(1).reduce((a, p, i) => a + len(sub(p, pts[i])), 0) || 1e-6;
  const e0 = Math.min(.45, r[0] / total), e1 = Math.min(.45, r[r.length - 1] / total); let u: V3 | null = null;
  for (let j = 0; j <= nv; j++) { const v = .5 - .5 * Math.cos(j / nv * Math.PI), p = through(pts, v) as V3, t = unit(sub(through(pts, Math.min(1, v + .01)) as V3, through(pts, Math.max(0, v - .01)) as V3)); u = u ? unit(add(u, t, -dot(u, t))) : unit(cross(t, o.up ?? (Math.abs(t[1]) < .9 ? [0, 1, 0] : [1, 0, 0]))); C.push(p); F.push([u, cross(t, u)]);
    const c = v < e0 ? Math.sqrt(Math.max(0, 1 - ((e0 - v) / e0) ** 2)) : v > 1 - e1 ? Math.sqrt(Math.max(0, 1 - ((v - 1 + e1) / e1) ** 2)) : 1; Q.push(through(r.map(x => [x]), v)[0] * c); }
  g.sheet((a, v) => { const j = Math.round(v * nv), w = -a * 2 * Math.PI, [x, y] = F[j]; return add(add(C[j], x, Q[j] * Math.cos(w)), y, Q[j] * (o.flat ?? 1) * Math.sin(w)); }, look, [nu, nv]); };
/** two bones from a to b: where the joint is; b is pulled in if it is too far away */
export const joint = (a: V3, b0: V3, l1: number, l2: number, pole: V3): [V3, V3] => { let d = sub(b0, a), L = len(d); const most = (l1 + l2) * .995; if (L > most) { d = times(d, most / L); L = most; } const b = add(a, d), u = unit(L > 1e-5 ? d : [0, -1, 0]), x = clamp((l1 * l1 - l2 * l2 + L * L) / (2 * Math.max(L, 1e-5)), -l1, l1), h = Math.sqrt(Math.max(0, l1 * l1 - x * x)); let p = sub(pole, times(u, dot(pole, u))); if (len(p) < 1e-4) p = cross(u, [1, 0, 0]); return [add(add(a, u, x), unit(p), h), b]; };

export type Hand = 'open' | 'fist' | 'point';
/** a hand: x along it, y the back of it, the thumb on the inside */
const handOf = (how: Hand, side: number): Dist => { const F: number[][][] = [-.195, -.065, .065, .19].map((k, i) => { const L = [.3, .36, .34, .26][i], spread = how === 'open' ? 1.35 : 1.02, straight = how === 'open' || (how === 'point' && i === 0), r = [.074, .078, .076, .064][i];
    return straight ? [[.42, .02, k, r * 1.08], [.42 + L * .55, .05, k * (1 + (spread - 1) * .6), r], [.42 + L * 1.05, how === 'open' ? .0 : .05, k * spread, r * .8]] : [[.42, .05, k, r * 1.12], [.6, -.0, k * .98, r * 1.08], [.55, -.17, k * .95, r], [.38, -.15, k * .92, r * .9]]; });
  F.push(how === 'open' ? [[.12, -.02, -.17, .1], [.3, -.05, -.36, .085], [.46, -.04, -.44, .066]] : [[.12, -.04, -.17, .1], [.36, -.14, -.27, .085], [.56, -.2, -.1, .07]]);
  return (x, y, z0) => { const z = z0 * side; let d = rodd(x, y * 1.12, z, -.2, 0, 0, .1, 0, 0, .15, .16); let p = egg(x - .27, y - .01, z, .27, .125, .235); p = smin(p, egg(x - .2, y + .05, z + .13, .17, .1, .11), .06); d = smin(d, p, .1); F.forEach((f, i) => { let q = 9; for (let j = 0; j + 1 < f.length; j++) q = smin(q, rodd(x, y, z, f[j][0], f[j][1], f[j][2], f[j + 1][0], f[j + 1][1], f[j + 1][2], f[j][3], f[j + 1][3]), .02); d = smin(d, q, i === 4 ? .06 : .035); }); return d; }; };
export const hand = (g: Draw, how: Hand, side: number, skin: string, coarse = false) => { const c = lin(skin), r = lin(shade(skin, .35, [190, 70, 50]));
  g.sculpt(`hand${how}${side}${skin}${coarse}`, handOf(how, side), x => { const k = clamp((x - .45) * 1.2); return [lerp(c[0], r[0], k), lerp(c[1], r[1], k), lerp(c[2], r[2], k)]; }, [-.15, -.5, -.55], [1.2, .45, .55], coarse ? .045 : .026, clay('#ffffff')); };
