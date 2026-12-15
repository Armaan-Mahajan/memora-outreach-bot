// tts.mjs — generate the voiceover for a reel with ElevenLabs, with per-character timings for captions.
// Run on your own machine so the API key never leaves it:
//   cd ~/Documents/Projects/Memora/reel-lab
//   node tts.mjs vo-script.json        (key read from reel-lab/.env: ELEVENLABS_API_KEY=sk_...)
// The whole script is spoken in ONE request (see take.mjs for why), then cut into its lines with ffmpeg.
// Output: out/vo/<name>/line-<n>.mp3 + line-<n>.json (text, model, alignment) + manifest.json, plus take.mp3 / take.json
// (the uncut take). TTS_OUT overrides the output folder (tests).
// Needs Node 18+, curl and ffmpeg. No npm packages.
import fs from 'fs';
import { execFileSync } from 'child_process';
import { curlFetch } from './http.mjs';   // every ElevenLabs request goes through curl: see http.mjs for why
import { joinLines, splitTake, loudness } from './take.mjs';

// Key: in the reels routine it's a network secret on the cloud environment, so the agent proxy adds the xi-api-key header
// to requests for api.elevenlabs.io and this script never sees it (ELEVENLABS_API_KEY stays unset). Locally it comes from
// the environment or reel-lab/.env (ELEVENLABS_API_KEY=...). Either way it is never printed.
if (!process.env.ELEVENLABS_API_KEY && fs.existsSync(new URL('./.env', import.meta.url))) {
  for (const line of fs.readFileSync(new URL('./.env', import.meta.url), 'utf8').split('\n')) {
    const m = line.match(/^\s*([A-Z_]+)\s*=\s*['"]?([^'"\s]+)['"]?\s*$/); if (m && !process.env[m[1]]) process.env[m[1]] = m[2]; } }
const KEY = process.env.ELEVENLABS_API_KEY;
const script = JSON.parse(fs.readFileSync(process.argv[2] || 'vo-script.json', 'utf8'));
const API = process.env.ELEVENLABS_API_BASE || 'https://api.elevenlabs.io/v1';   // override only for tests
// Temporary failures (network drop, 429 rate limit, 5xx) are retried up to 3 times with 5 s / 15 s pauses
// (1 s with RETRY_FAST); each retry is appended to RETRY_LOG so the run report shows it. Other errors fall through.
process.on('uncaughtException', e => { console.error(`stopping: ${e.message}`); process.exit(1); });
const sleep = ms => new Promise(r => setTimeout(r, process.env.RETRY_FAST ? 1000 : ms));
const note = msg => { console.log(`  retry: ${msg}`); if (process.env.RETRY_LOG) fs.appendFileSync(process.env.RETRY_LOG, `voiceover ${script.name}: ${msg}\n`); };
async function call(url, opts, label) {
  for (let attempt = 1; ; attempt++) {
    let r = null, why;
    try { r = await curlFetch(url, opts); why = r.status; } catch (e) { why = `network error (${e.cause?.code || e.message})`; }
    if (r && r.status === 401) {     // say why: ElevenLabs' own error code (invalid_api_key, missing_permissions, ...) is in the body
      let why = ''; try { const d = JSON.parse(await r.text()).detail; why = [d?.status, d?.message].filter(Boolean).join(': '); } catch {}
      throw new Error(`${label}: ElevenLabs answered 401${why ? ` (${why.slice(0, 240)})` : ''}. In the routine the key is a network secret ` +
        'on the reels environment (host api.elevenlabs.io, header xi-api-key, no prefix); locally, set ELEVENLABS_API_KEY.'); }
    const temporary = !r || r.status === 429 || r.status >= 500;
    if (!temporary || attempt === 3) {
      if (attempt > 1) note(`${label}: ${r && r.ok ? `succeeded on attempt ${attempt} of 3` : `still failing after 3 attempts (${why})`}`);
      if (!r) throw new Error(`${label}: ${why}`);
      return r;
    }
    console.log(`  ${label}: ${why}, retrying (attempt ${attempt} of 3)`);
    await sleep(attempt === 1 ? 5000 : 15000);
  }
}
const H = KEY ? { 'xi-api-key': KEY, 'content-type': 'application/json' } : { 'content-type': 'application/json' };

