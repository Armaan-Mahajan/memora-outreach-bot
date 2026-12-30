// The scene kit without a graphics card: maths, cameras, the reel's clock, labels.
// Run: cd reels/remotion && node --test tools/test_scene.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'fs';
import { frame, apply, mul, rot, rand, noise, glide, V0 } from '../src/scene/math.ts';
import { orbit, rail, blend, drift, project, sweep, camOf } from '../src/scene/cam.ts';
import { shotAt, moment } from '../src/scene/clock.ts';
import { labelsAt } from '../src/scene/flat.ts';

const near = (a, b, tol, msg = '') => b.forEach((v, i) => assert.ok(Math.abs(a[i] - v) <= tol, `${msg}: ${a} is not ${b}`));
const at = k => ({ k });

// a made-up reel: two lines, three shots
const W = (w, s, e) => ({ w, s, e });
const R = {
  slug: 'r1-test', kind: 'line', dur: 12, bpm: 120, end_card: 10,
  lines: [
    { id: 'hook', at: 0.5, dur: 2, words: [W('Twist', 0.5, 0.8), W('the', 0.8, 0.9), W('straight', 0.9, 1.4), W('sticks.', 1.4, 2.0)] },
    { id: 'why', at: 4, dur: 3, words: [W('Now', 4, 4.2), W('twist', 4.4, 4.9), W('it', 4.9, 5), W('again,', 5, 5.4), W("it's", 5.4, 5.6), W('curved.', 5.6, 6.2)] }],
  shots: [{ id: 'a', place: 'desk', at: 0, end: 4 }, { id: 'b', place: 'bay', at: 4, end: 10 }, { id: 'c', place: 'bay', at: 10, end: 12 }],
};

test('a camera with size 5 shows 5 units as the 960 px picture area, centred on the look point', () => {
  const c = orbit({ look: [1, 3, -2], size: 5, az: 30, el: 0 })(at(0));
  near(project([1, 3, -2], c), [540, 960], 1e-6);
  const top = project([1, 5.5, -2], c), low = project([1, 0.5, -2], c);
  near(top, [540, 480], 1e-6); near(low, [540, 1440], 1e-6);
});

test('size holds whatever the lens is', () => {
  for (const fov of [14, 34, 60]) near(project([0, 2, 0], orbit({ look: [0, 0, 0], size: 4, az: 80, el: 0, fov })(at(0.3))), [540, 480], 1e-6, `fov ${fov}`);
});

test('orbit goes from the first number to the second, and is still moving when the shot ends', () => {
  const cam = orbit({ look: [0, 0, 0], size: 6, az: [0, 90], el: 0 });
  near(cam(at(0)).pos.map(v => Math.sign(Math.round(v * 1e6))), [1, 0, 0], 0);
  near(cam(at(1)).pos.map(v => Math.sign(Math.round(v * 1e6))), [0, 0, 1], 0);
  const step = k => Math.hypot(...cam(at(k + 0.01)).pos.map((v, i) => v - cam(at(k)).pos[i]));
  assert.ok(step(0.98) > step(0) * 0.2, 'the camera stops before the cut');
});

test('looking straight down does not flip the picture', () => {
  const c = orbit({ look: [0, 0, 0], size: 6, az: 90, el: 90 })(at(0));
  near(project([0, 0, 0], c), [540, 960], 1e-6);
  const p = project([1, 0, 0], c); assert.ok(Number.isFinite(p[0]) && Math.hypot(p[0] - 540, p[1] - 960) > 100);
});

test('roll turns the picture about the look point', () => {
  const c = orbit({ look: [0, 0, 0], size: 4, az: 90, el: 0, roll: 90 })(at(0));
  const p = project([0, 2, 0], c);
  assert.ok(Math.abs(p[1] - 960) < 1e-6 && Math.abs(Math.abs(p[0] - 540) - 480) < 1e-6, `${p}`);
});

