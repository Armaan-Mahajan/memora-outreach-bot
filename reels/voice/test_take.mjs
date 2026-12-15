// Tests for the one-take voiceover: node --test reels/voice/test_take.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'fs';
import os from 'os';
import path from 'path';
import http from 'http';
import { spawn, spawnSync, execFileSync } from 'child_process';
import { joinLines, splitTake, loudness, SEP } from './take.mjs';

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
  const parts = splitTake(a, lines, a.total, loudness(path.join(dir, 'take.mp3')));   // as tts.mjs cuts it
  for (const [i, p] of parts.entries()) {
    const j = JSON.parse(fs.readFileSync(path.join(dir, 'out', `line-${i + 1}.json`), 'utf8'));
    assert.equal(j.text, lines[i]);
    assert.equal(j.alignment.characters.join(''), lines[i]);
    const dur = parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
      path.join(dir, 'out', `line-${i + 1}.mp3`)]).toString());
    assert.ok(Math.abs(dur - (p.end - p.start)) < 0.06, `line ${i + 1}: ${dur}s file for a ${(p.end - p.start).toFixed(3)}s slice`);
  }
});

// Short pauses: when lines run together the character timings can be off by a few tens of ms, so a cut placed by
// timings alone can land inside a word (2026-12-09: the cut before "Sign up free" clipped the S). Given the take's
// loudness, each cut moves to the quietest point near the boundary.
test('a cut snaps to the quietest point near the boundary', () => {
  const lines = ['One two.', 'Three four.'];
  const a = fakeAlignment(joinLines(lines), 0.05);            // lines run together: a 50 ms "pause"
  const gapStart = a.character_end_times_seconds[lines[0].length - 1];
  const quiet = gapStart + 0.06;                               // the real silence sits just after where timings put it
  const hop = 0.01, db = Array.from({ length: Math.ceil(a.total / hop) }, (_, i) => Math.abs(i * hop - quiet) < 0.006 ? -90 : -20);
  const [first, second] = splitTake(a, lines, a.total, { hop, db });
  assert.ok(Math.abs(first.end - quiet) < 0.011, `line 1 ends at ${first.end}, the quiet point is ${quiet}`);
  assert.equal(second.start, first.end);
});

test('loudness() finds the silence in a real file', async () => {
  const { loudness } = await import('./take.mjs');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'loud-'));
  const f = path.join(dir, 'a.mp3');
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=frequency=150:duration=0.5', '-f', 'lavfi',
    '-i', 'anullsrc=r=44100:cl=mono:d=0.3', '-f', 'lavfi', '-i', 'sine=frequency=150:duration=0.5',
    '-filter_complex', '[0][1][2]concat=n=3:v=0:a=1', '-ar', '44100', '-c:a', 'libmp3lame', f]);
  const { hop, db } = loudness(f);
  const at = t => db[Math.round(t / hop)];
  assert.ok(at(0.25) > -30, `tone reads ${at(0.25)} dB`);
  assert.ok(at(0.65) < -60, `silence reads ${at(0.65)} dB`);
});

// One tone for the whole reel: the script's tone is spoken once, at the very start of the take, so it holds for every line.
test('tts.mjs opens the take with the reel\'s tone and keeps it out of the line text', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tone-'));
  const lines = ['Count my wrong answers.', 'Sign up free.'];
  const sent = `[matter-of-fact] ${joinLines(lines)}`;
  const a = fakeAlignment(sent);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', `sine=frequency=150:duration=${a.total}`,
    '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '128k', path.join(dir, 'take.mp3')]);
  const audio = fs.readFileSync(path.join(dir, 'take.mp3')).toString('base64');
  const bodies = [];
  const srv = http.createServer((req, res) => {
    let b = ''; req.on('data', d => b += d); req.on('end', () => {
      bodies.push(JSON.parse(b)); const { total, ...alignment } = a;
      res.setHeader('content-type', 'application/json'); res.end(JSON.stringify({ audio_base64: audio, alignment }));
    });
  });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const script = path.join(dir, 'script.json');
  fs.writeFileSync(script, JSON.stringify({ name: 't', voice_id: 'v', models: ['eleven_v4'], voice_settings: {}, tone: 'matter-of-fact',
    lines: lines.map((text, i) => ({ text, at: i })) }));
  const env = { ...process.env, ELEVENLABS_API_BASE: `http://127.0.0.1:${srv.address().port}/v1`,
    NO_PROXY: '127.0.0.1', no_proxy: '127.0.0.1', ELEVENLABS_API_KEY: 'test', TTS_OUT: path.join(dir, 'out') };
  const code = await new Promise(r => spawn('node', [new URL('./tts.mjs', import.meta.url).pathname, script],
    { env, stdio: 'inherit' }).on('close', r));
  srv.close();
  assert.equal(code, 0);
  assert.equal(bodies[0].text, sent);
  const one = JSON.parse(fs.readFileSync(path.join(dir, 'out', 'line-1.json'), 'utf8'));
  const two = JSON.parse(fs.readFileSync(path.join(dir, 'out', 'line-2.json'), 'utf8'));
  assert.equal(one.text, lines[0]);
  assert.equal(two.alignment.characters.join(''), lines[1]);
});

