// Tests for the one-take voiceover: node --test reels/voice/test_take.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'fs';
import os from 'os';
import path from 'path';
import http from 'http';
import { spawn, execFileSync } from 'child_process';
import { joinLines, splitTake, SEP } from './take.mjs';

// A fake alignment: every character takes 0.05 s; each separator is a `gap`-second pause.
function fakeAlignment(text, gap = 0.6) {
  const characters = [], s = [], e = []; let t = 0.1;
  for (const c of text) {
    const d = c === '\n' ? gap / SEP.length : 0.05;
    characters.push(c); s.push(+t.toFixed(3)); t += d; e.push(+t.toFixed(3));
  }
  return { characters, character_start_times_seconds: s, character_end_times_seconds: e, total: +(t + 0.3).toFixed(3) };
}

test('joinLines puts every line in one text, in order', () => {
  assert.equal(joinLines(['One.', 'Two.', 'Three.']), ['One.', 'Two.', 'Three.'].join(SEP));
});

test('each slice holds exactly its own line', () => {
  const lines = ['Count my wrong answers.', '[deadpan] Three wrong.', 'Sign up free.'];
  const a = fakeAlignment(joinLines(lines));
  const parts = splitTake(a, lines, a.total);
  assert.equal(parts.length, 3);
  parts.forEach((p, i) => assert.equal(p.alignment.characters.join(''), lines[i]));
});

test('slices cut inside the pauses and never overlap', () => {
  const lines = ['Count my wrong answers.', 'Three wrong.', 'Sign up free.'];
  const a = fakeAlignment(joinLines(lines));
  const parts = splitTake(a, lines, a.total);
  for (const [i, p] of parts.entries()) {
    const first = p.alignment.character_start_times_seconds[0] + p.start;          // back to take time
    const last = p.alignment.character_end_times_seconds.at(-1) + p.start;
    assert.ok(p.start <= first && p.end >= last, `line ${i + 1} is cut off`);
    if (i) assert.ok(p.start >= parts[i - 1].end, `line ${i + 1} overlaps line ${i}`);
  }
  assert.ok(parts[0].start >= 0 && parts.at(-1).end <= a.total);
});

test('slice timings are relative to the slice', () => {
  const lines = ['One two.', 'Three four.'];
  const a = fakeAlignment(joinLines(lines));
  const [, second] = splitTake(a, lines, a.total);
  const lead = second.alignment.character_start_times_seconds[0];
  assert.ok(lead >= 0 && lead <= 0.2, `line 2 starts ${lead}s into its slice`);
});

test('a take whose whitespace differs from the script still maps', () => {
  const lines = ['One two.', 'Three four.'];
  const a = fakeAlignment(lines.join('  '));                    // the model returned spaces where we sent newlines
  const parts = splitTake(a, lines, a.total);
  assert.deepEqual(parts.map(p => p.alignment.characters.join('')), lines);
});

test('a take that says different words is refused', () => {
  const lines = ['Four cards.', 'Go.'];
  const a = fakeAlignment(joinLines(['4 cards.', 'Go.']));
  assert.throws(() => splitTake(a, lines, a.total), /does not match the script/);
});

// End to end: tts.mjs against a fake ElevenLabs. One request for the whole script, one file pair per line.
test('tts.mjs makes one request and writes line files that fit their slices', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tts-'));
  const lines = ['Count my wrong answers.', 'Three wrong.', 'Sign up free.'];
  const a = fakeAlignment(joinLines(lines));
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', `sine=frequency=150:duration=${a.total}`,
    '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '128k', path.join(dir, 'take.mp3')]);
  const audio = fs.readFileSync(path.join(dir, 'take.mp3')).toString('base64');
  const bodies = [];
  const srv = http.createServer((req, res) => {
    let b = ''; req.on('data', d => b += d); req.on('end', () => {
      bodies.push(JSON.parse(b));
      res.setHeader('content-type', 'application/json');
      const { total, ...alignment } = a;
      res.end(JSON.stringify({ audio_base64: audio, alignment }));
    });
  });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const script = path.join(dir, 'script.json');
  fs.writeFileSync(script, JSON.stringify({ name: 't', voice_id: 'v', models: ['eleven_v4'], voice_settings: {},
    lines: lines.map((text, i) => ({ text, at: i })) }));
  const env = { ...process.env, ELEVENLABS_API_BASE: `http://127.0.0.1:${srv.address().port}/v1`,
    NO_PROXY: '127.0.0.1', no_proxy: '127.0.0.1', ELEVENLABS_API_KEY: 'test', TTS_OUT: path.join(dir, 'out') };
  const code = await new Promise(r => spawn('node', [new URL('./tts.mjs', import.meta.url).pathname, script],
    { env, stdio: 'inherit' }).on('close', r));
  srv.close();
  assert.equal(code, 0);
  assert.equal(bodies.length, 1, 'expected one ElevenLabs request for the whole script');
  assert.equal(bodies[0].text, joinLines(lines));
  const man = JSON.parse(fs.readFileSync(path.join(dir, 'out', 'manifest.json'), 'utf8'));
  assert.deepEqual(man.lines.map(l => l.file), ['line-1.mp3', 'line-2.mp3', 'line-3.mp3']);
  assert.deepEqual(man.lines.map(l => l.at), [0, 1, 2]);
  const parts = splitTake(a, lines, a.total);
  for (const [i, p] of parts.entries()) {
    const j = JSON.parse(fs.readFileSync(path.join(dir, 'out', `line-${i + 1}.json`), 'utf8'));
    assert.equal(j.text, lines[i]);
    assert.equal(j.alignment.characters.join(''), lines[i]);
    const dur = parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
      path.join(dir, 'out', `line-${i + 1}.mp3`)]).toString());
    assert.ok(Math.abs(dur - (p.end - p.start)) < 0.06, `line ${i + 1}: ${dur}s file for a ${(p.end - p.start).toFixed(3)}s slice`);
  }
});