test('rail and blend end where they should', () => {
  const a = { pos: [5, 1, 0], look: [0, 1, 0], fov: 30 }, b = { pos: [0, 9, 0.1], look: [0, 2, 0], fov: 50 };
  near(rail({ from: a, to: b })(at(0)).pos, a.pos, 1e-9); near(rail({ from: a, to: b })(at(1)).pos, b.pos, 1e-9);
  near(blend(a, b, 0).pos, a.pos, 1e-6); near(blend(a, b, 1).pos, b.pos, 1e-6);
  const m = blend(a, { ...a, pos: [-5, 1, 0.001] }, 0.5);   // half way round keeps its distance: it never flies through the subject
  assert.ok(Math.abs(Math.hypot(m.pos[0], m.pos[2]) - 5) < 0.05, `${m.pos}`);
});

test('a point behind the camera has no depth to draw at', () => {
  const c = orbit({ look: [0, 0, 0], size: 4, az: 0, el: 0 })(at(0));
  assert.ok(project([100, 0, 0], c)[2] < 0);
});

test('drift moves the camera a little, always', () => {
  const c = orbit({ look: [0, 3, 0], size: 6, az: 20, el: 10 })(at(0));
  const still = () => c, live = T => drift(c, T);
  assert.equal(sweep(still, 3), 0);
  for (const T of [0, 1.3, 7.7, 20]) {
    const v = sweep(live, T); assert.ok(v > 0.02 && v < 2, `${v} px a frame at ${T}`);
    near(project([0, 3, 0], live(T)), [540, 960], 22, 'drift keeps the subject in place');
  }
});

test('sweep tells a slow move from a whip', () => {
  const o = orbit({ look: [0, 0, 0], size: 6, az: [0, 20], el: 5 }), w = orbit({ look: [0, 0, 0], size: 6, az: [0, 160], el: 5 });
  assert.ok(sweep(T => o(at(T / 3)), 0.5) < 14); assert.ok(sweep(T => w(at(T / 0.8)), 0.1) > 30);
});

test('groups: size, then turns, then place; groups inside groups', () => {
  const f = frame({ at: [10, 0, 0], turn: [['y', 90]], size: 2 });
  near(apply(f, [1, 0, 0]), [10, 0, -2], 1e-9);
  near(apply(mul(frame({ at: [0, 1, 0] }), f), [1, 0, 0]), [10, 1, -2], 1e-9);
  near(rot([1, 0, 0], 'z', 90), [0, 1, 0], 1e-9); near(rot([1, 0, 0], [0, 0, 5], 90), [0, 1, 0], 1e-9);
  near(apply(frame({ size: [1, 3, 1] }), [1, 1, 1]), [1, 3, 1], 1e-9); near(apply(frame({}), [1, 2, 3]), [1, 2, 3], 0);
  assert.deepEqual(V0, [0, 0, 0]);
});

test('one turn needs no list round it, as the guide writes it', () => { assert.deepEqual(frame({ turn: ['y', 30] }), frame({ turn: [['y', 30]] })); assert.notDeepEqual(frame({ turn: ['y', 30] }), frame({})); });

test('rand and noise give the same number every time', () => {
  assert.equal(rand(7), rand(7)); assert.notEqual(rand(7), rand(8)); assert.notEqual(rand(7, 1), rand(7, 2));
  const xs = Array.from({ length: 2000 }, (_, i) => rand(i)); const mean = xs.reduce((a, b) => a + b) / xs.length;
  assert.ok(Math.min(...xs) >= 0 && Math.max(...xs) < 1 && Math.abs(mean - 0.5) < 0.03, `mean ${mean}`);
  assert.equal(noise(3, 1.25), noise(3, 1.25));
  for (let t = 0; t < 40; t += 0.1) { assert.ok(Math.abs(noise(3, t)) <= 1); assert.ok(Math.abs(noise(3, t + 1 / 30) - noise(3, t)) < 0.12, 'noise is smooth'); }
  assert.equal(glide(0), 0); assert.equal(glide(1), 1);
});

test('shotAt: the new shot starts on its own frame', () => {
  assert.equal(shotAt(R, 0).id, 'a'); assert.equal(shotAt(R, 3.999).id, 'a'); assert.equal(shotAt(R, 4).id, 'b');
  assert.equal(shotAt(R, 3.99999999).id, 'b');            // the frame at 4 s, a rounding error early
  assert.equal(shotAt(R, 11.9).id, 'c'); assert.equal(shotAt(R, 99).id, 'c');
});

