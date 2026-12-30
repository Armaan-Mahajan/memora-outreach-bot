// Which words are on screen when. Pure, so tools/test_words.mjs can check it without a browser.
import { type Line, type Resolved, type Word, low } from '../scene/types.ts';

/** what one caption shows */
export type Chunk = { words: Word[]; s: number; e: number; line: string };
export const YOU = "If you used Memora, you'd know that";
const bare = (w: string) => w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, ''), WEAK = new Set('a an the of in on at to for by and or but with from as is are it its that this your my his her their our than into'.split(' '));
/** the line of a "line" reel that starts with these words */
export const isYou = (l: Pick<Line, 'words'>) => YOU.split(' ').every((w, i) => bare(l.words[i]?.w ?? '') === bare(w));

/** cuts words into captions of at most `most`: at punctuation, else where a phrase begins ("| the top", "| of water") and never right after "the" */
export const cut = (words: Word[], most = 4): Word[][] => { const out: Word[][] = []; let part: Word[] = [];
  const flush = () => { const p = part, n = p.length; part = []; if (!n) return; const memo = new Map<number, [number, number[]]>(), even = n / Math.ceil(n / most);
    const from = (a: number): [number, number[]] => { if (a === n) return [0, []]; const m = memo.get(a); if (m) return m; let best: [number, number[]] = [Infinity, []];
      for (let b = a + 1; b <= Math.min(n, a + most); b++) { const [c, more] = from(b), own = (b - a - even) ** 2 * .6 + (b - a === 1 ? 3 : 0) + 1.5 + (b < n ? (WEAK.has(bare(p[b - 1].w)) ? 5 : 0) + (WEAK.has(bare(p[b].w)) ? 0 : 1.2) : 0); if (own + c < best[0]) best = [own + c, [b, ...more]]; }
      memo.set(a, best); return best; };
    let a = 0; for (const b of from(0)[1]) { out.push(p.slice(a, b)); a = b; } };
  for (const w of words) { part.push(w); if (/[.,?!:;]["”’)]?$/.test(w.w)) flush(); } flush();
  for (let i = 1; i < out.length; i++) if (out[i].length === 1 && out[i - 1].length < most && !/[.?!]["”’)]?$/.test(out[i - 1][out[i - 1].length - 1].w)) { out[i - 1].push(...out[i]); out.splice(i--, 1); }      // no word all alone
  return out; };

/** every caption of the reel. The first line is the hook and the last the end card: they have a place of their own. In a story the first line is a caption too, and captions are shorter. A reel that runs round has no end card, so its last line is a caption. Without a voice each line stands whole until the next one. */
export const captions = (R: Pick<Resolved, 'lines' | 'kind' | 'shape' | 'loop'>): Chunk[] => { if (R.kind === 'music') return R.lines.slice(1, -1).map((l, i) => ({ words: l.words, line: l.id, s: l.words[0].s, e: R.lines[i + 2].at }));
  const story = low(R), all = R.lines.slice(story ? 0 : 1, R.loop ? undefined : -1).flatMap(l => cut(isYou(l) ? l.words.slice(YOU.split(' ').length) : l.words, story ? 3 : 4).map(words => ({ words, line: l.id, s: words[0].s - .06, e: words[words.length - 1].e + .3 })));
  return all.map((c, i) => ({ ...c, e: Math.min(c.e, all[i + 1]?.s ?? Infinity) })); };

/** when line 1, the title, is gone: a moment after its last word, and before the first caption is there */
export const titleEnd = (R: Pick<Resolved, 'lines' | 'kind' | 'shape' | 'loop'>): number => { const w = R.lines[0].words, next = captions(R)[0]; return Math.min(w[w.length - 1].e + .42, next ? next.s : Infinity); };

/** splits words into at most `most` rows of even width; widths in px at full size. Returns the rows and the size that fits `room`. A row less is worth letters up to 14 % smaller */
export const rows = (widths: number[], space: number, room: number, most = 3, min = .74, less = .86): { rows: number[][]; k: number } => { let best: { rows: number[][]; wide: number } | null = null;
  const sum = (a: number, b: number) => widths.slice(a, b).reduce((x, y) => x + y, 0) + space * (b - a - 1);
  for (let n = 1; n <= Math.min(most, widths.length); n++) { let top: { rows: number[][]; wide: number } | null = null;
    const go = (from: number, left: number, got: number[][], wide: number) => { if (top && wide >= top.wide) return; if (left === 1) { const w = Math.max(wide, sum(from, widths.length)); if (!top || w < top.wide) top = { rows: [...got, Array.from({ length: widths.length - from }, (_, i) => from + i)], wide: w }; return; }
      for (let to = from + 1; to <= widths.length - left + 1; to++) go(to, left - 1, [...got, Array.from({ length: to - from }, (_, i) => from + i)], Math.max(wide, sum(from, to))); };
    go(0, n, [], 0); best = top!; if (room / best!.wide >= less) break; }
  return { rows: best!.rows, k: Math.max(min, Math.min(1, room / best!.wide)) }; };

/** a title's words, and which of them are *marked* as its key words */
export const marked = (title: string): { words: string[]; hot: boolean[] } => { let on = false; const words: string[] = [], hot: boolean[] = [];
  for (const w of title.split(/\s+/).filter(Boolean)) { on ||= w.startsWith('*'); hot.push(on); words.push(w.replace(/\*/g, '')); if (/.\*[^\w*]*$/.test(w)) on = false; }
  return { words, hot }; };
