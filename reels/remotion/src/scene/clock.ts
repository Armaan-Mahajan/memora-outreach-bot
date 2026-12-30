// The reel's clock: which shot is on, and what a shot knows about its moment. Times come from resolved.json (resolve_reel.py).
import { type Ease, clamp, out3 } from './math.ts';
import type { Resolved, S } from './types.ts';

const EPS = 1e-6;
/** how often a second clay people move: like puppets filmed picture by picture */
export const STEPS = 12;
/** the shot on screen T seconds into the reel; a new shot starts on its own frame */
export const shotAt = (R: Resolved, T: number) => { let i = 0; while (i + 1 < R.shots.length && T >= R.shots[i + 1].at - EPS) i++; return R.shots[i]; };
const bare = (w: string) => w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');

export const moment = (R: Resolved, T: number): S => {
  const shot = shotAt(R, T), dur = shot.end - shot.at, t = T - shot.at, words = R.lines.flatMap(l => l.words);
  const own = words.filter(w => w.s >= shot.at - .05 && w.s < shot.end - EPS);
  const find = (word: string, n?: number) => { const b = bare(word), mine = own.filter(w => bare(w.w) === b);
    if (mine.length) { const w = mine[(n ?? 1) - 1]; if (!w) throw new Error(`scene: "${word}" is said ${mine.length} time(s) in shot "${shot.id}", not ${n}`); return w; }
    const all = words.filter(w => bare(w.w) === b);                      // not in this shot: the last time before it, else the next time
    const w = n ? all[n - 1] : all.filter(w => w.s < shot.at).pop() ?? all[0];
    if (!w) throw new Error(`scene: nobody says "${word}"${n && all.length ? ` ${n} times` : ''}. Words in shot "${shot.id}": ${own.map(w => bare(w.w)).join(', ') || 'none'}`);
    return w; };
  const said = (word: string, n?: number) => T - find(word, n).s;
  const lineOf = (id: string) => { const l = R.lines.find(l => l.id === id); if (!l) throw new Error(`scene: there is no line "${id}". Lines: ${R.lines.map(l => l.id).join(', ')}`); return l; };
  return { T, t, dur, reel: R.dur, k: clamp(t / (dur || 1)), beat: T * R.bpm / 60, said,
    on: (word: string, sec = .4, ease: Ease = out3, n?: number) => { const x = said(word, n); return x <= EPS ? 0 : ease(clamp(x / sec)); },
    line: (id: string) => T - lineOf(id).at, long: (id: string) => lineOf(id).dur,
    get step() { return moment(R, shot.at + Math.floor(t * STEPS + .01) / STEPS); } }; };
