// recut.mjs <voiced dir> — rebuild a reel's line-N.mp3 files from the take already on disk. No ElevenLabs call, no
// credits. For reels voiced before the 2026-12-15 cut fix, whose lines after the first came out silent (take.mjs cutLine).
//   node reels/voice/recut.mjs reels/voice/out/vo/<slug>
// Uses take.mp3 and each line-N.json's take {start, end} (written by tts.mjs). Stops, changing nothing, if a line is
// silent in the take itself: only a new take (plan.sh voice <slug>) fixes that.
import fs from 'fs';
import path from 'path';
import { cutLine, loudness, levelOf, SILENT_DB } from './take.mjs';

const dir = process.argv[2];
if (!dir) { console.error('usage: node recut.mjs <voiced dir>'); process.exit(2); }
const takeFile = path.join(dir, 'take.mp3');
if (!fs.existsSync(takeFile)) { console.error(`stopping: no take.mp3 in ${dir}`); process.exit(1); }
const lines = fs.readdirSync(dir).map(f => /^line-(\d+)\.json$/.exec(f)).filter(Boolean).map(m => +m[1]).sort((a, b) => a - b)
  .map(n => ({ n, ...JSON.parse(fs.readFileSync(path.join(dir, `line-${n}.json`), 'utf8')) }));
if (!lines.length) { console.error(`stopping: no line-N.json in ${dir}`); process.exit(1); }
const env = loudness(takeFile);
for (const l of lines) {
  if (!l.take || !(l.take.end > l.take.start)) { console.error(`stopping: line-${l.n}.json has no take {start, end}`); process.exit(1); }
  const db = levelOf(env, l.take.start, l.take.end);
  if (db < SILENT_DB) {
    console.error(`stopping: line ${l.n} ("${String(l.text || '').slice(0, 40)}", ${l.take.start.toFixed(2)}–${l.take.end.toFixed(2)} s) ` +
      `is silent in the take (${db.toFixed(0)} dB): recutting can't fix it, it needs a new take (plan.sh voice <slug>)`);
    process.exit(1);
  }
}
for (const l of lines) {
  cutLine(takeFile, l.take.start, l.take.end, path.join(dir, `line-${l.n}.mp3`));
  console.log(`  line ${l.n}: ${l.take.start.toFixed(2)}–${l.take.end.toFixed(2)} s of the take`);
}
console.log(`recut ${lines.length} lines → ${dir}`);
