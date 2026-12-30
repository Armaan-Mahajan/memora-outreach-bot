// How a train steers itself. Outside, the train stays where it is and the land turns under it; on the bench, one pair of wheels rolls the way compute.py worked it out.
import { type Draw, type S, type Scene, type V3, DEG, HERO, add, blend, house, human, io, lerp, orbit, out3, out5, prog, rand, smooth, tree } from '../../scene';
import data from './data.json';
const { R0, half: H, cone: C, slide: D, bend: B } = data;
const c = (color: string, rough = .75) => ({ mat: 'clay' as const, color, rough }), p = (color: string, rough = .3) => ({ mat: 'plastic' as const, color, rough });

// ── on the bench: one axle with its two wheels. The rails' tops are at y = 0, +x is ahead, +z is right
/** a wheel, its middle on z = 0 and its inner side towards -z: a rim, then the running part, wider on the inside by k */
const wheel = (g: Draw, k: number, look: string, hot = 0) => { const r = (z: number) => R0 - k * z;
  g.group({ at: [0, 0, 0], turn: ['x', 90] }, () => { g.turned([[.3, -.78], [r(-.6) + .42, -.78], [r(-.6) + .42, -.62], [r(-.5) + .03, -.5], [r(.62), .62], [r(.62) - .26, .7], [r(.62) - .3, .5], [.62, .42], [.55, .8], [.3, .8]], look);
    if (hot) g.turned([[r(-.5) + .06, -.5], [r(.62) + .03, .62], [r(.62), .62], [r(-.5) + .03, -.5]], { mat: 'glow', color: 'amber', opacity: hot, glow: 1.1 }); });
  for (let i = 0; i < 6; i++) { const a = i * 60 * DEG; g.ball([.95 * Math.cos(a), .95 * Math.sin(a), .5], .11, 'brass'); } };
/** the pair, slid by d to the right: it leans a little, because the right wheel stands on its wide part */
const pair = (g: Draw, spin: number, d = 0, k = C, o: { axle?: number; hot?: number; look?: string } = {}) => { const lean = Math.atan2(2 * k * d, 2 * H) / DEG;
  g.group({ at: [0, R0, d], turn: ['x', -lean] }, () => g.group({ at: [0, 0, 0], turn: ['z', -spin] }, () => { g.rod([0, 0, -H - 1], [0, 0, H + 1], .26, o.axle ? { mat: 'glow', color: 'amber', glow: .5 + .7 * o.axle } : 'steel');
    for (const s of [1, -1]) g.group({ at: [0, 0, s * H], turn: ['y', s > 0 ? 0 : 180] }, () => { wheel(g, k, o.look ?? '#c9483a', o.hot ?? 0); g.rod([0, .7, .56], [0, 1.24, .5], .13, 'white'); }); })); };
const rail = (g: Draw, a: V3, b: V3, hot = 0) => { const l = { mat: 'steel', color: '#9aa3ad' } as const; g.tube([add(a, [0, -.12, 0]), add(b, [0, -.12, 0])], .16, l); g.rod(add(a, [0, -.4, 0]), add(b, [0, -.4, 0]), .1, l); if (hot) g.tube([add(a, [0, .02, 0]), add(b, [0, .02, 0])], .09, { mat: 'glow', color: 'amber', glow: hot }); };
/** a straight piece of track that runs back under the wheels */
const straight = (g: Draw, x = 0) => { for (const s of [1, -1]) for (let i = 0; i < 6; i++) rail(g, [-15 + i * 5, 0, s * H], [-10 + i * 5, 0, s * H]); for (let i = 0; i < 16; i++) { const q = -15 + ((i * 1.9 - x) % 30.4 + 30.4) % 30.4; g.box([q, -.72, 0], [.8, .42, 7], 'wood'); } };
/** a bend to the left with the radius in which this pair rolls without slipping; `q` degrees of it, the outer rail lit from its start on */
const bent = (g: Draw, from: number, to: number, hot = 0) => { const n = Math.ceil((to - from) / 2), at = (a: number, r: number): V3 => [r * Math.sin(a * DEG), 0, -B + r * Math.cos(a * DEG)];
  for (const s of [1, -1]) { const pts = Array.from({ length: n + 1 }, (_, i) => at(from + (to - from) * i / n, B + s * H)); g.tube(pts.map(v => add(v, [0, -.12, 0])), .16, { mat: 'steel', color: '#9aa3ad' });
    if (s > 0 && hot > 0) g.tube(Array.from({ length: n + 1 }, (_, i) => add(at(from + (to - from) * hot * i / n, B + H), [0, .06, 0])), .2, { mat: 'glow', color: 'amber', glow: 1.2 }); }
  for (let a = Math.ceil(from / 4) * 4; a <= to; a += 4) g.group({ at: at(a, B), turn: ['y', a] }, () => g.box([0, -.72, 0], [.8, .42, 7], 'wood')); };
