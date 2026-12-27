// A curved tower made of straight sticks. Every measure comes from compute.py (data.json); the waist has radius 1.
import { type Cam, type Draw, type Look, type S, type Scene, type V3, DEG, MAT, add, blend, cross, io, lerp, mat, mix, noise, orbit, out3, polar, prog, ruler, smooth, sub, top, tree, unit } from '../../scene';
import data from './data.json';

const { ring: R, half: H, long: LONG, sticks: N, turn: TURN } = data, RED = 3;
/** how high the upper ring is when it is turned by a degrees: the sticks keep their length */
const rise = (a: number) => Math.sqrt(LONG ** 2 - (2 * R * Math.sin(a / 2 * DEG)) ** 2);
const stick = (i: number, n: number, a: number, y: number): [V3, V3] => [polar(360 * i / n, R, y), polar(360 * i / n + a, R, y + rise(a))];

// ---- the model on the desk
const Y = MAT + .14;
type Model = { /** how far each stick still is above its place, or null: not here yet */ drop?: (i: number) => number | null; /** the same for the upper ring */ lid?: number | null; low?: number; others?: Look };
const model = (g: Draw, a: number, o: Model = {}) => { mat(g, 9); const hoop = (y: number) => { g.disc([0, y, 0], R + .17, .17, 'brass', [0, 1, 0], R - .15); };
  hoop(Y + (o.low ?? 0)); if (o.lid !== null) hoop(Y + rise(a) + (o.lid ?? 0));
  for (let i = 0; i < N; i++) { const up = o.drop?.(i) ?? (o.drop ? null : 0); if (up === null) continue; const [p, q] = stick(i, N, a, Y + up); g.pill(mix(p, q, -.022), mix(p, q, 1.03), i === RED ? .066 : .056, i === RED ? 'plastic red' : o.others ?? 'wood'); } };
const red = (a: number) => stick(RED, N, a, Y), MID = Y + H;
const turned = (s: S) => TURN * smooth(prog(s.said('turn'), 0, 1.9));

// ---- the tower at sea
const FOOT = .62, HERO = 12, n = 24;
/** a stick that gives off light: it is drawn again a hair thicker, glowing, with a halo round it */
const shine = (g: Draw, a: V3, b: V3, r: number, color: string, k = 1) => { g.pill(a, b, r, `glow ${color}`); if (k > 0) g.beam(a, b, r * 7, color, .35 * k); };
const tower = (g: Draw, light: (i: number, way: number) => number = () => 0, waist = 0, glare = 1) => {
  for (const way of [1, -1]) for (let i = 0; i < n; i++) { const [p, q] = stick(i, n, way * TURN, FOOT), k = light(i, way); g.rod(p, q, .05, 'steel'); if (k > 0) shine(g, p, mix(p, q, k), way > 0 ? .054 : .03, way > 0 ? 'amber' : 'violet', glare); }
  for (const f of [-1, -.62, -.3, 0, .3, .62, 1]) g.ring([0, FOOT + H + f * H, 0], Math.hypot(1, f * Math.sqrt(R * R - 1)) + .05, Math.abs(f) === 1 ? .085 : .03, Math.abs(f) === 1 ? 'metal ink' : 'steel');
  const t = FOOT + 2 * H; g.disc([0, t + .1, 0], R + .34, .12, 'metal ink', [0, 1, 0], 1.5); for (const y of [.36, .52]) g.ring([0, t + y, 0], R + .3, .018, 'steel'); for (let i = 0; i < 40; i++) g.rod(polar(i * 9, R + .3, t + .14), polar(i * 9, R + .3, t + .52), .014, 'steel');
  g.turned([[0, 0], [R + .62, 0], [R + .44, .56], [0, .56]], 'stone'); g.ring([0, t + .03, 0], R + .2, .024, 'glow amber'); g.ring([0, FOOT, 0], R + .17, .022, 'glow amber');
  if (waist > 0) { g.ring([0, FOOT + H, 0], 1.1, .045 * waist, 'glow cream'); g.glow([0, FOOT + H, 0], 2.6, 'amber', .8 * waist); } };
const hero = (() => { const [p, q] = stick(HERO, n, TURN, FOOT), m = mix(p, q, .5); return { p, q, az: Math.atan2(m[2], m[0]) / DEG }; })();

