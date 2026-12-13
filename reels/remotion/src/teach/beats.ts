// Beats: scene code keys every visual change to the voiceover, never to hand-picked seconds.
//   const B = beats(vo);  B.line('flip')  → when that line starts;  B.word('lands', 'minus') → when that word starts.
// With the estimated voiceover these are estimates; once the ElevenLabs take is aligned the same calls return the real
// times, so the picture follows the voice without any scene edits.
import type { Vo } from './types';
const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9−-]/g, '');
export const beats = (vo: Vo) => {
  const L = (id: string) => { const l = vo.lines.find(l => l.id === id); if (!l) throw new Error(`no voiceover line "${id}"`); return l; };
  return {
    line: (id: string) => L(id).at,
    lineEnd: (id: string) => L(id).at + L(id).dur,
    /** start of the n-th (default first) occurrence of `w` in line `id` */
    word: (id: string, w: string, n = 1) => {
      const hits = L(id).words.filter(x => norm(x.w) === norm(w));
      if (hits.length < n) throw new Error(`line "${id}" has no word "${w}" (#${n})`);
      return hits[n - 1].s; },
    end: vo.end,
  }; };
