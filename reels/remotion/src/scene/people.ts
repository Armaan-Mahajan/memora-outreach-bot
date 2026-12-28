// People with faces, for reels that tell a story: toy figures 6.5 tall, made of the same materials and lit by the same light as everything
// else in a scene. human(g, s.T, frame, who, doing) draws one: `who` is the same in every shot, `doing` is what this moment needs.
import { type Frame, type P2, type V3, add, clamp, cross, dot, len, lerp, mix, noise, rand, sub, times, unit } from './math.ts';
import type { Draw, Look } from './types.ts';

const D = Math.PI / 180;
const matte = (color: string): Look => ({ mat: 'matte', color });

// ---- who
export type Hair = 'messy' | 'short' | 'bun' | 'long' | 'curly' | 'sides' | 'none';
export type Hat = 'straw' | 'hard' | 'cap' | 'top' | 'crown' | 'captain' | 'flat';
export type Who = { skin?: string; hair?: Hair; hairColor?: string; hat?: Hat; hatColor?: string; moustache?: boolean; beard?: boolean; glasses?: boolean; goggles?: boolean;
  top?: string; bottom?: string; shoes?: string; /** over the shirt */ over?: 'overalls' | 'suit' | 'coat' | 'apron'; overColor?: string; /** bare forearms */ rolled?: boolean;
  /** 0 slim … 1 broad */ build?: number; /** 1 is 6.5 units; a child about .75 */ tall?: number; /** another number, another rhythm of blinking and breathing */ seed?: number };
/** ready-made people to start from: change a few things and they are somebody else */
export const CAST = {
  inventor: { skin: '#e8b48c', hair: 'messy', hairColor: '#7a3b1c', goggles: true, top: '#ff8420', over: 'overalls', overColor: '#3c68c4', shoes: '#5a3a22', rolled: true, build: .1, seed: 1 },
  farmer: { skin: '#eab592', hair: 'sides', hairColor: '#d9d6cf', hat: 'straw', moustache: true, top: '#c8322c', bottom: '#5b4632', over: 'apron', overColor: '#4c7a3b', shoes: '#33261c', rolled: true, build: .9, seed: 2 },
  boss: { skin: '#dba27c', hair: 'sides', hairColor: '#4a3a30', moustache: true, over: 'suit', overColor: '#39415f', top: '#f4f1ea', bottom: '#2c3350', shoes: '#17181c', build: .85, seed: 3 },
  engineer: { skin: '#8d5a3b', hair: 'bun', hairColor: '#1d1613', hat: 'hard', hatColor: '#ffd84a', top: '#2f9e98', bottom: '#3d4763', shoes: '#5a3a22', build: .15, seed: 4 },
  scientist: { skin: '#c98d62', hair: 'curly', hairColor: '#22191a', glasses: true, over: 'coat', overColor: '#f4f1ea', top: '#7a55f0', bottom: '#3b4466', shoes: '#33261c', build: .25, seed: 5 },
  kid: { skin: '#b97a50', hair: 'short', hairColor: '#241a16', hat: 'cap', hatColor: '#ff3b22', top: '#ffd84a', bottom: '#2f63d8', shoes: '#f4f1ea', rolled: true, build: .1, tall: .76, seed: 6 },
  captain: { skin: '#e0a884', hair: 'short', hairColor: '#e6e2da', hat: 'captain', beard: true, over: 'suit', overColor: '#2b3866', top: '#f4f1ea', bottom: '#2b3866', shoes: '#17181c', build: .6, seed: 7 },
  queen: { skin: '#6f452c', hair: 'long', hairColor: '#1a1412', hat: 'crown', over: 'coat', overColor: '#96305a', top: '#ffcb62', bottom: '#5b1438', shoes: '#ffcb62', build: .3, seed: 8 } } as const satisfies Record<string, Who>;