// ---- a power plant's cooling tower: straight lines all the way round (t: height above its narrowest place)
const NECK = 3.7, TALL = 5.1, C = 2.2, line = (deg: number, y: number, w = 1): V3 => { const t = (y - NECK) / C, c = Math.cos(deg * DEG), z = Math.sin(deg * DEG); return [w * (c - z * t), y, w * (z + c * t)]; };
const rib = (i: number, r = 1): [V3, V3] => [line(i * 15, .5, r), line(i * 15, TALL, r)];
const cooling = (g: Draw, at: V3, T: number, k = 0) => g.group({ at }, () => { g.sheet((u, v) => line(360 * u, .5 + v * (TALL - .5)), { mat: 'stone', color: '#b3aea6' }, [72, 14]); g.sheet((u, v) => line(360 * u, .5 + v * (TALL - .5), .97), { mat: 'matte', color: '#5f5d5c' }, [48, 8]);
  for (let i = 0; i < 24; i++) { for (const to of [0, 25]) g.rod(line(i * 15 + to, 0), line(i * 15, .52), .04, 'stone'); const [a, b] = rib(i, 1.004), q = prog(k * 1.8 - (i % 12) / 15, 0, 1); g.rod(a, b, .02, 'matte #8d8880'); if (q > 0) shine(g, a, mix(a, b, q), .03, 'amber'); }
  for (let i = 0; i < 14; i++) { const q = (i / 14 + T * .12) % 1; g.glow([.5 * noise(i, T * .6) + q * 1.6, TALL - .2 + q * 3.8, .4 * noise(i + 40, T * .5)], .8 + 1.2 * q, 'white', .022 * (1 - q) * Math.min(1, q * 6)); } });

