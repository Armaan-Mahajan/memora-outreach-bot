// take.mjs — the voiceover is spoken as ONE take, then cut into its lines.
//
// Why: lines generated as separate requests each start cold, so every line picks its own pitch, energy and pace. On
// 2026-12-09 a reel's middle lines sat around 100 Hz and its sign-up line around 200 Hz (almost an octave apart), and
// the voice audibly "broke" between lines. One take keeps a single performance from the first line to the last; the
// timings ElevenLabs returns with it say where each line sits, so each line can still be placed on its own scene.

import { execFileSync } from 'child_process';

// Lines are joined with a space: each ends in its own punctuation, which gives the pause (the learning bot's takes are
// space-joined too). On 2026-12-12 a reel had only line 1 spoken and newlines were blamed; the real cause, found on
// 2026-12-15, was the line cut in tts.mjs silencing every line after the first (see the comment there).
export const SEP = ' ';
const PAD_IN = 0.15, PAD_OUT = 0.3;              // silence kept before / after each line's speech, where the pause allows
const SNAP = 0.1;                                // how far past the timings a cut may move to find the quietest point
export const SILENT_DB = -45;                    // a line whose loudest quarter reads below this holds no voice

export const joinLines = texts => texts.join(SEP);

const r3 = x => Math.round(x * 1000) / 1000;
const isWs = c => /\s/.test(c);

// alignment: ElevenLabs' {characters, character_start_times_seconds, character_end_times_seconds} for the whole take.
// Returns one {start, end, alignment} per line: the slice of the take (seconds) and that line's alignment, timed from
// the start of its slice. Whitespace may differ between the script and the take; anything else is refused.
// env (optional, from loudness()): the take's level, {hop: seconds per value, db: [...]}. With it, each cut between
// two lines moves to the quietest point within SNAP of the gap the timings give: when lines run together the
// timings can be a few tens of ms off, and a cut placed by timings alone can clip the first sound of a word.
export function splitTake(alignment, texts, total, env) {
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
  // a take cut short: the timings place lines past the end of the audio, and every cut there would be silence
  cuts.forEach((c, i) => { if (c.end > total + 0.25) throw new Error(`the take's audio stops at ${total.toFixed(2)} s, ` +
    `but line ${i + 1} is timed to ${c.end.toFixed(2)} s: ElevenLabs returned a short take (the reel would go silent there)`); });
  // a take that goes quiet: full length, timings for every line, but no voice from some line on (2026-12-15: only line 1
  // was spoken and the reel went silent after 4 s). Speech sits around -20 to -30 dB; a line whose loudest quarter is
  // below SILENT_DB holds no voice.
  if (env) cuts.forEach((c, i) => {
    const p75 = levelOf(env, c.start, c.end);
    if (p75 < SILENT_DB) throw new Error(`the take is silent from line ${i + 1} ("${texts[i].slice(0, 40)}", ` +
      `${c.start.toFixed(2)}–${c.end.toFixed(2)} s reads ${p75.toFixed(0)} dB): ElevenLabs returned a take with the voice ` +
      'missing there (the reel would go silent). Voice it again: plan.sh voice <slug>');
  });
  const bounds = cuts.slice(1).map((n, i) => {      // the cut between line i+1 and line i+2
    const c = cuts[i], mid = (c.end + n.start) / 2;
    if (!env) return mid;
    const lo = Math.max(0, Math.min(c.end, n.start) - SNAP), hi = Math.max(c.end, n.start) + SNAP;
    let best = null;
    for (let k = Math.ceil(lo / env.hop); k * env.hop <= hi && k < env.db.length; k++) {
      const t = k * env.hop, better = !best || env.db[k] < best.db || (env.db[k] === best.db && Math.abs(t - mid) < Math.abs(best.t - mid));
      if (better) best = { t, db: env.db[k] };
    }
    return best ? best.t : mid;
  });
  const parts = cuts.map((c, i) => {
    const before = bounds[i - 1], after = bounds[i];
    const lo = before !== undefined ? Math.max(before, c.start - PAD_IN) : Math.max(0, c.start - PAD_IN);
    const hi = after !== undefined ? Math.min(after, c.end + PAD_OUT) : Math.min(total, c.end + PAD_OUT);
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

// Cut one line, [start, end) seconds of the take, into its own mp3, with a 10 ms fade at each end so a cut never clicks
// (cuts fall in the pauses, so nothing audible is faded). The cut is made inside the filter and the clock reset to 0
// (asetpts) BEFORE the fades, so the fades are timed from the start of the line. Until 2026-12-15 the cut was `-ss`
// after `-i`, where the filters still count from the start of the take: the fade-out fired at the line's length into
// the take and silenced every line but the first.
export function cutLine(takeFile, start, end, outFile) {
  const d = end - start;
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', takeFile,
    '-af', `atrim=start=${start}:duration=${d.toFixed(3)},asetpts=PTS-STARTPTS,` +
      `afade=t=in:d=0.01,afade=t=out:st=${Math.max(0, d - 0.01).toFixed(3)}:d=0.01`,
    '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '128k', outFile]);
}

// The level of [start, end) in a loudness() envelope: its loudest quarter (75th percentile, dB). Below SILENT_DB the
// stretch holds no voice.
export function levelOf(env, start, end) {
  const db = env.db.slice(Math.floor(start / env.hop), Math.ceil(end / env.hop) + 1).sort((x, y) => x - y);
  return db.length ? db[Math.floor(0.75 * (db.length - 1))] : -Infinity;
}

// The take's level in dB every 10 ms (mono, 16 kHz), decoded with ffmpeg.
export function loudness(file) {
  const pcm = execFileSync('ffmpeg', ['-v', 'error', '-i', file, '-f', 's16le', '-ac', '1', '-ar', '16000', '-'], { maxBuffer: 1 << 28 });
  const n = 160, db = [];
  for (let o = 0; o + 2 * n <= pcm.length; o += 2 * n) {
    let sum = 0; for (let k = 0; k < n; k++) { const v = pcm.readInt16LE(o + 2 * k) / 32768; sum += v * v; }
    db.push(10 * Math.log10(sum / n + 1e-12));
  }
  return { hop: 0.01, db };
}