test('moment: time in the shot, share of it, beats', () => {
  const s = moment(R, 5.5);
  assert.equal(s.T, 5.5); assert.ok(Math.abs(s.t - 1.5) < 1e-9); assert.ok(Math.abs(s.k - 0.25) < 1e-9); assert.equal(s.dur, 6); assert.ok(Math.abs(s.beat - 11) < 1e-9);
});

test('said: 0 as the word starts, negative before; the word said in this shot first', () => {
  assert.ok(Math.abs(moment(R, 0.5).said('twist')) < 1e-9);
  assert.ok(Math.abs(moment(R, 0.1).said('twist') + 0.4) < 1e-9);
  assert.ok(Math.abs(moment(R, 4.4).said('twist')) < 1e-9, 'shot b hears its own "twist"');
  assert.ok(Math.abs(moment(R, 4.4).said('TWIST', 1)) < 1e-9);
  assert.ok(Math.abs(moment(R, 5.4).said('its')) < 1e-9, 'punctuation and case do not matter');
  assert.ok(moment(R, 11).said('curved') > 0);             // said before this shot: still found
});

test('said: a word nobody says is named, with the words there are', () => {
  assert.throws(() => moment(R, 1).said('bends'), /"bends".*shot "a".*twist, the, straight, sticks/s);
  assert.throws(() => moment(R, 1).said('twist', 2), /"twist".*2/s);
});

test('line and on', () => {
  assert.ok(Math.abs(moment(R, 5).line('why') - 1) < 1e-9);
  assert.throws(() => moment(R, 5).line('nope'), /"nope".*hook, why/s);
  assert.equal(moment(R, 4.39).on('twist', 0.5), 0); assert.equal(moment(R, 4.9).on('twist', 0.5), 1);
  const m = moment(R, 4.65).on('twist', 0.5); assert.ok(m > 0 && m < 1);
  assert.ok(Math.abs(moment(R, 4.65).on('twist', 0.5, k => k) - 0.5) < 1e-9);
});

const scene = {
  a: { cam: orbit({ look: [0, 0, 0], size: 6, az: 90, el: 0 }), hand: 0, draw: (g, s) => {
    g.ball([0, 0, 0], 1, 'steel'); g.beam([0, 0, 0], [1, 1, 1], 0.1, 'amber');
    g.group({ at: [1, 0, 0] }, () => g.group({ at: [0, 1, 0], size: 2 }, () => g.label('tip', [0, 0.5, 0], { k: s.on('twist') })));
    g.dim([-1, -2, 0], [1, -2, 0], '2 m');
    g.trace([[0, 0, 0], [1, 0, 0], [2, 0, 0]], { k: 0.5 });
    g.label('behind you', [0, 0, 500]); } },
  b: { cam: orbit({ look: [0, 0, 0], size: 6 }), draw: () => {} }, c: { cam: orbit({ look: [0, 0, 0], size: 6 }), draw: () => {} },
};

test('labels land where their 3D point does, through groups; nothing for a point behind the camera', () => {
  const marks = labelsAt(scene, R, 1.5); const c = camOf(scene.a, moment(R, 1.5));
  assert.deepEqual(marks.map(m => m.kind), ['label', 'dim', 'trace']);
  near(marks[0].at, project([1, 2, 0], c).slice(0, 2), 1e-6); assert.equal(marks[0].text, 'tip'); assert.equal(marks[0].k, 1);
  near(marks[1].a, project([-1, -2, 0], c).slice(0, 2), 1e-6); near(marks[1].b, project([1, -2, 0], c).slice(0, 2), 1e-6);
  assert.equal(marks[2].pts.length, 2, 'half of the path, cut at its middle'); near(marks[2].pts[1], project([1, 0, 0], c).slice(0, 2), 1e-6);
});

test('a label that has not appeared yet is not drawn', () => {
  assert.deepEqual(labelsAt(scene, R, 0.2).map(m => m.kind), ['dim', 'trace']);
});

test('a shot missing from the scene file is named', () => {
  assert.throws(() => labelsAt({ a: scene.a }, R, 5), /shot "b".*scene\.ts/s);
});