// Resolve the voice: a given id is used as is (Voice Library voices can be spoken by id without being in "My Voices",
// and the speech call itself reports a bad id); with only a name, look it up among your voices.
async function resolveVoice() {
  if (script.voice_id) return script.voice_id;
  const r = await call(`${API}/voices`, { headers: H }, 'voice list');
  if (!r.ok) throw new Error(`voice lookup failed: ${r.status} ${await r.text()}`);
  const v = (await r.json()).voices.find(v => v.name.toLowerCase().startsWith(script.voice_name.toLowerCase()));
  if (!v) throw new Error(`no voice named ${script.voice_name} in your account`);
  return v.voice_id;
}

const voiceId = await resolveVoice();
const out = process.env.TTS_OUT || `out/vo/${script.name}`; fs.mkdirSync(out, { recursive: true });
const manifest = { name: script.name, voice_id: voiceId, voice_name: script.voice_name, take: 'take.mp3', lines: [] };
const texts = script.lines.map(l => l.text.trim());
// One tone for the whole reel (KIT.md "Tone"): said once, at the very start of the take. On eleven_v4 a tag holds until
// the next one, so it covers every line; the tag lands in line 1's alignment, and captions drop tags.
if (script.tone) texts[0] = `[${script.tone}] ${texts[0]}`;
const text = joinLines(texts);
let take = null, model = null;
for (const m of script.models) {                  // first model that works wins
  const r = await call(`${API}/text-to-speech/${voiceId}/with-timestamps?output_format=mp3_44100_128`, {
    method: 'POST', headers: H,
    body: JSON.stringify({ text, model_id: m, voice_settings: script.voice_settings }) }, `voiceover take (${m})`);
  if (!r.ok) { console.log(`  take: ${m} → ${r.status} ${(await r.text()).slice(0, 160)}`); continue; }
  take = await r.json(); model = m; break;
}
if (!take) { console.error('the voiceover take failed on every model — stopping.'); process.exit(1); }
const takeFile = `${out}/take.mp3`;
fs.writeFileSync(takeFile, Buffer.from(take.audio_base64, 'base64'));
fs.writeFileSync(`${out}/take.json`, JSON.stringify({ text, model, alignment: take.alignment }, null, 1));
const total = parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', takeFile]).toString());
const parts = splitTake(take.alignment, texts, total, loudness(takeFile));   // throws if the take doesn't say the script
for (const [i, line] of script.lines.entries()) {
  const p = parts[i], d = (p.end - p.start).toFixed(3), f = `line-${i + 1}.mp3`;
  // a 10 ms fade at each end so a cut never clicks (cuts fall in the pauses, so nothing audible is faded).
  // The cut is made inside the filter and the clock reset to 0 (asetpts) BEFORE the fades, so the fades are timed from
  // the start of the line. Until 2026-12-15 the cut was `-ss` after `-i`, where the filters still count from the start
  // of the take: the fade-out fired at the line's length into the take and silenced every line but the first.
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', takeFile,
    '-af', `atrim=start=${p.start}:duration=${d},asetpts=PTS-STARTPTS,` +
      `afade=t=in:d=0.01,afade=t=out:st=${Math.max(0, d - 0.01).toFixed(3)}:d=0.01`,
    '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '128k', `${out}/${f}`]);
  fs.writeFileSync(`${out}/line-${i + 1}.json`, JSON.stringify({ text: line.text, at: line.at, model, alignment: p.alignment,
    take: { start: p.start, end: p.end } }, null, 1));
  manifest.lines.push({ n: i + 1, at: line.at, model, file: f });
  console.log(`  line ${i + 1}: ${p.start.toFixed(2)}–${p.end.toFixed(2)}s of the take`);
}
fs.writeFileSync(`${out}/manifest.json`, JSON.stringify(manifest, null, 1));
console.log(`done → ${out}  (one take with ${model}, ${text.length} characters sent)`);