const up = (s: S): Cam => orbit({ look: [0, MID, 0], size: 7.6, az: 112, el: 8 })(s);
export const scene: Scene = {
  // the tower fills the sky, already moving on the first frame
  tower: { cam: orbit({ look: [[0, 3.9, 0], [0, 4.3, 0]], size: [7.6, 6.6], az: [186, 234], el: [-3, -4], fov: [46, 52], roll: [-4, 0] }), draw: g => tower(g) },
  // one stick lights up from end to end: it is straight
  one: { cam: orbit({ look: [[0, FOOT + H + 1.05, 0], [0, FOOT + H + 1.1, 0]], size: [6.3, 5.4], az: [hero.az + 16, hero.az - 1], el: [-8, -5], fov: 40, roll: [4, 0] }),
    draw: (g, s) => { const k = smooth(prog(s.said('straight'), -.55, .1)); g.mood({ dark: .35 * k }); tower(g, (i, way) => i === HERO && way > 0 ? k : 0); if (k > 0) { g.glow(mix(hero.p, hero.q, k), 1.1, 'cream', 1 - .5 * prog(s.said('straight'), .1, .5)); if (k === 1) { const d = unit(sub(hero.q, hero.p)), r = 5 * out3(prog(s.said('straight'), .1, .4)); g.beam(hero.q, add(hero.q, d, r), .16, 'cream', .9); g.beam(hero.p, add(hero.p, d, -r), .16, 'cream', .9); } } } },
  // a ring, the sticks one by one all round it, then the other ring
  rings: { cam: orbit({ look: [[0, 1.9, 0], [0, 3.7, 0]], size: [5.4, 7.4], az: [14, 66], el: [24, 7] }), blur: 3,
    draw: (g, s) => { const lid = prog(s.said('sticks'), -.12, .2), gap = (s.t - s.said('sticks') - .75) / N; model(g, 0, { low: 5 * (1 - out3(prog(s.t, -.1, .15))) * (s.t < .15 ? 1 : 0), lid: lid > 0 ? 6 * (1 - lid ** 1.6) : null, drop: i => { const at = .4 + i * 7 % N * gap, k = prog(s.t, at, at + .2); return k > 0 ? 5.5 * (1 - k ** 3) : null; } }); } },
  upright: { cam: orbit({ look: [[0, 2.6, 0], [0, 4.3, 0]], size: [6.2, 5.2], az: [62, 84], el: [3, 6], fov: 40 }), draw: (g, s) => { model(g, 0); const k = s.on('straight', .5); if (k > 0) { const [p, q] = red(0); shine(g, p, mix(p, q, k), .07, 'red'); } } },
  twist: { cam: orbit({ look: [[0, 5.9, 0], [0, MID + .1, 0]], size: [5, 6.9], az: [58, 112], el: [24, 7] }),
    draw: (g, s) => { const a = turned(s); model(g, a); const k = s.on('thinner', .45); if (k > 0) g.ring([0, MID, 0], lerp(2.6, 1.09, k), .05, 'glow amber'); } },
  // a ruler slides down the red stick: they touch all the way
  ruled: { cam: s => { const [p, q] = red(TURN); return orbit({ look: mix(p, q, lerp(.74, .6, smooth(s.k))), size: [3.4, 3.1], az: [128, 106], el: [4, 0], fov: 38, roll: [-8, -14] })(s); },
    draw: (g, s) => { model(g, TURN); const [p, q] = red(TURN), d = unit(sub(q, p)), m = mix(p, q, .5), o = unit([m[0], 0, m[2]]), side = cross(o, d), c = add(add(add(m, o, .12), side, .4), d, lerp(5.4, 1.75, out3(prog(s.t, .05, .9)))); ruler(g, add(c, d, 1.8), add(c, d, -1.8), { roll: 90, wide: .66 }); } },
  over: { cam: s => blend(up(s), top({ look: [0, MID, 0], size: 4.9, spin: [112, 126] })(s), io(prog(s.k, 0, .8))), draw: g => model(g, TURN) },
  // seen from above the red stick is a short cut across the circle
  cross: { cam: top({ look: [0, MID, 0], size: [4.8, 4.4], spin: [126, 138] }),
    draw: (g, s) => { model(g, TURN, { others: { mat: 'wood', opacity: lerp(1, .32, s.on('cuts', .5)) } }); const [p, q] = red(TURN); g.trace([p, q], { k: s.on('cuts', .7), color: '#ff5a3d', width: 9 }); g.trace(Array.from({ length: 60 }, (_, i) => polar(i * 6, R, Y + 2 * H)), { k: s.on('circle', .6), color: '#ffd84a', width: 5, close: true, dash: true }); } },
  // its middle is nearer to the centre than its ends
  waist: { cam: top({ look: [[0, MID, 0], [-.18, MID, .45]], size: [4.4, 3.8], spin: [138, 148] }),
    draw: (g, s) => { model(g, TURN, { others: { mat: 'wood', opacity: .32 } }); const [p, q] = red(TURN), at = mix(p, q, lerp(.97, .5, io(prog(s.t, .05, .95)))), c: V3 = [0, at[1], 0]; g.ball(at, .13, 'glow amber'); g.ball(c, .1, 'glow cream'); g.dim(c, at, `${(Math.hypot(at[0], at[2]) * data.waist_cm).toFixed(1)} cm`, { color: '#ffd84a', size: 46 }); } },
  // night falls while every stick lights up
  inside: { cam: s => ({ pos: [.2, lerp(.7, 1.5, s.k), .1], look: [.02, 9, 0], fov: lerp(70, 80, s.k), up: polar(40 + 60 * s.k, 1) }),
    draw: (g, s) => { g.mood({ dark: lerp(.3, .8, s.k) }); tower(g, (i, way) => out3(prog(s.t, (way > 0 ? .05 : .5) + i * .03, (way > 0 ? .4 : .85) + i * .03)), 0, .12); } },
  lit: { cam: orbit({ look: [[0, 3.4, 0], [0, 4, 0]], size: [5.6, 8.3], az: [222, 250], el: [-6, -3], fov: 48 }), draw: (g, s) => { g.mood({ dark: 1 }); tower(g, (i, way) => .88 + .12 * Math.sin(s.T * 7 - i * .9 + way), 1, .16); } },
  plant: { cam: orbit({ look: [[0, 3.1, 0], [0, 3.5, 0]], size: [5.6, 7], az: [60, 94], el: [2, 6], fov: 46 }),
    draw: (g, s) => { cooling(g, [0, 0, 0], s.T, prog(s.said('straight'), -.1, .9)); cooling(g, [-3.8, 0, -7], s.T + 3); cooling(g, [5.6, 0, -11], s.T + 6); for (const [x, z, h] of [[-2.6, 2.2, .8], [2.9, 1.6, 1], [3.6, .4, .7], [-3.3, .6, 1.1], [1.9, 3, .6]]) tree(g, { at: [x, 0, z] }, h); } },
};