// ---- what the face says
/** brow: how high; tilt: + angry, - sad (degrees); lid, low: how far the upper and lower lid close; eye, pupil: size; smile -1 … 1; open, wide: the mouth; teeth; odd: one brow and one corner higher */
type Face = { brow: number; tilt: number; lid: number; low: number; eye: number; pupil: number; smile: number; open: number; wide: number; teeth: number; odd: number; red: number };
const face = (o: Partial<Face>): Face => ({ brow: 0, tilt: -4, lid: .16, low: 0, eye: 1, pupil: 1, smile: .25, open: 0, wide: .8, teeth: 0, odd: 0, red: 0, ...o });
export const MOODS = {
  calm: face({}), happy: face({ brow: .35, tilt: -10, lid: .06, low: .3, smile: .95, open: .55, wide: .95, teeth: 1 }), proud: face({ brow: .3, tilt: -6, lid: .42, low: .2, smile: .75, wide: .9 }),
  laugh: face({ brow: .6, tilt: -14, lid: 1, low: .5, smile: 1, open: .9, wide: 1.12, teeth: 1, red: .5 }), smug: face({ brow: .2, tilt: 2, lid: .48, low: .2, smile: .55, wide: .85, odd: .8 }),
  angry: face({ brow: -.55, tilt: 25, lid: .24, low: .22, smile: -.7, open: .22, wide: .95, teeth: 1, red: .6 }), shout: face({ brow: -.5, tilt: 27, lid: .12, low: .1, pupil: .8, smile: -.45, open: 1, wide: 1.05, teeth: 1, red: 1 }),
  shock: face({ brow: 1, tilt: -10, lid: 0, eye: 1.22, pupil: .58, smile: -.1, open: .85, wide: .52 }), worried: face({ brow: .4, tilt: -24, lid: .04, eye: 1.05, pupil: .85, smile: -.5, open: .16, wide: .8, teeth: 1 }),
  sad: face({ brow: .15, tilt: -28, lid: .36, smile: -.85, wide: .7 }), puzzled: face({ brow: .15, tilt: 2, lid: .2, smile: -.25, wide: .6, odd: 1 }), focus: face({ brow: -.3, tilt: 13, lid: .3, low: .25, smile: -.05, wide: .55 }), sleep: face({ brow: .1, tilt: -8, lid: 1, smile: .05, open: .16, wide: .4 }) } as const;
export type Mood3 = keyof typeof MOODS;
const blendFace = (a: Face, b: Face, k: number): Face => Object.fromEntries(Object.keys(a).map(n => [n, lerp(a[n as keyof Face], b[n as keyof Face], k)])) as Face;

// ---- what the hands do: where each hand is (x to the front, y up, z out to its own side), how it is held, and which way the elbow points
type Hand = 'open' | 'fist' | 'point';
type Reach = { to: V3; hand: Hand; elbow: V3 };
const reach = (to: V3, hand: Hand = 'open', elbow: V3 = [-.5, -.6, .7]): Reach => ({ to, hand, elbow });
export const GESTURES = {
  down: reach([.14, 1.98, 1.12]), hips: reach([.22, 2.42, .8], 'fist', [-.5, 0, 1]), belly: reach([1.0, 2.75, .42], 'open', [-.2, -.5, 1]), hold: reach([1.25, 2.95, .42], 'fist'), offer: reach([1.35, 2.95, .85], 'open', [-.3, -1, .4]),
  point: reach([1.75, 3.75, .5], 'point', [-.2, -.8, .5]), 'point up': reach([.75, 4.95, 1.15], 'point', [.2, -.3, 1]), 'point down': reach([1.25, 2.25, .6], 'point', [-.4, .1, 1]), up: reach([.3, 5.1, 1.35], 'open', [0, 0, 1]), cheer: reach([.35, 5.1, 1.2], 'fist', [0, 0, 1]),
  head: reach([.25, 4.75, 1.18], 'open', [0, .1, 1]), face: reach([1.18, 4.72, .3], 'open', [0, -.6, 1]), chin: reach([1.02, 3.95, .22], 'fist', [0, -1, .6]), shrug: reach([.65, 3.2, 1.75], 'open', [-.3, -1, .2]), fist: reach([1.05, 4.05, 1.0], 'fist', [-.2, -.9, .6]), cross: reach([.98, 3.12, -.38], 'fist', [.1, -.5, 1]), back: reach([-.75, 2.5, .3], 'fist', [-.4, -.3, 1]) } as const;
export type Gesture = keyof typeof GESTURES;
export type ArmPose = Gesture | V3 | [ArmPose, ArmPose, number];
const armOf = (p: ArmPose): Reach => { if (typeof p === 'string') { const q = GESTURES[p]; if (!q) throw new Error(`human: there is no gesture "${p}". Gestures: ${Object.keys(GESTURES).join(', ')}`); return q as Reach; }
  if (typeof p[0] === 'number') return reach(p as V3, 'fist'); const [a, b, k] = [armOf(p[0]), armOf(p[1] as ArmPose), p[2] as number]; return { to: mix(a.to, b.to, k), hand: k < .5 ? a.hand : b.hand, elbow: mix(a.elbow, b.elbow, k) }; };

export type Doing = {
  /** the face; [from, to, k] changes it */ mood?: Mood3 | [Mood3, Mood3, number];
  /** 0 … 1: how far the mouth is open for a word (chat() moves it) */ talk?: number;
  /** what it looks at: a point in the scene units of its own frame (x to its front, z to its right), or [to its right, up] in degrees */ look?: V3 | P2; /** the head leans to a side, degrees */ tilt?: number;
  /** both arms, or each: a gesture's name, a point the hand is at ([front, up, out to its own side]), or [from, to, k] */ arms?: ArmPose; left?: ArmPose; right?: ArmPose;
  /** degrees the body leans to the front */ lean?: number; /** degrees it leans to its right */ sway?: number;
  /** units walked so far: moves the legs, and the arms that have nothing to do */ walk?: number; /** walking like this is running */ run?: boolean;
  /** 0 … 1: down on its heels, or on a seat */ crouch?: number; sit?: number; /** units off the ground, legs tucked */ jump?: number; /** below 1 it is squashed, above 1 stretched */ squash?: number; /** 0 … 1: shivers, or shakes with anger */ shake?: number; /** 0 … 1: drops of sweat; tears */ sweat?: number; tears?: number;
  /** drawn in the hand's own frame: something it holds */ inLeft?: () => void; inRight?: () => void };

