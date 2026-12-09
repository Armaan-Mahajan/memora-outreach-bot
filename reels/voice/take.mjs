// take.mjs — the voiceover is spoken as ONE take, then cut into its lines.
//
// Why: lines generated as separate requests each start cold, so every line picks its own pitch, energy and pace. On
// 2026-12-09 a reel's middle lines sat around 100 Hz and its sign-up line around 200 Hz (almost an octave apart), and
// the voice audibly "broke" between lines. One take keeps a single performance from the first line to the last; the
// timings ElevenLabs returns with it say where each line sits, so each line can still be placed on its own scene.

export const SEP = '\n';                         // between lines in the take: a natural pause, never read aloud
const PAD_IN = 0.15, PAD_OUT = 0.3;              // silence kept before / after each line's speech, where the pause allows

export const joinLines = texts => texts.join(SEP);

const r3 = x => Math.round(x * 1000) / 1000;
const isWs = c => /\s/.test(c);

// alignment: ElevenLabs' {characters, character_start_times_seconds, character_end_times_seconds} for the whole take.
// Returns one {start, end, alignment} per line: the slice of the take (seconds) and that line's alignment, timed from
// the start of its slice. Whitespace may differ between the script and the take; anything else is refused.
export function splitTake(alignment, texts, total) {
  const ch = alignment.characters, S = alignment.character_start_times_seconds, E = alignment.character_end_times_seconds;
  const took = [], said = [];                     // non-whitespace characters: [alignment index] and [char, line]
  ch.forEach((c, k) => { if (!isWs(c)) took.push(k); });
  texts.forEach((t, i) => { for (const c of t) if (!isWs(c)) said.push([c, i]); });
  const tookText = took.map(k => ch[k]).join(''), saidText = said.map(([c]) => c).join('');
  if (tookText !== saidText) {
    let k = 0; while (k < tookText.length && tookText[k] === saidText[k]) k++;
    throw new Error(`the take does not match the script from "${saidText.slice(k, k + 30)}" (ElevenLabs returned ` +
      `"${tookText.slice(k, k + 30)}")`);
  }
  const span = texts.map((t, i) => {
    const mine = took.filter((_, n) => said[n][1] === i);
    if (!mine.length) throw new Error(`line ${i + 1} is empty`);
    return { first: mine[0], last: mine.at(-1) };
  });
  const cuts = span.map(({ first, last }) => ({ start: S[first], end: E[last] }));
  const parts = cuts.map((c, i) => {
    const prev = cuts[i - 1], next = cuts[i + 1];
    const lo = prev ? Math.min(c.start, Math.max((prev.end + c.start) / 2, c.start - PAD_IN)) : Math.max(0, c.start - PAD_IN);
    const hi = next ? Math.max(c.end, Math.min((c.end + next.start) / 2, c.end + PAD_OUT)) : Math.min(total, c.end + PAD_OUT);
    const { first, last } = span[i];
    return {
      start: r3(lo), end: r3(hi),
      alignment: {
        characters: ch.slice(first, last + 1),
        character_start_times_seconds: S.slice(first, last + 1).map(t => r3(Math.max(0, t - r3(lo)))),
        character_end_times_seconds: E.slice(first, last + 1).map(t => r3(Math.max(0, t - r3(lo)))),
      },
    };
  });
  return parts;
}
