// Twelve balls on strings of different lengths. The lengths come from compute.py (data.json). Every shot shows the same swinging, on one
// clock that starts when the balls are let go: 16 seconds later, on the first beat of the answer, they are really back.
import { type Draw, type S, type Scene, type V3, DEG, lerp, orbit, prog, pulse, smooth, top } from '../../scene';
import data from './data.json';

const { balls: N, wait: WAIT, first: FIRST, angle: ANGLE, strings: L } = data, TOP = 6.3, GAP = .56;
const COLORS = ['#ff3b30', '#ff6a2a', '#ff9a1f', '#ffc928', '#d8e03a', '#7fd84a', '#35c98a', '#2bc4c9', '#3a9bf0', '#5b72f2', '#8b5cf6', '#c65cf0'];
/** seconds since the balls were let go. The first shot looks into the middle of it */
const clock = (s: S) => { const t = s.line('go'); return t < 0 ? t + 5.3 : t; };
const z = (i: number) => ((N - 1) / 2 - i) * GAP;
const swing = (i: number, t: number) => ANGLE * Math.cos(2 * Math.PI * (FIRST + i) * Math.max(0, t) / WAIT) * DEG;
const ball = (i: number, t: number): V3 => { const a = swing(i, t); return [L[i] * Math.sin(a), TOP - L[i] * Math.cos(a), z(i)]; };

/** the bar they hang from; it hangs from the roof itself */
const bar = (g: Draw) => { const e = z(0) + .5; g.box([0, TOP + .13, 0], [.34, .26, 2 * e], 'wood'); for (const f of [e - .15, .15 - e]) { g.ring([0, TOP + .13, f], .24, .035, 'steel', [0, 0, 1]); g.rod([0, TOP + .3, f], [0, 16, f], .03, 'steel'); } };
type Look = { /** how clearly ball i is seen */ see?: (i: number) => number; /** balls that give off light */ glow?: number };
const row = (g: Draw, t: number, { see = () => 1, glow = 0 }: Look = {}) => { for (let i = 0; i < N; i++) { const p = ball(i, t), o = see(i), c = COLORS[i]; g.rod([0, TOP, z(i)], p, .017, { mat: 'matte', color: 'cream', opacity: o });
  g.ball(p, .32, glow ? { mat: 'glow', color: c } : { mat: 'plastic', color: c, opacity: o }); if (glow) g.glow(p, .85, c, glow); } };
/** where a glowing ball just was */
const tail = (g: Draw, t: number) => { for (let i = 0; i < N; i++) for (let j = 1; j < 14; j++) g.glow(ball(i, t - j * .018), .5 * (1 - j / 18), COLORS[i], .3 * (1 - j / 14)); };

export const scene: Scene = {
  // the title stands over a snake that swings
  wave: { blur: 3, cam: orbit({ look: [[0, 3.55, 0], [0, 3.45, 0]], size: [6.9, 6.5], az: [68, 86], el: [3, 5], fov: 38 }), draw: (g, s) => { bar(g); row(g, clock(s)); } },
  // a board holds them all to one side, drops away, and they go together
  release: { blur: 3, cam: orbit({ look: [[.7, 3.5, 0], [0, 3.5, 0]], size: [6.8, 6.9], az: [128, 104], el: [6, 4], fov: 40 }),
    draw: (g, s) => { const t = clock(s), k = prog(t, 0, .5), a = ANGLE * DEG; bar(g); row(g, t); g.group({ at: [k * 2.6, -5 * k * k, 0], turn: ['z', -30 * k] }, () => g.box([(L[0] * .56) * Math.sin(a) + .33, TOP - L[0] * .62 * Math.cos(a), 0], [.12, 4.8, 2 * z(0) + .7], 'wood', ['z', ANGLE])); } },
  // from the side: every string is a bit shorter than the one before
  lengths: { cam: orbit({ look: [[0, 3.7, 0], [0, 3.8, 0]], size: [6.6, 7], az: [18, 4], el: [2, 1], fov: 30 }),
    draw: (g, s) => { bar(g); row(g, clock(s)); const k = s.on('length', .5), at = (i: number, dz: number): [V3, V3] => [[0, TOP, z(i) + dz], [0, TOP - L[i], z(i) + dz]];
      if (k > 0) { g.dim(...at(0, .42), `${data.longest_cm} cm`, { k, color: '#ff8a70', size: 46 }); g.dim(...at(N - 1, -.42), `${data.shortest_cm} cm`, { k: prog(s.said('string'), -.1, .3), color: '#d79bff', size: 46 }); } } },
  // the longest and the shortest, all others faint
  pair: { blur: 3, cam: orbit({ look: [[0, 3.5, 0], [0, 3.5, 0]], size: [6.8, 6.4], az: [97, 85], el: [2, 4], fov: 34 }),
    draw: (g, s) => { const k = smooth(prog(s.t, 0, .4)); g.mood({ dark: .45 * k }); bar(g); row(g, clock(s), { see: i => i === 0 || i === N - 1 ? 1 : lerp(1, .1, k) }); for (const i of [0, N - 1]) g.glow(ball(i, clock(s)), 1.1, COLORS[i], .5 * k); } },
  // from above: three rows, and a wave
  above: { cam: top({ look: [0, 2, .35], size: [7.2, 6.8], spin: [84, 98] }), draw: (g, s) => { g.mood({ dark: .8 }); const t = clock(s); tail(g, t); row(g, t, { glow: .35 }); } },
  snake: { cam: orbit({ look: [[0, 3.45, 0], [0, 3.45, 0]], size: [6.8, 6.4], az: [104, 82], el: [0, 7], fov: 36 }), draw: (g, s) => { g.mood({ dark: .8 }); const t = clock(s); bar(g); tail(g, t); row(g, t, { glow: .35 }); } },
  low: { cam: orbit({ look: [[0, 3.4, 0], [0, 3.45, 0]], size: [7.4, 6.3], az: [58, 90], el: [-4, 0], fov: [52, 34] }), draw: (g, s) => { g.mood({ dark: .8 }); const t = clock(s); bar(g); tail(g, t); row(g, t, { glow: .35 }); } },
  // seen from the end all strings are one line, on the beat on which the music comes back
  one: { cam: orbit({ look: [[.5, 3.6, 0], [0, 3.5, 0]], size: [6, 6.5], az: [90, 90], el: 0, fov: 20 }),
    draw: (g, s) => { const t = clock(s), k = pulse(s.t); g.mood({ dark: .25 * k }); bar(g); row(g, t); const a = ANGLE * DEG, end: V3 = [5.9 * Math.sin(a), TOP - 5.9 * Math.cos(a), z(0) + .3]; if (k > .01) { g.beam([0, TOP, z(0) + .3], end, .16, 'cream', .7 * k); for (let i = 0; i < N; i++) g.glow(ball(i, t), .8, COLORS[i], .3 * k); } } },
  row: { blur: 3, cam: orbit({ look: [[0, 3.5, 0], [0, 3.5, 0]], size: [6.8, 7.2], az: [66, 102], el: [6, 2], fov: 40 }), draw: (g, s) => { bar(g); row(g, clock(s)); } },
};