// 2026-12-12: a reel's take came back with only its first line spoken, while the timings still placed lines 2-8 after
// it. Every cut past the end of the audio was empty, and the reel went silent after line 1. A short take must stop the
// voice step, never pass as silence.
test('a take whose audio stops before the script ends is refused', () => {
  const lines = ['Orbit is not zero gravity.', 'I ask for a course on orbits.', 'Eight lessons.'];
  const a = fakeAlignment(joinLines(lines));
  const audioEnds = a.character_end_times_seconds[lines[0].length] + 0.3;   // the audio holds line 1 only
  assert.throws(() => splitTake(a, lines, audioEnds), /audio stops at/);
});

// The learning bot joins its lines with spaces and its takes come back whole; the newline join is the one that came
// back cut short. Each line ends in its own punctuation, which gives the pause.
test('lines are joined with spaces, never newlines', () => {
  assert.ok(!joinLines(['One.', 'Two.']).includes('\n'));
  assert.equal(joinLines(['One.', 'Two.']), 'One. Two.');
});

// 2026-12-15 reel 1: the take was full length and its timings covered every line, but only line 1 was spoken; lines
// 2-13 were cut from silence and the reel went quiet after 4 s. The take's level is checked over every line's speech.
test('a take that goes silent after a line is refused, naming the first silent line', () => {
  const lines = ['Some carbon atoms are heavier.', 'So I asked Memora.', 'It planned eight lessons.'];
  const a = fakeAlignment(joinLines(lines));
  const line2 = a.character_start_times_seconds[lines[0].length + SEP.length];
  const hop = 0.01, db = Array.from({ length: Math.ceil(a.total / hop) }, (_, i) => i * hop < line2 - 0.05 ? -22 : -85);
  assert.throws(() => splitTake(a, lines, a.total, { hop, db }), /silent from line 2/);
});

test('a take spoken all the way through passes the silence check', () => {
  const lines = ['Some carbon atoms are heavier.', 'So I asked Memora.', 'It planned eight lessons.'];
  const a = fakeAlignment(joinLines(lines));
  const hop = 0.01, db = Array.from({ length: Math.ceil(a.total / hop) }, (_, i) => (i % 7 === 0 ? -60 : -24));   // speech with gaps
  assert.equal(splitTake(a, lines, a.total, { hop, db }).length, 3);
});

test('tts.mjs stops on a take that goes silent, saying from which line, and writes no lines', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tts-silent-'));
  const lines = ['Some carbon atoms are heavier.', 'So I asked Memora.', 'It planned eight lessons.'];
  const a = fakeAlignment(joinLines(lines));
  const spoken = a.character_start_times_seconds[lines[0].length + SEP.length] - 0.05;   // voice for line 1 only
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', `sine=frequency=150:duration=${spoken}`, '-f', 'lavfi',
    '-i', `anullsrc=r=44100:cl=mono:d=${(a.total - spoken).toFixed(3)}`, '-filter_complex', '[0][1]concat=n=2:v=0:a=1',
    '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '128k', path.join(dir, 'take.mp3')]);
  const audio = fs.readFileSync(path.join(dir, 'take.mp3')).toString('base64');
  const srv = http.createServer((req, res) => { req.on('data', () => {}); req.on('end', () => {
    const { total, ...alignment } = a; res.setHeader('content-type', 'application/json');
    res.end(JSON.stringify({ audio_base64: audio, alignment })); }); });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const script = path.join(dir, 'script.json');
  fs.writeFileSync(script, JSON.stringify({ name: 't', voice_id: 'v', models: ['eleven_v4'], voice_settings: {},
    lines: lines.map((text, i) => ({ text, at: i })) }));
  const env = { ...process.env, ELEVENLABS_API_BASE: `http://127.0.0.1:${srv.address().port}/v1`,
    NO_PROXY: '127.0.0.1', no_proxy: '127.0.0.1', ELEVENLABS_API_KEY: 'test', TTS_OUT: path.join(dir, 'out') };
  let err = '';
  const code = await new Promise(r => { const p = spawn('node', [new URL('./tts.mjs', import.meta.url).pathname, script], { env });
    p.stderr.on('data', d => err += d); p.on('close', r); });
  srv.close();
  assert.notEqual(code, 0);
  assert.match(err, /^stopping: .*silent from line 2/m);
  assert.ok(!fs.existsSync(path.join(dir, 'out', 'manifest.json')), 'no manifest for a refused take');
});

