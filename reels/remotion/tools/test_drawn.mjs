// What only shows in a picture that has really been drawn. Needs the browser; about half a minute.
// Run: cd reels/remotion && node --test tools/test_drawn.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';

const HERE = import.meta.dirname, W = 270, H = 480;

test('a light over the sea only ever makes the water brighter: no dark patch in its reflection, nothing mirrored from under water', () => {
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'drawn-'));
  try {
    execFileSync('node', [path.join(HERE, 'draw.mjs'), path.join(HERE, 'smoke/water'), out, 'stills', String(W), '0', '1'], { stdio: 'pipe' });
    // the ripples differ between the two moments: compared in blocks, and a block may be 25 of 255 darker (without the fix it was over 100)
    const blocks = n => execFileSync('ffmpeg', ['-v', 'error', '-i', path.join(out, 'stills', `000${n}.jpg`), '-vf', `scale=${W / 15}:${H / 15}:flags=area`, '-f', 'rawvideo', '-pix_fmt', 'gray', '-']);
    const [plain, light] = [blocks(0), blocks(1)], cols = W / 15, bad = [];
    for (let i = 0; i < plain.length; i++) if (light[i] < plain[i] - 25) bad.push(`${i % cols},${Math.floor(i / cols)}: ${plain[i]} -> ${light[i]}`);
    assert.deepEqual(bad, []);
  } finally { fs.rmSync(out, { recursive: true, force: true }); }
});