/** the pair on that bend after `a` degrees of it: each turn takes it as far as its rail goes */
const onBend = (g: Draw, a: number, o = {}) => g.group({ at: [B * Math.sin(a * DEG), 0, -B + B * Math.cos(a * DEG)], turn: ['y', a] }, () => pair(g, a * B / R0, D, C, o));

// the track lies on the bench: its rails' tops are UP above it. bench() draws at that height, the bend smaller so that it fits on the table
const UP = .95, SMALL = .42, bench = (g: Draw, f: () => void) => g.group({ at: [0, UP, 0] }, f), table = (g: Draw, f: () => void) => g.group({ at: [0, UP * SMALL, B * SMALL * .55], size: SMALL }, f), T0 = (v: V3): V3 => [v[0] * SMALL, (v[1] + UP) * SMALL, v[2] * SMALL + B * SMALL * .55];
const onRing = (a: number, y: number): V3 => T0([B * Math.sin(a * DEG), y, -B + B * Math.cos(a * DEG)]);

// ── outside: the engine heads for +x, the bend goes left round [0, 0, -L]
const L = 74, SPEED = 20, GO = (T: number) => T * SPEED / L / DEG;
const ring = (a: number, r = L, y = 0): V3 => [r * Math.sin(a * DEG), y, -L + r * Math.cos(a * DEG)];
const land = (g: Draw, T: number) => { const q = GO(T); g.disc([0, -1.35, -L], 260, 1, c('#7cbb4b', .9), [0, 1, 0]); g.group({ at: [0, -.82, -L], turn: ['y', 0] }, () => g.disc([0, 0, 0], L + 5, .3, c('#cdb48a', .95), [0, 1, 0], L - 5));
  for (const s of [1, -1]) g.ring([0, 0, -L], L + 2.1 * s, .17, { mat: 'steel', color: '#8d98a3' }, [0, 1, 0]);
  for (let i = 0; i < 110; i++) { const a = -70 + ((i * 1.6 - q) % 176 + 176) % 176; g.group({ at: ring(a, L, -.45), turn: ['y', a] }, () => g.box([0, 0, 0], [.9, .4, 6.4], c('#7a5232'))); }
  for (let i = 0; i < 40; i++) { const a = -80 + ((i * 9 - q) % 360 + 360) % 360; if (a > 110) continue; const out = i % 2 ? 1 : -1, r = L + (out > 0 ? 40 : -12) + out * 18 * rand(i, 3); tree(g, { at: ring(a, r, -.9), size: 1.1 + .5 * rand(i, 4) }, 6 + 3 * rand(i, 5), i % 3 ? 'leaf' : 'pine'); }
  for (let i = 0; i < 6; i++) { const a = -80 + ((i * 60 + 24 - q) % 360 + 360) % 360; if (a > 110) continue; house(g, { at: ring(a, L + 32, -.9), turn: ['y', a + 180], size: 1.7 }, { look: ['#f3e6cf', '#e98c9c', '#f0c04a'][i % 3], roof: '#a34a30' }); }
  for (let i = 0; i < 7; i++) g.ball([Math.cos(i * .9) * 190, 2, -L + Math.sin(i * .9) * 190], [70, 14 + 9 * rand(i, 6), 40], c(i % 2 ? '#69a844' : '#8ac65a', .95)); };