/** a mouth that talks: call it with the seconds since the words began and how long they last */
export const chat = (t: number, dur = 1e9) => t < 0 || t > dur ? 0 : clamp(.5 + .55 * Math.sin(t * 21) * Math.cos(t * 6.3 + 1)) * Math.min(1, t * 9, (dur - t) * 9 + .001);

/** two bones from a to b: where the joint is. b is pulled in if it is too far away */
const joint = (a: V3, b0: V3, l1: number, l2: number, pole: V3): [V3, V3] => { let d = sub(b0, a), L = len(d); const most = (l1 + l2) * .995; if (L > most) { d = times(d, most / L); L = most; } const b = add(a, d), u = unit(L > 1e-5 ? d : [0, -1, 0]), x = clamp((l1 * l1 - l2 * l2 + L * L) / (2 * Math.max(L, 1e-5)), -l1, l1), h = Math.sqrt(Math.max(0, l1 * l1 - x * x)); let p = sub(pole, times(u, dot(pole, u))); if (len(p) < 1e-4) p = cross(u, [1, 0, 0]); return [add(add(a, u, x), unit(p), h), b]; };

const HEAD: V3 = [1.02, 1.1, 1.06];
/** a point of the head: degrees to its right, degrees up, how far out (1: on the skin) */
const on = (yaw: number, pitch: number, k = 1): V3 => [HEAD[0] * k * Math.cos(pitch * D) * Math.cos(yaw * D), HEAD[1] * k * Math.sin(pitch * D), HEAD[2] * k * Math.cos(pitch * D) * Math.sin(yaw * D)];
const shade = (hex: string, k: number, to = [70, 20, 16]) => '#' + [1, 3, 5].map((i, j) => Math.round(lerp(parseInt(hex.slice(i, i + 2), 16), to[j], k)).toString(16).padStart(2, '0')).join('');