test('tts.mjs cuts every line of a take spoken all the way through into a line file with sound in it', async () => {
  // 2026-12-15: the cut ran its fade-out at the line's length counted from the start of the TAKE, so every line that
  // starts later than its own length came out silent and only line 1 was heard.
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tts-cut-'));
  const lines = ['Some carbon atoms are heavier than others.', 'So I asked Memora to teach me isotopes.',
    'It planned eight lessons. Then it wrote them.', 'Every carbon atom has six protons.'];
  const a = fakeAlignment(joinLines(lines));
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', `sine=frequency=150:duration=${a.total}`,
    '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '128k', path.join(dir, 'take.mp3')]);
  const audio = fs.readFileSync(path.join(dir, 'take.mp3')).toString('base64');
  const srv = http.createServer((req, res) => { req.on('data', () => {}); req.on('end', () => {
    const { total, ...alignment } = a; res.setHeader('content-type', 'application/json');
    res.end(JSON.stringify({ audio_base64: audio, alignment })); }); });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const script = path.join(dir, 'script.json');
  fs.writeFileSync(script, JSON.stringify({ name: 't', voice_id: 'v', models: ['eleven_v4'], voice_settings: {},
    lines: lines.map((text, i) => ({ text, at: i })) }));
  const env = { ...process.env, ELEVENLABS_API_BASE: `http://127.0.0.1:${srv.address().port}/v1`,
    NO_PROXY: '127.0.0.1', no_proxy: '127.0.0.1', ELEVENLABS_API_KEY: 'test', TTS_OUT: path.join(dir, 'out') };
  let err = '';
  const code = await new Promise(r => { const p = spawn('node', [new URL('./tts.mjs', import.meta.url).pathname, script], { env });
    p.stderr.on('data', d => err += d); p.on('close', r); });
  srv.close();
  assert.equal(code, 0, err);
  lines.forEach((_, i) => {
    const f = path.join(dir, 'out', `line-${i + 1}.mp3`);
    const r = spawnSync('ffmpeg', ['-hide_banner', '-i', f, '-af', 'volumedetect', '-f', 'null', '-'], { encoding: 'utf8' });
    const mean = parseFloat(/mean_volume: (-?[\d.]+) dB/.exec(r.stderr)[1]);
    assert.ok(mean > -40, `line ${i + 1} is silent (${mean} dB)`);
  });
});

// recut.mjs: rebuild a voiced reel's line files from the take already on disk (no ElevenLabs call), for reels voiced
// before the 2026-12-15 cut fix.
const meanDb = f => parseFloat(/mean_volume: (-?[\d.]+) dB/.exec(
  spawnSync('ffmpeg', ['-hide_banner', '-i', f, '-af', 'volumedetect', '-f', 'null', '-'], { encoding: 'utf8' }).stderr)[1]);
const durOf = f => parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString());
function voicedDir(takeSrc) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'recut-'));
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', takeSrc, '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '128k',
    path.join(dir, 'take.mp3')]);
  [[0, 2.5], [2.5, 5.2], [5.2, 8]].forEach(([start, end], i) => {
    fs.writeFileSync(path.join(dir, `line-${i + 1}.json`), JSON.stringify({ text: `line ${i + 1}`, take: { start, end } }));
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', `anullsrc=r=44100:cl=mono:d=${end - start}`,
      '-c:a', 'libmp3lame', '-b:a', '128k', path.join(dir, `line-${i + 1}.mp3`)]);   // the silent lines the old cut made
  });
  return dir;
}
const recut = dir => spawnSync('node', [new URL('./recut.mjs', import.meta.url).pathname, dir], { encoding: 'utf8' });

test('recut.mjs rebuilds every line file from the take on disk, each with sound and its own length', () => {
  const dir = voicedDir('sine=frequency=150:duration=8');
  const r = recut(dir);
  assert.equal(r.status, 0, r.stderr);
  [2.5, 2.7, 2.8].forEach((len, i) => {
    const f = path.join(dir, `line-${i + 1}.mp3`);
    assert.ok(meanDb(f) > -40, `line ${i + 1} is still silent (${meanDb(f)} dB)`);
    assert.ok(Math.abs(durOf(f) - len) < 0.06, `line ${i + 1} is ${durOf(f)} s, not ${len} s`);
  });
});

test('recut.mjs stops, naming the line, when the take itself is silent there (only a new take can fix that)', () => {
  const dir = voicedDir('sine=frequency=150:duration=5.2,apad=whole_dur=8');
  const r = recut(dir);
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /line 3 .*silent in the take/);
});