const small = (g: Draw, x: number, r: number, T: number) => { for (const s of [1, -1]) g.group({ at: [x, r, 2.1 * s], turn: ['z', -T * SPEED / r / DEG] }, () => { g.disc([0, 0, 0], r, .5, c('#2b3350'), [0, 0, 1]); g.disc([0, 0, .27 * s], r * .8, .06, c('#f0b32e'), [0, 0, 1], r * .62); for (let i = 0; i < 4; i++) { const a = i * 45 * DEG, e: V3 = [r * .7 * Math.cos(a), r * .7 * Math.sin(a), .3 * s]; g.rod(e, [-e[0], -e[1], e[2]], .09, c('#f0b32e')); } }); };
/** the engine: its cab is open at the sides. lever: 0 back … 1 pushed ahead */
const engine = (g: Draw, T: number, lever = .2, smoke = true) => { const red = p('#d8382c'), dark = c('#2b3350'), bob = .05 * Math.sin(T * 23) + .04 * Math.sin(T * 14);
  for (const [x, r] of [[5.4, 1.05], [2.6, 1.05], [-.4, 1.05], [-4.4, 1.5]]) small(g, x, r, T);
  g.group({ at: [0, bob, 0], turn: ['x', .5 * Math.sin(T * 9)] }, () => { g.box([.3, 2.1, 0], [14, .7, 4.8], dark); g.rod([-1.6, 4.1, 0], [6.9, 4.1, 0], 1.75, red); for (const x of [.4, 3, 5.4]) g.ring([x, 4.1, 0], 1.77, .1, 'brass', [1, 0, 0]);
    g.disc([7, 4.1, 0], 1.5, .3, dark, [1, 0, 0]); g.disc([7.2, 4.1, 0], .34, .2, 'brass', [1, 0, 0]); g.ball([2.6, 5.9, 0], [.8, .75, .8], 'brass');
    g.group({ at: [5.1, 0, 0] }, () => g.turned([[.5, 5.5], [.55, 7.3], [.95, 8.0], [1.0, 8.3], [.75, 8.3], [.45, 7.3]], dark)); g.ball([6.9, 6.35, 0], .55, 'brass'); g.ball([7.3, 6.35, 0], .4, { mat: 'glow', color: '#fff2c0', glow: 1.4 });
    g.group({ at: [7.4, 1.6, 0], turn: ['z', 0] }, () => { for (let i = -3; i <= 3; i++) g.rod([0, .7, i * .5], [1.5, -.9, i * .72], .13, red); g.rod([1.5, -.9, -2.2], [1.5, -.9, 2.2], .16, red); });
    // the cab
    g.box([-1.75, 3.9, 0], [.3, 3.2, 4.7], red); g.box([-7, 3.3, 0], [.3, 2.0, 4.7], red); for (const s of [1, -1]) { g.box([-4.4, 2.95, 2.3 * s], [5.2, 1.3, .22], red); g.box([-4.4, 3.65, 2.3 * s], [5.4, .16, .4], 'brass'); for (const x of [-1.75, -7]) g.rod([x, 2.4, 2.25 * s], [x, 8.7, 2.25 * s], .15, red); }
    g.slab([[-7.9, -2.9], [-.9, -2.9], [-.9, 2.9], [-7.9, 2.9]], .01, dark); g.box([-4.4, 8.85, 0], [7.2, .34, 5.8], dark); g.box([-4.4, 2.35, 0], [5.4, .2, 4.4], 'wood');
    g.box([-1.95, 5.75, 0], [.1, .8, 2.9], 'brass'); g.card([-2.02, 5.75, 0], 2.7, .62, 'plate', (x, w, h) => { x.fillStyle = '#7a4a12'; x.fillRect(0, 0, w, h); x.fillStyle = '#ffe6a0'; x.font = `bold ${h * .62}px sans-serif`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('MEMORA LINE', w / 2, h / 2); }, { turn: ['y', -90] });
    g.group({ at: [-2.5, 2.4, .9], turn: ['z', lerp(34, 2, lever)] }, () => { g.rod([0, 0, 0], [0, 2.6, 0], .11, 'steel'); g.ball([0, 2.75, 0], .3, p('#f0b32e')); }); });
  for (let i = 0; i < (smoke ? 12 : 0); i++) { const q = ((T * .9 + i / 12) % 1 + 1) % 1, back = q * 22; g.ball(add(ring(-back / L / DEG, L + .4, 8.6 + 4.4 * out3(q)), [5.1, 0, 0]), .5 + 1.9 * q ** .7, { ...c('#fbfaf5', .95), opacity: 1 - smooth(prog(q, .75, 1)) }); } };