const headOf = (g: Draw, T: number, w: Who, o: Doing, f: Face, gaze: P2, seed: number) => {
  const tone = w.skin ?? '#e0a884', skin = matte(shade(tone, f.red * .16, [210, 30, 24])), dark = matte(shade(tone, .24)), hc = matte(w.hairColor ?? '#3a2820');
  g.ball([0, 0, 0], HEAD, skin); for (const z of [-1, 1]) { g.ball([-.05, -.05, z * 1.06], [.17, .26, .13], skin); g.ball([.02, -.05, z * 1.14], [.09, .15, .07], dark); }
  // eyes: a white, a pupil that looks at things, and lids that are part of the skin
  const every = 2.6 + 1.5 * rand(1, seed), beat = (T + rand(2, seed) * every) % every, blink = beat < .13 ? Math.sin(beat / .13 * Math.PI) : 0, shut = Math.max(f.lid, blink);
  for (const side of [-1, 1]) { const yaw = 23.5 * side, pitch = 7, R: V3 = [.135, .345 * f.eye, .28 * f.eye]; g.group({ at: on(yaw, pitch, .965), turn: [['z', pitch], ['y', -yaw]] }, () => {
      if (f.lid > .92 || shut > .93) { const up = f.smile > .5 && f.lid > .92 ? 1 : -1; g.tube(Array.from({ length: 9 }, (_, i) => { const a = (i / 8 - .5) * 2; return [.1 - .05 * a * a, up * .14 * (1 - a * a) - .02, a * .25] as V3; }), .042, matte('#2a1a18')); return; }
      g.ball([0, 0, 0], R, { mat: 'plastic', color: '#fffdf8', rough: .25 }); const gy = clamp(gaze[0] / 40, -1, 1) * .12 + (-side) * .012, gp = clamp(gaze[1] / 30, -1, 1) * .13, px = R[0] * Math.sqrt(Math.max(.2, 1 - (gy / R[2]) ** 2 - (gp / R[1]) ** 2)), pr = .15 * f.pupil;
      g.ball([px - .015, gp, gy], [.05, pr * 1.12, pr], { mat: 'plastic', color: '#1b1416', rough: .2 }); g.ball([px + .03, gp + pr * .42, gy - pr * .3], [.016, pr * .3, pr * .28], { mat: 'glow', color: '#ffffff', glow: .5 });
      const lid = (k: number, top: number, tilt: number) => { if (k <= .02) return; g.sheet((u, v) => { const lam = (u - .5) * 184 * D, edge = top * (90 - 176 * k) + tilt * Math.sin(lam) * Math.cos(clamp(90 - 176 * k, -80, 80) * D), phi = lerp(top * 90, edge, v) * D; return [R[0] * 1.13 * Math.cos(phi) * Math.cos(lam), R[1] * 1.07 * Math.sin(phi), R[2] * 1.07 * Math.cos(phi) * Math.sin(lam)]; }, skin, [16, 8]); };
      lid(shut, 1, -side * f.tilt * -.9); lid(f.low * .5, -1, 0); });
    // brows
    const lift = f.brow * .2 + (side > 0 ? f.odd * .2 : -f.odd * .06), P = [-1, -.4, .3, 1].map(k => { const y = yaw + side * k * 13.5, inner = -k; return on(y, pitch + 24 + lift * 36 - inner * f.tilt * .42 + (1 - k * k) * 2.4, 1.05); }); g.tube(P, .085, matte(w.hair === 'none' ? shade(w.hairColor ?? '#3a2820', 0) : w.hairColor ?? '#3a2820')); g.ball(P[0], .085, hc); g.ball(P[3], .085, hc); }
  // nose
  g.ball(on(0, -9, 1.07), [.2, .19, .2], matte(shade(tone, .1, [225, 70, 50])));
  if (f.red > .02) for (const z of [-1, 1]) g.ball(on(38 * z, -20, .955), [.1, .19, .24], { mat: 'matte', color: shade(tone, .35, [235, 70, 60]), opacity: Math.min(.8, f.red) });
  // mouth: two lips that bend with the smile, with the dark inside, teeth and tongue between them
  const talk = o.talk ?? 0, open = clamp(Math.max(f.open * (1 - .55 * Math.min(1, talk * 4)), 0) + talk * .72, 0, 1.05), W = 25 * f.wide * (1 - .18 * talk), base = -31 - open * 3, bend = f.smile * 9;
  const lip = (x: number, k: number, r = 1.012): V3 => { const c = bend * (x * x - .45) + f.odd * 4 * x, half = Math.pow(Math.max(0, 1 - Math.abs(x) ** 2.4), .55); return on(W * x, base + c + half * open * lerp(-17, 7.5 - 4 * Math.max(0, f.smile), k), r); };
  if (open < .05) { g.tube(Array.from({ length: 13 }, (_, i) => lip(i / 6 - 1, 0, 1.01)), .042, matte('#5a2420')); }
  else { g.sheet((u, v) => lip(u * 2 - 1, v), matte('#4a0f16'), [24, 8]); if (open > .3) g.sheet((u, v) => { const x = (u * 2 - 1) * .62, a = lip(x, .03, 1.02), b = lip(x, .36 - .2 * x * x, 1.03); return mix(a, b, v); }, matte('#e8626a'), [14, 4]);
    if (f.teeth > .3) { const gum = f.smile < 0 && open < .4 ? .04 : .66; g.sheet((u, v) => { const x = (u * 2 - 1) * .9; return lip(x, lerp(.985, gum, v), 1.024); }, { mat: 'plastic', color: '#fffaf0', rough: .35 }, [18, 4]); if (gum < .1) for (let i = -3; i <= 3; i++) g.tube([lip(i * .24, .96, 1.028), lip(i * .24, .06, 1.028)], .012, matte('#b9a79a')); if (gum < .1) g.tube(Array.from({ length: 9 }, (_, i) => lip((i / 4 - 1) * .86, .5, 1.03)), .012, matte('#b9a79a')); }
    g.tube([...Array.from({ length: 13 }, (_, i) => lip(i / 6 - 1, 1)), ...Array.from({ length: 11 }, (_, i) => lip(1 - (i + 1) / 6, 0))], .03, dark, true); }
  // hair, beard, glasses, hats
  const h = w.hair ?? 'short', hat = w.hat;
  if (h === 'sides') { for (const z of [-1, 1]) for (let i = 0; i < 5; i++) g.ball(on(z * (88 + i * 16), 2 + 4 * Math.sin(i * 2), 1.02), [.24, .3, .2], hc); }
  else if (h !== 'none') { g.ball([-.17, .17, 0], [HEAD[0] * 1.02, HEAD[1] * 1.0, HEAD[2] * 1.05], hc);
    if (h === 'messy' && !hat) for (let i = 0; i < 15; i++) { const a = rand(i, 40) * 360, p = 36 + rand(i, 41) * 48, q = on(a, p, 1.02), tip = on(a + (rand(i, 42) - .5) * 40, p - 6 + rand(i, 43) * 18, 1.34 + .14 * rand(i, 44)); g.cone(add(q, [-.12, .1, 0]), add(tip, [-.12, .1, 0]), .27, hc); }
    if (h === 'messy') for (const [y, p, y2] of [[-24, 47, -34], [2, 50, -8], [26, 47, 18]]) g.cone(on(y, p + 6, 1), on(y2, p - 9, 1.17), .2, hc);
    if (h === 'curly') for (let i = 0; i < 46; i++) { const a = i * 137.5, p = 14 + 74 * (i / 46), q = on(a, p, 1.1); if (q[0] > .5 && p < 52) continue; g.ball(add(q, [-.14, .1, 0]), .3, hc); }
    if (h === 'bun') g.ball([-.75, 1.05, 0], .44, hc); if (h === 'long') { g.ball([-.42, -.55, 0], [.62, 1.35, 1.04], hc); } }
  if (w.moustache) for (const z of [-1, 1]) { g.ball(on(z * 9.5, -20, 1.07), [.17, .15, .27], hc); g.ball(on(z * 20, -23 + f.smile * 3, 1.06), [.12, .1, .2], hc); }
  if (w.beard) for (let i = 0; i < 26; i++) { const y = -84 + i % 9 * 21, p = -38 - Math.floor(i / 9) * 17; if (Math.abs(y) < 30 && p > -50) continue; g.ball(on(y, p, 1.02), [.24, .24, .26], hc); }
  if (w.glasses) { for (const z of [-1, 1]) g.ring(on(23.5 * z, 6, 1.17), .38, .035, matte('#17181c'), [Math.cos(20 * D), .1, z * Math.sin(20 * D)]); g.rod(on(-6, 9, 1.17), on(6, 9, 1.17), .03, matte('#17181c')); for (const z of [-1, 1]) g.rod(on(44 * z, 8, 1.15), on(92 * z, 6, 1.06), .03, matte('#17181c')); }
  if (w.goggles) { g.group({ at: [-.1, .8, 0], turn: [['z', 20]] }, () => { g.group({ size: [.84, 1, .88] }, () => g.ring([0, 0, 0], .98, .085, matte('#2b2522'))); for (const z of [-1, 1]) { const at: V3 = [.84, .04, z * .32], n: V3 = [1, .14, z * .3]; g.disc(at, .3, .2, 'brass', n); g.disc(add(at, unit(n), .07), .235, .1, { mat: 'plastic', color: '#8fd3ff', rough: .08 }, n); } }); }
  if (hat) { const c = w.hatColor, tip: Frame = { at: [-.1, .5, 0], turn: [['z', 9]] };
    g.group(tip, () => { if (hat === 'straw') { const s: Look = { mat: 'matte', color: c ?? '#e8c46a' }; g.turned([[0, 1.0], [.5, .97], [.8, .82], [.93, .4], [.98, .1], [1.5, -.02], [1.82, .06], [1.8, -.02], [1.45, -.1], [.9, 0]], s); g.ring([0, .2, 0], .98, .09, matte('#a03a2a')); for (const q of [1.2, 1.42, 1.64]) g.ring([0, .035 + (q - 1.2) * .06, 0], q, .018, matte('#c79f48')); }
      if (hat === 'hard') { const s: Look = { mat: 'plastic', color: c ?? '#ffd84a' }; g.turned([[0, .92], [.45, .86], [.85, .58], [1.06, .1], [1.1, -.06], [1.06, -.08]], s); g.ball([.62, -.02, 0], [.82, .07, .86], s); g.tube([[-.98, .25, 0], [-.6, .82, 0], [0, 1.0, 0], [.6, .82, 0], [.98, .25, 0]], .1, s); }
      if (hat === 'cap') { const s = matte(c ?? '#ff3b22'); g.turned([[0, .82], [.5, .76], [.88, .5], [1.08, .02], [1.08, -.06]], s); g.ball([1.05, -.03, 0], [.78, .07, .7], s); g.ball([0, .83, 0], .09, s); }
      if (hat === 'top') { const s: Look = { mat: 'plastic', color: c ?? '#17181c', rough: .5 }; g.disc([0, .12, 0], 1.5, .1, s); g.turned([[0, 1.75], [.86, 1.74], [.9, 1.68], [.82, .15]], s); g.ring([0, .3, 0], .86, .1, matte('#b3202a')); }
      if (hat === 'crown') { const n = 7; g.group({ at: [0, .3, 0] }, () => { g.sheet((u, v) => { const a = u * 2 * Math.PI, z = Math.abs((u * n) % 1 - .5) * 2, y = v * (.34 + .5 * z), r = .9 + .1 * v; return [r * Math.cos(a), y, r * Math.sin(a)]; }, 'gold', [n * 10, 6]); g.ring([0, 0, 0], .91, .07, 'gold'); for (let i = 0; i < n; i++) { const a = i / n * 2 * Math.PI; g.ball([Math.cos(a), .87, Math.sin(a)], .085, i % 2 ? 'plastic red' : 'plastic blue'); } }); }
      if (hat === 'flat') { const s = matte(c ?? '#7d6a4f'); g.ball([-.02, .22, 0], [1.2, .5, 1.17], s); g.ball([.92, .06, 0], [.62, .1, .74], matte(shade(c ?? '#7d6a4f', .25, [20, 14, 10]))); g.ball([.1, .7, 0], .1, s); }
      if (hat === 'captain') { g.turned([[0, .74], [.9, .72], [1.24, .5], [1.2, .38], [1.02, .3], [1.02, -.04]], matte(c ?? '#f4f1ea')); g.ring([0, .1, 0], 1.0, .13, matte('#17181c')); g.ball([.86, -.04, 0], [.6, .06, .72], { mat: 'plastic', color: '#17181c', rough: .2 }); g.disc([1.08, .3, 0], .17, .08, 'gold', [1, .15, 0]); } }); }
  if (o.sweat) for (let i = 0; i < 3; i++) { const q = (T * 1.1 + i * .37) % 1; g.group({ at: add(on([58, -64, 74][i], 34 - 40 * q, 1.06), [0, 0, 0]) }, () => g.ball([0, 0, 0], [.06, .13, .07], { mat: 'glass', color: '#9fdcff', opacity: .85 * o.sweat! * Math.sin(q * Math.PI) })); }
  if (o.tears) for (const z of [-1, 1]) for (let i = 0; i < 2; i++) { const q = (T * 1.2 + i * .5) % 1; g.ball(on(28 * z + 3 * z * q, -8 - 34 * q, 1.03), [.07, .14, .085], { mat: 'glass', color: '#8fd3ff', opacity: .9 * o.tears * Math.min(1, 5 * (1 - q)) }); } };