test('looks: a material, a colour, both, or the long form', async () => {
  const { skin, color, COLORS, MATS } = await import('../src/scene/look.ts');
  assert.deepEqual(skin('steel'), { mat: 'steel', color: MATS.steel.color, opacity: 1, glow: 0, rough: MATS.steel.rough });
  assert.equal(skin('red').mat, 'plastic'); assert.equal(skin('red').color, COLORS.red); assert.equal(skin('wood #123456').color, '#123456');
  assert.equal(skin({ mat: 'glass' }).opacity, MATS.glass.opacity); assert.equal(skin({ mat: 'glass', opacity: 0.9 }).opacity, 0.9); assert.equal(skin(undefined, 'matte').mat, 'matte');
  assert.throws(() => skin('steal'), /"steal".*steel|"steal".*colour/s); assert.throws(() => skin({ mat: 'cheese' }), /"cheese".*wood/s); assert.throws(() => color('constructor'), /constructor/);
});

test('dry run: every shape, material, place and ready-made thing of the smoke scene is accepted, and prints change only with the picture', async () => {
  const { load, dry } = await import('./scene.mjs'); const { scene, R, kit } = await load(new URL('./smoke/', import.meta.url).pathname);
  const a = R.shots.map(s => dry(kit, scene, R, s.id, 6)); assert.equal(a.length, 22); assert.ok(a.every(x => x.frames === 30 && x.most > 0));
  assert.equal(new Set(a.map(x => x.print)).size, 22);
  assert.deepEqual(R.shots.map(s => dry(kit, scene, R, s.id, 6).print), a.map(x => x.print));
  const other = { ...scene, field: { ...scene.field, draw: (g, s) => { scene.field.draw(g, s); g.ball([0, 9, 0], 0.1, 'red'); } } };
  assert.notEqual(dry(kit, other, R, 'field', 6).print, a[4].print); assert.equal(dry(kit, other, R, 'hall', 6).print, a[8].print);
});
test('dry run: says which shot, when, and what to use instead', async () => {
  const { load, dry } = await import('./scene.mjs'); const { scene, R, kit } = await load(new URL('./smoke/', import.meta.url).pathname), bad = draw => () => dry(kit, { ...scene, lab: { ...scene.lab, draw } }, R, 'lab');
  assert.throws(bad(g => g.sphere([0, 0, 0], 1)), /shot "lab" at 1\.00 s.*g\.sphere does not exist.*ball/s);
  assert.throws(bad(g => g.ball([0, 0, 0], 1, 'plastik red')), /"plastik"/); assert.throws(bad(g => g.box([0, NaN, 0], [1, 1, 1])), /g\.box.*NaN/);
  assert.throws(bad(g => g.planet('pluto', [0, 0, 0], 1)), /pluto.*saturn/s); assert.throws(bad((g, s) => g.ball([s.said('apple'), 0, 0], 1)), /nobody says "apple"/);
  assert.throws(bad(g => g.beam([0, 0, 0], [1, 1, 1], 0.1, 'purpel')), /purpel/); assert.throws(() => dry(kit, scene, { ...R, shots: [{ id: 'x', place: 'lab', at: 0, end: 1 }] }, 'x'), /not in scene\.ts/);
});

test('a dry run says how much of a shot is where nothing covers it: between the captions and the mark', async () => {
  const { load, dry } = await import('./scene.mjs'), { kit } = await load(new URL('./smoke/', import.meta.url).pathname);
  const R = { slug: 'x', kind: 'line', dur: 1, bpm: 120, end_card: 1, lines: [], shots: [{ id: 'a', place: 'desk', at: 0, end: 1 }] }, cam = () => ({ pos: [0, 0, 10], look: [0, 0, 0], fov: 34 });
  const inside = draw => dry(kit, { a: { cam, draw, hand: 0 } }, R, 'a').inside;
  assert.ok(inside(g => g.ball([0, 0, 0], .5)) > .99, 'in the middle');
  assert.ok(inside(g => { g.ball([0, 2.4, 0], .2); g.box([0, 2.6, 0], [.2, .2, .2]); }) < .01, 'behind the captions');
  assert.ok(inside(g => g.rod([0, -2.2, 0], [0, -2.6, 0], .1)) < .01, 'behind the mark');
  const round = draw => dry(kit, { a: { cam, draw, hand: 0 } }, { ...R, kind: 'story', loop: true }, 'a').inside;
  assert.ok(round(g => g.ball([0, 2.2, 0], .1)) > .99, 'a story has nothing at the top');
  assert.ok(round(g => g.ball([0, -1.4, 0], .1)) < .01 && inside(g => g.ball([0, -1.4, 0], .1)) > .99, 'and its captions low down');
  assert.ok(inside(g => g.ball([4, 0, 0], .5)) < .01, 'beside the picture'); assert.ok(inside(g => g.ball([0, 0, 30], .5)) < .01, 'behind the camera');
  const half = inside(g => { g.ball([0, 0, 0], .3); g.group({ at: [0, 2.5, 0] }, () => g.group({ size: .5 }, () => g.ball([0, .1, 0], .3))); }); assert.ok(half > .45 && half < .55, `groups move what is in them: ${half}`);
  assert.equal(inside(g => g.glow([0, 0, 0], 3)), null, 'nothing but light: nothing to judge');
  // a close-up runs off the screen on every side: what counts is the part that can be seen
  const close = inside(g => { for (let i = -6; i <= 6; i++) { g.rod([i, -9, 0], [i, 9, 0], .1); g.ring([0, i, 0], 6, .1); } }); assert.ok(close > .45, `a close-up: ${close}`);
  assert.ok(inside(g => { g.rod([0, -9, 0], [0, 9, 0], .1); }) > .45, 'a stick through the whole picture'); assert.ok(inside(g => { for (let i = 0; i < 30; i++) g.ball([9 + i, 0, 0], .2); g.ball([0, 0, 0], .1); }) < .1, 'one crumb in view and all the rest outside');
});