const wagons = (g: Draw, T: number) => { for (const [i, col] of [[1, '#2f8f86'], [2, '#f0a92b'], [3, '#3f73c8']] as [number, string][]) { const a = -(i * 13.2 + .6) / L / DEG; g.group({ at: ring(a), turn: ['y', a] }, () => { for (const x of [-3.6, 3.6]) small(g, x, 1.05, T + i); g.box([0, 2.1, 0], [11.6, .6, 4.6], c('#2b3350')); g.box([0, 4.6, 0], [11, 4.6, 4.7], p(col)); g.box([0, 7.1, 0], [11.8, .5, 5.3], c('#fbf6ea')); for (const s of [1, -1]) for (let j = -2; j <= 2; j++) { g.box([j * 2, 5.1, 2.36 * s], [1.5, 1.9, .1], 'brass'); g.box([j * 2, 5.1, 2.42 * s], [1.25, 1.65, .1], p('#bfe4ff', .1)); } }); } };
/** smoke: false in the cab, where it would only hang over the roof as a grey lump */
const world = (g: Draw, T: number, lever?: number, smoke = true) => { land(g, T); wagons(g, T); engine(g, T, lever, smoke); };
/** the driver stands in the cab */
const FEET: V3 = [-4.4, 2.45, .2];
const START = orbit({ look: [2.2, 4.3, 0], size: 15, az: 22, el: 6, fov: 46 })({ k: 0 } as S);

