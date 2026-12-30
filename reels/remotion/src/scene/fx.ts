// What makes a moment hit: sparks, a ring that runs over the floor, a blade of light. Each takes t, the seconds since it happened, and
// draws nothing before that or once it is over, so it can stand in every frame of a shot.
import { type V3, add, clamp, dot, out3, out5, rand, times, unit } from './math.ts';
import type { Draw } from './types.ts';

/** sparks that fly from a point (or from anywhere along a line, `along`) and fall; dir: where most of them go; floor: they bounce off it */
export const sparks = (g: Draw, at: V3, t: number, o: { n?: number; color?: string; speed?: number; dir?: V3; spread?: number; life?: number; along?: V3; size?: number; floor?: number; seed?: number } = {}) => { const life = o.life ?? .8; if (t < 0 || t > life) return; const n = o.n ?? 40, v0 = o.speed ?? 6, dir = unit(o.dir ?? [0, 1, 0]), wide = o.spread ?? .8, y0 = o.floor ?? 0, size = o.size ?? .05, seed = o.seed ?? 1, G = 11;
  const pts: V3[] = [], rs: number[] = []; for (let i = 0; i < n; i++) { const mine = life * (.45 + .55 * rand(i, seed)), left = 1 - t / mine; if (left <= 0) continue; const a = rand(i, seed + 1) * 2 * Math.PI, c = 2 * rand(i, seed + 2) - 1, s = Math.sqrt(1 - c * c), d = unit(add(dir, [s * Math.cos(a), c, s * Math.sin(a)], wide)), v = v0 * (.35 + .65 * rand(i, seed + 3)), p = add(o.along ? add(at, o.along, rand(i, seed + 4)) : at, d, v * t); let y = p[1] - G * t * t / 2; if (y < y0) y = y0 + Math.abs(y - y0) * .3;
    pts.push([p[0], y, p[2]]); rs.push(size * (.4 + .6 * left) * (.6 + .8 * rand(i, seed + 5))); }
  if (pts.length) g.dots(pts, rs, { mat: 'glow', color: o.color ?? '#ffd27a' }); g.glow(o.along ? add(at, o.along, .5) : at, 1.1, o.color ?? '#ffb347', .3 * (1 - t / life) ** 2); };

/** a ring of light that runs outwards over the floor (or about `axis`) from where something landed */
export const shock = (g: Draw, at: V3, t: number, o: { color?: string; r?: number; life?: number; axis?: V3 } = {}) => { const life = o.life ?? .55; if (t < 0 || t > life) return; const k = t / life, r = (o.r ?? 5) * out3(k); if (r > .02) { g.ring(at, r, .05 * (1 - k) + .004, { mat: 'glow', color: o.color ?? '#ffe7a8', opacity: clamp(1.1 - k) }, o.axis); g.ring(at, r * .72, .025 * (1 - k) + .003, { mat: 'glow', color: o.color ?? '#ffe7a8', opacity: .5 * (1 - k) }, o.axis); } g.glow(at, 1.4, o.color ?? '#ffe7a8', .22 * (1 - k) ** 3); };

/** a blade of light that comes down from a to b in .16 s, and the cut that glows on after it; `thick`: how far the cut goes back */
export const blade = (g: Draw, a: V3, b: V3, t: number, o: { color?: string; life?: number; back?: V3 } = {}) => { const life = o.life ?? .7, col = o.color ?? '#fff1c2'; if (t < -.12 || t > life) return; const way = add(b, a, -1), L = Math.sqrt(dot(way, way)), k = clamp((t + .12) / .16), tip = add(a, way, out5(k)), fade = t < .04 ? 1 : Math.max(0, 1 - (t - .04) / (life - .04));
  g.beam(add(a, unit(way), -.6 * L * (1 - k)), tip, .10 * fade + .02, col, fade); if (o.back) g.beam(add(add(a, unit(way), -.6 * L * (1 - k)), o.back), add(tip, o.back), .08 * fade + .02, col, .7 * fade); g.glow(tip, 1.5, '#ffc24a', fade); if (t >= 0) g.glow(add(a, times(way, .5)), 1.9, '#ffb03a', .5 * fade); };