test('the drawing keeps off the ports the app is recorded on: Remotion would take the first free one from 3000', async () => {
  const { PORT } = await import('./scene.mjs'); assert.ok(PORT > 3100 && PORT < 10000, `${PORT}`);
  for (const f of ['draw.mjs', 'words.mjs']) { const s = fs.readFileSync(new URL(f, import.meta.url), 'utf8'); assert.match(s, /\bbase = \{[^;]*\bport: PORT\b/, f); for (const call of ['selectComposition', 'renderFrames', 'renderMedia', 'renderStill']) for (const m of s.matchAll(new RegExp(`${call}\\(\\{([^;]*?)\\}\\)`, 'g'))) assert.match(m[1], /\.\.\.base/, `${f}: ${call}`); }
});

test('people: every face, gesture and person of the cast can be drawn, and each looks different', async () => {
  const { load, dry } = await import('./scene.mjs'); const { R, kit } = await load(new URL('./smoke/', import.meta.url).pathname);
  const P = await import('../src/scene/people.ts'), id = R.shots[0].id, cam = orbit({ look: [0, 3, 0], size: 7, az: 60, el: 3 });
  const print = (who, doing) => dry(kit, { [id]: { cam, draw: (g, s) => P.human(g, s.T, {}, who, doing) } }, R, id, 30).print, plain = { skin: '#c98d62', seed: 3 };
  const differ = (what, a) => assert.equal(new Set(a).size, a.length, `two ${what} look the same`);
  differ('moods', Object.keys(P.MOODS).map(mood => print(P.HERO, { mood }))); differ('gestures', Object.keys(P.GESTURES).map(x => print(P.HERO, { arms: x }))); differ('cast', [P.HERO, ...Object.values(P.CAST)].map(w => print(w, {})));
  for (const [k, all] of Object.entries(P.WARDROBE)) differ(k, [undefined, ...all].filter((x, i) => i || !['hair', 'face'].includes(k)).map(x => print({ ...plain, [k]: x }, {})));
  differ('seeds', [1, 2, 3, 4].map(seed => print({ ...plain, seed }, {})));
  assert.notEqual(print(P.HERO, { talk: 1 }), print(P.HERO, { talk: 0 }), 'the mouth moves when somebody talks');
  assert.throws(() => print({ ...plain, hair: 'mohawk' }, {}), /no hair "mohawk".*messy/); assert.throws(() => print({ ...plain, hat: 'wig' }, {}), /no hat "wig"/); assert.throws(() => print(P.HERO, { mood: 'bored' }), /no mood "bored"/);
});

test('people: the main character always has the lantern: in a free hand, or on the belt', async () => {
  const P = await import('../src/scene/people.ts'); assert.equal(P.lanternAt('down', 'down'), 'right'); assert.equal(P.lanternAt('down', 'point'), 'left'); assert.equal(P.lanternAt('belly', 'belly'), 'belt'); assert.equal(P.lanternAt([1, 3, 1], 'cheer'), 'right'); assert.equal(P.lanternAt([1, 3, 1], [1, 3, 1]), 'belt', 'both hands on a golf club');
  assert.equal(P.lanternAt('down', 'down', false, true), 'left', 'the right hand holds something else'); assert.equal(P.lanternAt('hold', 'hold', true, true), 'belt');
  const lit = (who, doing) => { let n = 0; const g = new Proxy({}, { get: (_, k) => (...a) => { if (k === 'group') a[1](); if (k === 'glow') n++; } }); P.human(g, 1, {}, who, doing); return n; };
  for (const arms of ['down', 'belly', 'point', 'cheer']) assert.equal(lit(P.HERO, { arms }), 1, arms); assert.equal(lit(P.CAST.boss, {}), 0, 'nobody else has it');
});

test('people move twelve steps a second: s.step is the last of them, and starts again with every shot', () => {
  const R = { bpm: 120, dur: 4, lines: [{ id: 'a', at: 0, words: [{ w: 'go', s: .5, e: .7 }] }], shots: [{ id: 'x', at: 0, end: 1.03 }, { id: 'y', at: 1.03, end: 4 }] };
  const seen = new Set(); for (let f = 0; f < 30; f++) seen.add(moment(R, f / 30).step.t.toFixed(4)); assert.equal(seen.size, 12);
  const s = moment(R, 1.03 + .1).step; assert.ok(Math.abs(s.t - 1 / 12) < 1e-9 && Math.abs(s.T - 1.03 - 1 / 12) < 1e-9); assert.ok(Math.abs(moment(R, .57).step.said('go')) < 1e-9); assert.ok(Math.abs(moment(R, .59).step.step.t - moment(R, .59).step.t) < 1e-9);
});

test('formulas: read the TeX way, laid out, and flown from one into the next', async () => {
  const { load, dry } = await import('./scene.mjs'), { kit } = await load(new URL('./smoke/', import.meta.url).pathname), { layout, formula, sparks, shock, blade } = kit;
  const ids = t => layout(t).pieces.map(p => p.id); assert.deepEqual(ids('x^2 + \\orange{bx}'), [':x:1', ':2:1', ':+:1', 'orange:b:1', 'orange:x:1'], 'colors tell the same letter apart');
  const f = layout('\\frac{a}{b}').pieces, [a, bar, b] = f; assert.equal(f.length, 3); assert.ok(a.at[1] > bar.at[1] && bar.at[1] > b.at[1], 'one over the other'); assert.ok(layout('x^2').pieces[1].size[1] < 1 && layout('x^2').pieces[1].at[1] > .2);
  assert.ok(layout('(\\frac{a}{b})').pieces[0].size[1] > layout('(a)').pieces[0].size[1], 'brackets grow'); assert.ok(layout('a + b\n= c').w < layout('a + b = c').w && layout('a + b\n= c').up > layout('a + b = c').up, 'two lines');
  for (const [t, says] of [['\\frac{a}{b', 'is missing'], ['\\wurzel{a}', 'not known'], ['a # b', 'there is no "#"'], ['a)', 'too many']]) assert.throws(() => layout(t), e => e.message.includes(says), t);
  const R = { slug: 'x', kind: 'education', dur: 1, bpm: 120, end_card: 1, lines: [], shots: [{ id: 'a', place: 'studio', at: 0, end: 1 }] }, cam = () => ({ pos: [0, 0, 12], look: [0, 0, 0], fov: 34 }), run = draw => dry(kit, { a: { cam, draw, hand: 0 } }, R, 'a');
  for (const k of [0, .3, .7, 1]) run(g => { formula(g, {}, 'x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}', { wide: 4, k, from: 'ax^2 + bx + c = 0', plate: true }); formula(g, {}, '\\pi r^2', { k, hot: 'x' }); sparks(g, [0, 0, 0], k, { along: [1, 0, 0] }); shock(g, [0, 0, 0], k); blade(g, [-1, 0, 0], [1, 0, 0], k, { back: [0, 0, -1] }); });
  assert.ok(run(g => formula(g, {}, 'aaaaaaaaaaaaaaaaaaaaaaaa', { size: 2, wide: 3 })).inside > .99, 'wide keeps a long one in the picture');
});
