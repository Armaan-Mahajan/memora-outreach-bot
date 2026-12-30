// node --test tools/test_words.mjs
import test from 'node:test'; import assert from 'node:assert/strict'; import { PAGE, direct, played } from '../src/words/director.ts'; import { rate } from './rate.mjs'; import { YOU, captions, cut, isYou, marked, rows, titleEnd } from '../src/words/text.ts';
const say = (text, s = 0) => text.split(' ').map((w, i) => ({ w, s: s + i * .35, e: s + i * .35 + .3 })), join = c => c.map(x => x.map(w => w.w).join(' '));
test('captions: at most four words, broken at punctuation, never ending on "the", no word alone', () => {
  assert.deepEqual(join(cut(say('When the wind pushes the tower left, the ball stays behind.'))), ['When the wind pushes', 'the tower left,', 'the ball stays behind.']);
  for (const t of ['A stiff tower would crack instead.', 'It weighs as much as four hundred cars.', 'Then it swings and pulls the tower back to where it was before the wind.', 'Yes. That one.', 'You see it from the side, twisted.']) { const c = cut(say(t)); assert.equal(join(c).join(' '), t); for (const x of c) { assert.ok(x.length <= 5); } assert.ok(c.slice(0, -1).every(x => !/^(the|a|of|to)$/i.test(x[x.length - 1].w)), join(c).join(' | ')); }
});
test('captions of a reel: not the hook, not the end card, one at a time, and only the fact of "If you used Memora"', () => {
  const R = { kind: 'line', lines: [['a', 'The first line is a hook.', 0.1], ['b', 'Second line here.', 3], ['you', `${YOU} this shape is a hyperboloid.`, 5], ['end', 'To learn more, sign up today.', 11]].map(([id, t, s]) => ({ id, at: s, dur: 2, words: say(t, s) })) }, C = captions(R);
  assert.ok(isYou(R.lines[2]) && !isYou(R.lines[1])); assert.deepEqual([...new Set(C.map(c => c.line))], ['b', 'you']); assert.equal(C.filter(c => c.line === 'you').flatMap(c => c.words.map(w => w.w)).join(' '), 'this shape is a hyperboloid.'); assert.ok(YOU.endsWith("you'd know that"));
  for (let i = 1; i < C.length; i++) assert.ok(C[i - 1].e <= C[i].s + 1e-9);
});
test('a reel without a voice shows each line whole until the next one; a story has short captions from the first line on', () => {
  const lines = [['a', 'This tower is built to sway.', 0], ['b', 'The wind pushes its top a whole meter.', 3], ['c', 'So a giant steel ball hangs inside.', 6], ['end', 'To learn more, sign up today.', 9]].map(([id, t, s]) => ({ id, at: s, dur: 3, text: t, words: say(t, s) }));
  assert.deepEqual(captions({ kind: 'music', lines }).map(c => [c.line, c.words.length, c.s, c.e]), [['b', 8, 3, 6], ['c', 7, 6, 9]]);
  const S = captions({ kind: 'line', shape: 'story', lines }); assert.equal(S[0].line, 'a'); assert.ok(S.every(c => c.words.length <= 3) && !S.some(c => c.line === 'end'));
  const L = captions({ kind: 'education', loop: true, lines }); assert.deepEqual([L[0].line, L[L.length - 1].line], ['b', 'end'], 'line 1 of an education reel is its title, and its last line is a caption: there is no end card'); assert.ok(L.every(c => c.words.length <= 4) && L.some(c => c.words.length === 4));
  const T = captions({ kind: 'story', loop: true, lines }); assert.deepEqual([T[0].line, T[T.length - 1].line], ['a', 'end']); assert.ok(T.every(c => c.words.length <= 3));
});
test('rows: even rows, as few as fit, letters at most a little smaller to save a row', () => {
  assert.deepEqual(rows([500, 540, 500, 540], 40, 1000), { rows: [[0, 1], [2, 3]], k: 1000 / 1080 });
  assert.deepEqual(rows([200, 200], 20, 1000), { rows: [[0, 1]], k: 1 }); assert.deepEqual(rows([300, 300, 300, 300], 20, 1000).rows, [[0, 1], [2, 3]]);
  const r = rows(Array(13).fill(260), 20, 1000); assert.equal(r.rows.length, 3); assert.ok(r.k < 1 && r.k >= .74); assert.equal(r.rows.flat().join(), '0,1,2,3,4,5,6,7,8,9,10,11,12');
});

test('the title is gone before the first caption is there, however soon the voice goes on', () => {
  for (const gap of [.1, .3, 1]) { const w = (w, s, e) => ({ w, s, e }), R = { kind: 'education', loop: true, lines: [{ id: 'a', at: 0, words: [w('One', .2, .5), w('corner.', .6, 1)] }, { id: 'b', at: 1 + gap, words: [w('Write', 1 + gap, 1.4 + gap), w('it.', 1.5 + gap, 1.7 + gap)] }] };
    const end = titleEnd(R); assert.ok(end <= captions(R)[0].s + 1e-9, `${gap}`); assert.ok(end >= .9 && end <= 1.42); } });

test('the marked words of a title light up, the marks are never shown', () => {
  assert.deepEqual(marked('Built to *sway*'), { words: ['Built', 'to', 'sway'], hot: [false, false, true] });
  assert.deepEqual(marked('A *tuned damper*, at work.'), { words: ['A', 'tuned', 'damper,', 'at', 'work.'], hot: [false, true, true, false, false] });
  assert.deepEqual(marked('No marks here'), { words: ['No', 'marks', 'here'], hot: [false, false, false] });
});

test('the app window: however fast the recording plays, the camera keeps its pace and stays with what was built', () => {
  const box = { x: 900, y: 500, w: 60, h: 40 }, ev = [{ type: 'rec_start', t: 5 }, { type: 'keys', t: 6, times: [6, 7] }, { type: 'click', target: 'generate', t: 9, box }, { type: 'outline_open', t: 10 }, { type: 'outline_done', t: 17 }, { type: 'click', target: 'proceed', t: 19, box }, { type: 'rec_end', t: 25 }];
  const e = played(ev, 5, 4, 12); assert.deepEqual(e.map(x => [x.type, x.t]), [['rec_start', 5], ['keys', 5.25], ['click', 6], ['outline_open', 6.25], ['outline_done', 8]]); assert.deepEqual(e[1].times, [5.25, 5.5]); assert.equal(ev[2].t, 9);
  const pace = D => Math.max(...D.cam.slice(1).map((c, i) => Math.abs(Math.log(c.s / D.cam[i].s)))), D = r => direct(played(ev, 5, r, 12), { dialog: { x: 170, y: 32, w: 980, h: 796 } }, { w: 960, hMax: 850 }, 30, 5, 12 / r + 3);
  assert.ok(pace(D(6)) < 1.3 * pace(D(1)), `${pace(D(6))} ${pace(D(1))}`); const end = D(6).cam.at(-20), wide = 960 / PAGE.w; assert.ok(end.s >= wide && Math.abs(end.cx - 660) < 60);
});
test('a reel of any length stays under the 50 MB one file may have, and a short one keeps its quality', () => {
  const most = d => { const [max, buffer] = rate(d).map(x => parseInt(x) * 1000); return (max * d + buffer + 192000 * d) / 8; };
  for (const d of [15, 25, 40, 50, 61.8, 72]) assert.ok(most(d) < 49e6, `${d} s: ${most(d) / 1e6} MB`); assert.deepEqual(rate(38), ['9000K', '18000K']); assert.ok(parseInt(rate(72)[0]) > 4800);
});