export const scene: Scene = {
  train: { cam: s => blend(START, orbit({ look: [1, 4.8, .4], size: 10.5, az: 48, el: 3, fov: 46 })(s), io(s.k)), draw: (g, { step: s, T }) => { world(g, T); human(g, s.T, { at: FEET, size: .82, turn: ['y', -40] }, HERO, { mood: 'calm', right: 'head', left: 'head' }); } },
  // no hands on anything
  hands: { cam: orbit({ look: [[-3.9, 5.8, 1], [-4.2, 5.9, 1]], size: [5.2, 4.3], az: [66, 78], el: [2, 0], fov: 40, ease: out3 }), draw: (g, { step: s, T }) => { world(g, T, undefined, false); human(g, s.T, { at: FEET, size: .82, turn: ['y', -74] }, HERO, { mood: ['calm', 'smug', s.on('train', .2)], right: ['head', 'shrug', out5(prog(s.said('steering'), .1, .35))], left: ['head', 'shrug', out5(prog(s.said('steering'), .1, .35))], tilt: 7, sway: 3 * Math.sin(s.T * 5) }); } },
  // one axle, two wheels
  axle: { cam: orbit({ look: [0, 2.45, 0], size: [8.2, 6.4], az: [38, 24], el: [14, 8], fov: 34, ease: out3 }), draw: (g, s) => bench(g, () => { const x = s.t * 3.2; straight(g, x); pair(g, x / R0 / DEG, 0, C, { axle: s.on('axle', .3) }); }) },
  together: { cam: orbit({ look: [0, 2.55, .4], size: [5.6, 5.0], az: [68, 52], el: 4, fov: 34 }), draw: (g, s) => bench(g, () => { const x = s.T * 3.2; straight(g, x); pair(g, x / R0 / DEG, 0, C, { axle: 1 }); }) },
  // the outer rail is longer
  outer: { cam: orbit({ look: [onRing(8, 0), onRing(20, 0)], size: [6.6, 5.6], az: [80, 58], el: [44, 34], fov: 36 }), draw: (g, s) => table(g, () => { bent(g, -34, 70, io(prog(s.said('outer'), -.1, .75))); onBend(g, lerp(-12, 14, s.k)); }) },
  // straight wheels would have to slip
  slip: { cam: orbit({ look: [0, 2.25, H - .3], size: [4.6, 3.8], az: [60, 44], el: 3, fov: 38 }), draw: (g, s) => bench(g, () => { const x = s.t * 3; straight(g, x); pair(g, x / R0 / DEG * .3, .1 * Math.sin(s.t * 60), 0, { look: '#7b8794' }); const at: V3 = [-.1, .06, H];
    g.glow(at, 1.5 + .4 * Math.sin(s.t * 70), '#ffb347', 1.2); for (let i = 0; i < 60; i++) { const q = (s.t * 2.2 + rand(i, 1)) % 1, d: V3 = [-1.2 - 3.6 * rand(i, 2), 1 + 3.2 * rand(i, 3), (rand(i, 4) - .1) * 2.6], pt = (t: number): V3 => [at[0] + d[0] * t, at[1] + d[1] * t - 4.2 * t * t, at[2] + d[2] * t]; g.beam(pt(Math.max(0, q - .07)), pt(q), .13, i % 3 ? '#ffd27a' : 'white', 1.4 * (1 - q)); } }) },
  // the shape: the wheel goes on as a cone, to its tip
  cone: { cam: orbit({ look: [[0, 2.65, H], [0, 2.75, H + 1.2]], size: [3.6, 5.6], az: [18, 6], el: [3, 5], fov: 34, ease: out3 }), draw: (g, s) => bench(g, () => { straight(g); pair(g, 20 * s.t, 0, C); const k = out3(s.on('cone', .7)), far = R0 / C, tip = lerp(.7, far, k); if (k > 0) g.group({ at: [0, R0, H], turn: ['x', 90] }, () => g.sheet((u, v) => { const z = lerp(.66, tip, v), r = Math.max(.01, R0 - C * z); return [r * Math.cos(u * 2 * Math.PI), z, r * Math.sin(u * 2 * Math.PI)]; }, { mat: 'glow', color: 'amber', opacity: .42, glow: .8 }, [48, 2])); }) },
  inside: { cam: orbit({ look: [0, 2.45, H - .1], size: [3.9, 3.3], az: [3, -4], el: 1, fov: 24 }), draw: (g, s) => bench(g, () => { straight(g); pair(g, 20 * s.T, 0, C, { hot: s.on('wider', .3) }); }) },
  // it slides to the right, and leans on the wide part of the right wheel
  bends: { cam: orbit({ look: [onRing(6, 1), onRing(14, 1)], size: [5.6, 4.6], az: [166, 176], el: [22, 14], fov: 44 }), draw: (g, s) => table(g, () => { bent(g, -20, 74); const a = lerp(-6, 7, s.k); onBend(g, a); const k = s.on('left', .4); if (k > 0) g.trace(Array.from({ length: 20 }, (_, i): V3 => { const q = a + 6 + 34 * k * i / 19; return [B * Math.sin(q * DEG), .1, -B + B * Math.cos(q * DEG)]; }), { color: '#ffd84a', width: 12 }); }) },
  slides: { cam: orbit({ look: [[0, 2.35, 0], [0, 2.35, .3]], size: [7, 5.6], az: [184, 176], el: [6, 3], fov: 30 }), draw: (g, s) => bench(g, () => { const x = s.T * 3.2, d = D * out3(prog(s.said('slides'), 0, .9)); straight(g, x); pair(g, x / R0 / DEG, d); const k = s.on('slides', .4); if (k > 0) g.arrow([0, 3.7, -1.3 + d], [0, 3.7, -1.3 + d + 2.6 * k], .13, 'glow amber'); }) },
  right: { cam: orbit({ look: [[0, 1.90, H], [0, 1.85, H]], size: [3.2, 2.7], az: [172, 180], el: [5, 3], fov: 26 }), draw: (g, s) => bench(g, () => { const x = s.T * 3.2; straight(g, x); pair(g, x / R0 / DEG, D); belt(g, 1, s.on('wide', .3)); }) },
  left: { cam: orbit({ look: [[0, 1.85, -H], [0, 1.90, -H]], size: [2.8, 3.1], az: [186, 178], el: [3, 5], fov: 26 }), draw: (g, s) => bench(g, () => { const x = s.T * 3.2; straight(g, x); pair(g, x / R0 / DEG, D); belt(g, -1, s.on('narrow', .3)); }) },
  // and so it goes round by itself
  round: { cam: s => orbit({ look: onRing(lerp(-16, 24, s.k), 1.2), size: [4.2, 4.6], az: [62, 40], el: [18, 26], fov: 38 })(s), draw: (g, s) => table(g, () => { const a = lerp(-16, 24, s.k); bent(g, -40, 90); onBend(g, a); trail(g, a); }) },
  itself: { cam: s => { const a = lerp(4, 44, s.k); return orbit({ look: onRing(a, 1.5), size: [2.7, 3.7], az: [-6 + a, -24 + a], el: [8, 16], fov: 42 })(s); }, draw: (g, s) => table(g, () => { const a = lerp(4, 44, s.k); bent(g, -40, 100); onBend(g, a, { axle: s.on('itself', .4) }); trail(g, a); }) },
  // the only thing left to do. The camera goes back out to where the reel begins
  speed: { cam: s => blend(orbit({ look: [-3.4, 5.4, .8], size: 4.6, az: 128, el: 4, fov: 42 })(s), START, io(prog(s.t, s.dur * .5, s.dur))), draw: (g, { step: s, T, reel, t, dur }) => { const k = out5(prog(s.said('picks'), 0, .5)), out = prog(t, dur * .62, dur * .75) > 0; world(g, T - reel, lerp(.2, 1, k)); const q = lerp(34, 2, lerp(.2, 1, k)) * DEG, hand: V3 = [(-2.5 - 2.75 * Math.sin(q) - FEET[0]) / .82, (2.75 * Math.cos(q) - .05) / .82, .85];
    human(g, s.T, { at: FEET, size: .82, turn: ['y', out ? -40 : -12] }, HERO, out ? { mood: 'calm', right: 'head', left: 'head' } : { mood: ['calm', 'happy', k], right: hand, left: 'hips', lean: 6 * k }); } },
};
/** the circle a wheel rolls on now, lit: side 1 right, -1 left */
function belt(g: Draw, side: number, k: number) { if (k <= 0) return; const r = R0 + side * C * D, lean = Math.atan2(2 * C * D, 2 * H); g.group({ at: [0, R0 + side * C * D, side * H], turn: ['x', -lean / DEG] }, () => g.ring([0, 0, 0], r + .03, .07, { mat: 'glow', color: side > 0 ? 'amber' : 'sky', glow: 1.3 * k }, [0, 0, 1])); }
/** how far each wheel has come */
function trail(g: Draw, a: number) { for (const s of [1, -1]) g.tube(Array.from({ length: 24 }, (_, i): V3 => { const q = lerp(-16, a, i / 23), r = B + s * H; return [r * Math.sin(q * DEG), .06, -B + r * Math.cos(q * DEG)]; }), .13, { mat: 'glow', color: s > 0 ? 'amber' : 'sky', glow: 1.1 }); }
export type { S };