/** a person: T is s.T, f where it stands, facing +x, w who it is, o what it is doing */
export const human = (g: Draw, T: number, f: Frame, w: Who = CAST.inventor, o: Doing = {}) => { const seed = w.seed ?? 1, b = w.build ?? .3, m = o.mood ?? 'calm';
  const pick = (n: Mood3) => { const x = MOODS[n]; if (!x) throw new Error(`human: there is no mood "${n}". Moods: ${Object.keys(MOODS).join(', ')}`); return x; }, fc = typeof m === 'string' ? pick(m) : blendFace(pick(m[0]), pick(m[1]), clamp(m[2]));
  const laughs = typeof m === 'string' ? +(m === 'laugh') : (m[0] === 'laugh' ? 1 - m[2] : 0) + (m[1] === 'laugh' ? m[2] : 0), ha = laughs * Math.abs(Math.sin(T * 13 + seed)), sh = (o.shake ?? 0) * .05;
  const sit = o.sit ?? 0, cr = o.crouch ?? 0, step = o.walk === undefined ? null : o.walk / (o.run ? 1.15 : .8), stride = o.run ? 1.05 : .62, hop = step === null ? 0 : Math.abs(Math.sin(step)) * (o.run ? .28 : .1), jump = o.jump ?? 0, size = w.tall ?? 1, sq = o.squash ?? 1, breath = Math.sin(T * 2.1 + seed) * .012;
  const hip: V3 = [-.45 * cr, 2.02 - .62 * cr - .1 * sit + hop - (step === null ? 0 : .06), 0], HT = add(hip, [0, 0, 0]);
  g.group(f, () => g.group({ at: [noise(seed + 60, T * 14) * sh, jump, noise(seed + 61, T * 14) * sh], size: [size / Math.sqrt(sq), size * sq, size / Math.sqrt(sq)] }, () => {
    const top = w.top ?? '#ff8420', over = w.over, oc = w.overColor ?? '#2f63d8', bottom = over === 'overalls' ? oc : w.bottom ?? '#33406b', shoes = w.shoes ?? '#33261c', cloth = over === 'suit' || over === 'coat' ? oc : top;
    // legs
    for (const z of [-1, 1]) { const ph = step === null ? 0 : step + (z > 0 ? Math.PI : 0), from = add(HT, [0, .02, z * (.36 + .06 * b)]); let foot: V3 = step === null ? [.02 + .1 * cr, .22, z * (.44 + .1 * b)] : [Math.cos(ph) * stride, .22 + Math.max(0, -Math.sin(ph)) * (o.run ? .75 : .34), z * .36];
      if (sit) foot = mix(foot, [1.12, .22, z * .5], sit); if (jump > 0) foot = add(foot, [-.25 * Math.min(1, jump), .3 * Math.min(1, jump) * (z > 0 ? 1.3 : .8), 0]); const [knee, ankle] = joint(from, foot, .95, .9, [1, .2, z * .18]); g.pill(from, knee, .32 + .05 * b, matte(bottom)); g.pill(knee, ankle, .27, matte(bottom));
      const pitch = step === null ? 0 : Math.max(0, -Math.sin(ph)) * -28; g.group({ at: ankle, turn: [['z', pitch]] }, () => { g.ball([.17, -.06, 0], [.47, .2, .27], matte(shoes)); g.ball([.17, -.17, 0], [.5, .055, .3], matte(shade(shoes, .4, [20, 14, 12]))); }); }
    // body
    const back = laughs * (-7 + 5 * ha), lean = (o.lean ?? 0) + back + (step !== null ? (o.run ? 12 : 3) : 0) + 14 * cr;
    g.group({ at: add(hip, [0, ha * .07, 0]), turn: [['z', -lean], ['x', o.sway ?? 0]] }, () => { const Y = (y: number) => y - 2.02, r = (q: number) => q * (1 + breath);
      const prof: P2[] = [[0, Y(1.68)], [.46 + .14 * b, Y(1.72)], [.62 + .24 * b, Y(2.02)], [r(.68 + .36 * b), Y(2.5)], [r(.7 + .24 * b), Y(2.95)], [r(.68 + .1 * b), Y(3.35)], [.52 + .04 * b, Y(3.72)], [.3, Y(3.92)], [0, Y(3.95)]];
      const smoothP = (P: P2[]): P2[] => { const n = 5, out: P2[] = []; for (let i = 0; i < P.length - 1; i++) { const p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(P.length - 1, i + 2)]; for (let j = 0; j < n; j++) { const t = j / n, h = (a: number, c: number, d: number, e: number) => .5 * (2 * c + (d - a) * t + (2 * a - 5 * c + 4 * d - e) * t * t + (3 * c - a - 3 * d + e) * t ** 3); out.push([Math.max(0, h(p0[0], p1[0], p2[0], p3[0])), h(p0[1], p1[1], p2[1], p3[1])]); } } out.push(P[P.length - 1]); return out; };
      const P = smoothP(prof), wide = (y: number) => { for (let i = 1; i < P.length; i++) if (P[i][1] >= y) return lerp(P[i - 1][0], P[i][0], (y - P[i - 1][1]) / (P[i][1] - P[i - 1][1] || 1)); return 0; }, deep = .86, skinOf = (a: number, y: number, out = 1.02): V3 => [deep * wide(y) * out * Math.cos(a * D), y, wide(y) * out * Math.sin(a * D)];
      const patch = (a0: (v: number) => number, a1: (v: number) => number, y0: number, y1: number, look: Look, out = 1.03) => g.sheet((u, v) => skinOf(lerp(a0(v), a1(v), u), lerp(y0, y1, v), out), look, [20, 14]);
      const waist = Y(2.2); g.group({ size: [deep, 1, 1] }, () => { g.turned(P.filter(p => p[1] >= waist - .06), matte(cloth)); g.turned([[0, P[0][1]], ...P.filter(p => p[1] <= waist + .06)].map(p => [p[0] * 1.015, p[1]] as P2), matte(bottom)); });
      if (!over || over === 'suit') g.group({ size: [deep, 1, 1] }, () => g.ring([0, waist, 0], wide(waist) * 1.0, .07, matte('#2b1d14')));
      if (over === 'overalls') { patch(() => -44, () => 44, waist - .12, Y(3.22), matte(oc)); g.group({ size: [deep, 1, 1] }, () => g.sheet((u, v) => { const y = lerp(waist - .12, Y(2.5), v), a = u * 2 * Math.PI; return [wide(y) * 1.03 * Math.cos(a), y, wide(y) * 1.03 * Math.sin(a)]; }, matte(oc), [40, 6])); for (const z of [-1, 1]) { g.tube([skinOf(34 * z, Y(3.14), 1.05), skinOf(40 * z, Y(3.45), 1.07), add(skinOf(60 * z, Y(3.72), 1.12), [0, .05, 0]), add(skinOf(120 * z, Y(3.72), 1.12), [0, .05, 0]), skinOf(150 * z, Y(3.3), 1.06), skinOf(160 * z, Y(2.5), 1.05)], .085, matte(oc)); g.disc(skinOf(34 * z, Y(3.12), 1.09), .1, .06, 'brass', [1, 0, .5 * z]); } patch(() => -19, () => 19, Y(2.62), Y(2.98), matte(shade(oc, .22, [10, 16, 40])), 1.05); }
      if (over === 'suit' || over === 'coat') { patch(v => -5 - 21 * v, v => 5 + 21 * v, Y(2.62), Y(3.86), matte(top), 1.035); for (const z of [-1, 1]) patch(v => z * (5 + 21 * v), v => z * (15 + 27 * v), Y(2.62), Y(3.8), matte(shade(oc, .18, [0, 0, 0])), 1.06); if (over === 'suit') { g.ball(skinOf(0, Y(3.68), 1.12), [.09, .11, .13], matte('#c8322c')); g.tube([skinOf(0, Y(3.6), 1.1), skinOf(0, Y(3.2), 1.08), skinOf(0, Y(2.85), 1.07)], .1, matte('#c8322c')); } for (const y of [2.5, 2.25]) g.disc(skinOf(0, Y(y), 1.03), .06, .05, over === 'suit' ? 'brass' : matte('#8b90a0'), [1, 0, 0]); }
      if (over === 'coat') g.group({ size: [deep, 1, 1] }, () => g.sheet((u, v) => { const a = lerp(9, 351, u) * D, q = lerp(wide(waist) * 1.05, wide(waist) * 1.05 + .2, v); return [q * Math.cos(a), lerp(waist + .1, Y(1.05), v), q * Math.sin(a)]; }, matte(oc), [48, 6]));
      if (over === 'apron') { patch(v => lerp(-58, -30, v), v => lerp(58, 30, v), Y(1.98), Y(3.3), matte(oc), 1.05); for (const z of [-1, 1]) g.tube([skinOf(28 * z, Y(3.26), 1.07), skinOf(42 * z, Y(3.6), 1.1), add(skinOf(80 * z, Y(3.78), 1.1), [0, .05, 0])], .06, matte(oc)); }
      // arms
      const hand = (z: number, pose: ArmPose, held?: () => void) => { const q = armOf(pose), sway = step !== null && pose === 'down' ? Math.cos(step + (z > 0 ? 0 : Math.PI)) * (o.run ? .95 : .5) : 0, S: V3 = [0, Y(3.5), z * (.7 + .1 * b)], shakes = laughs * .05 * Math.sin(T * 26);
        const goal: V3 = [q.to[0] + (q.to[0] > .6 ? .3 * b * Number(q.to[1] < 3.3) : 0) + sway, Y(q.to[1]) + shakes + Math.abs(sway) * .28, z * (q.to[2] + (q.to[2] > .6 ? .2 * b : 0))], [elbow, wrist] = joint(S, goal, .92, .86, [q.elbow[0] - (sway ? .6 : 0), q.elbow[1], q.elbow[2] * z]);
        const bare = w.rolled && !over?.match(/suit|coat/), sk = matte(w.skin ?? '#e0a884'); g.ball(S, .285, matte(cloth)); g.pill(S, elbow, .225, matte(cloth)); g.pill(elbow, wrist, bare ? .17 : .205, bare ? sk : matte(cloth)); if (bare) g.ball(elbow, .235, matte(cloth));
        const d = unit(sub(wrist, elbow)); let side = cross(d, [0, 1, 0]); if (len(side) < .2) side = cross(d, [1, 0, 0]); side = unit(side); const up = unit(cross(side, d)), at = (x: number, y: number, k: number): V3 => add(add(add(wrist, d, x), up, y), side, k), palm = at(.2, 0, 0);
        if (!bare) g.ring(add(wrist, d, .02), .19, .06, matte(over === 'suit' ? top : shade(cloth, .15, [0, 0, 0])), d); g.ball(palm, .235, sk);
        if (q.hand === 'open') for (const k of [-.15, -.05, .05, .15]) g.pill(at(.3, .03, k), at(.52 - Math.abs(k) * .5, .05, k * 1.35), .065, sk); else for (const k of [-.14, -.045, .05, .14]) { if (q.hand === 'point' && k < -.1) continue; g.ball(at(.33, -.05, k), .085, sk); } if (q.hand === 'point') { const p = z > 0 ? -.1 : .1; g.pill(at(.3, .06, p), at(.68, .1, p), .072, sk); }
        g.pill(at(.14, .14, -.16 * z), at(.32, .24, -.13 * z), .07, sk);
        if (held) g.group({ at: at(.3, 0, 0) }, held); };
      const lazy: ArmPose = laughs > .5 && !o.arms ? 'belly' : 'down'; hand(-1, o.left ?? o.arms ?? lazy, o.inLeft); hand(1, o.right ?? o.arms ?? lazy, o.inRight);
      // head: the neck turns part of the way, the eyes do the rest
      g.rod([0, Y(3.8), 0], [.03, Y(4.15), 0], .26, matte(w.skin ?? '#e0a884')); const L = o.look ?? [0, 0], HC: V3 = [.08, 4.92, 0]; let yaw = L[0], pitch = L[1]; if (L.length === 3) { const d = sub(times(L as V3, 1 / size), HC); yaw = Math.atan2(d[2], d[0]) / D; pitch = Math.atan2(d[1], Math.hypot(d[0], d[2])) / D; }
      yaw += noise(seed + 70, T * .7) * 3; pitch += noise(seed + 71, T * .8) * 2; const hy = clamp(yaw * .72, -78, 78), hp = clamp(pitch * .62, -28, 34) + laughs * (11 - 9 * ha) + lean * .55; g.group({ at: add(sub(HC, [0, 2.02, 0]), [0, (o.talk ?? 0) * .02, 0]), turn: [['x', (o.tilt ?? 0) + noise(seed + 72, T * .6) * 2], ['z', hp], ['y', -hy]] }, () => headOf(g, T, w, o, fc, [yaw - hy, pitch - hp + lean * .55], seed)); }); })); };

/** the way a person has to be turned to face from a to b: { at: a, turn: facing(a, b) } */
export const facing = (a: V3, b: V3): [['y', number]] => [['y', -Math.atan2(b[2] - a[2], b[0] - a[0]) / D]];
