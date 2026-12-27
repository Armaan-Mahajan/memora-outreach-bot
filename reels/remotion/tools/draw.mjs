#!/usr/bin/env node
// Draws the 3D pictures of a reel.
//   draw.mjs <reel> <out> look            <out>/look/<shot>-<1..3>.jpg (270 px wide, graded) and <out>/strip/0000.jpg … (96 px wide, 10 a second)
//   draw.mjs <reel> <out> shots [ids]     <out>/seg/<shot>-<print>.mp4: a clip per shot at 720 x 1280. One whose picture has not changed is kept.
//   draw.mjs <reel> <out> join            <out>/graded.mp4: the clips one after the other, graded, 1080 x 1920 (after shots)
//   draw.mjs <reel> <out> slides          <out>/slides/0000.jpg …: the cover's picture and each carousel slide's, 1080 x 1920, graded
//   draw.mjs <reel> <out> stills <px> <t> …   <out>/stills/<n>.jpg: whole frames that many pixels wide, graded
// <reel> is a slug (src/reels/<slug>) or a folder with scene.ts and resolved.json.
import { renderFrames, selectComposition } from '@remotion/renderer';
import { execFileSync, spawn } from 'child_process'; import fs from 'fs'; import os from 'os'; import path from 'path';
import { ROOT, dry, load, serve } from './scene.mjs';

const [reel, outArg, mode, ...rest] = process.argv.slice(2);
if (!reel || !outArg || !['look', 'shots', 'join', 'slides', 'stills'].includes(mode)) { console.error('usage: node tools/draw.mjs <reel> <out> look | shots [ids] | join | slides | stills <px> <seconds> …'); process.exit(2); }
const t0 = Date.now(), out = path.resolve(outArg), { dir, scene, R, kit } = await load(reel), F = s => Math.ceil(s * 30 - 1e-6), CORES = Math.max(1, Math.min(4, os.cpus().length));
const browserExecutable = process.env.CHROME_SHELL || null, base = { chromiumOptions: { gl: 'swangle' }, logLevel: 'error', browserExecutable, timeoutInMilliseconds: 240000 };
const quiet = /GPU stall|GL Driver|GroupMarker|Automatic fallback|preload/;
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'draw-')); process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true })); for (const s of ['SIGINT', 'SIGTERM']) process.on(s, () => process.exit(130));
let serveUrl; const render = async (inputProps, onFrame, o = {}) => { serveUrl ??= await serve(dir, 'scene/Picture', 'picture', path.join(tmp, 'bundle')); const composition = await selectComposition({ serveUrl, id: 'picture', inputProps, ...base });
  await renderFrames({ composition, serveUrl, inputProps, imageFormat: 'jpeg', jpegQuality: 95, concurrency: Math.min(CORES, inputProps.ts.length), outputDir: null, muted: true, onStart: () => {}, onFrameUpdate: () => {}, onFrameBuffer: onFrame, onBrowserLog: l => { if (l.type !== 'debug' && !quiet.test(l.text)) console.log('  ' + l.text.slice(0, 600)); }, ...base, ...o }); };
/** the look of the finished reel: contrast, colours, a soft bloom, darker corners, grain */
const look = (w, h, noise) => `[0:v]null[in];${fs.readFileSync(path.join(ROOT, 'tools', 'grade.txt'), 'utf8').trim().replaceAll('{W}', w).replaceAll('{H}', h).replaceAll('{NOISE}', noise)}`;
const grade = (from, to, w, h) => { fs.mkdirSync(path.dirname(to), { recursive: true }); execFileSync('ffmpeg', ['-v', 'error', '-y', '-start_number', '0', '-i', from, '-filter_complex', look(w, h, 0), '-map', '[v]', '-pix_fmt', 'yuvj444p', '-q:v', '3', '-start_number', '0', '-fps_mode', 'passthrough', to]); };
const stills = async (ts, w, to, { names, samples } = {}) => { const h = Math.round(w * 16 / 9 / 2) * 2, d = fs.mkdtempSync(path.join(tmp, 's-')); await render({ ts, w, h, samples }, (b, f) => fs.writeFileSync(path.join(d, `${String(f).padStart(4, '0')}.jpg`), b));
  fs.rmSync(to, { recursive: true, force: true }); grade(path.join(d, '%04d.jpg'), path.join(to, '%04d.jpg'), w, h); names?.forEach((n, i) => fs.renameSync(path.join(to, `${String(i).padStart(4, '0')}.jpg`), path.join(to, n))); };

const shots = R.shots.map((s, i) => ({ ...s, i, a: F(s.at), b: (R.shots[i + 1] ? F(R.shots[i + 1].at) : F(R.dur)) - 1 }));
if (mode === 'look') { for (const s of shots) dry(kit, scene, R, s.id);
  const at = shots.flatMap(s => [.12, .5, .9].map((k, n) => ({ t: Math.round((s.at + k * (s.end - s.at)) * 30) / 30, name: `${String(s.i + 1).padStart(2, '0')}-${s.id}-${n + 1}.jpg` })));
  await stills(at.map(x => x.t), 270, path.join(out, 'look'), { names: at.map(x => x.name), samples: 1 }); fs.writeFileSync(path.join(out, 'look', 'times.json'), JSON.stringify(Object.fromEntries(at.map(x => [x.name, x.t])))); await stills(Array.from({ length: Math.floor(R.dur * 10) }, (_, i) => i / 10), 96, path.join(out, 'strip'), { samples: 1 });
} else if (mode === 'slides') await stills([R.cover, ...R.slides].map(x => x.t), 1080, path.join(out, 'slides'), { samples: 4 });
else if (mode === 'stills') await stills(rest.slice(1).map(Number), +rest[0], path.join(out, 'stills'));
else if (mode === 'join') { const list = path.join(out, 'seg', 'list.txt'), to = path.join(out, 'graded.mp4'), whole = F(R.dur); if (!fs.existsSync(list)) throw new Error('not every shot is drawn: run "shots" without names first');
  // colours are written and marked as BT.709: unmarked, the browser that lays the words on reads them a little off
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-filter_complex', `${look(1080, 1920, 5)};[v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[o]`, '-map', '[o]', '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-g', '15', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', `${to}.part.mp4`], { stdio: 'inherit' });
  const n = +execFileSync('ffprobe', ['-v', 'error', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', `${to}.part.mp4`]); if (n !== whole) throw new Error(`the joined film has ${n} frames, the reel ${whole}`); fs.renameSync(`${to}.part.mp4`, to); }
else { const seg = path.join(out, 'seg'); fs.mkdirSync(seg, { recursive: true }); fs.rmSync(path.join(seg, 'list.txt'), { force: true }); const todo = [];
  for (const s of shots) { const d = dry(kit, scene, R, s.id); s.file = path.join(seg, `${s.id}-${d.print}.mp4`); if (rest.length && !rest.includes(s.id)) continue; if (fs.existsSync(s.file)) console.log(`  kept   ${s.id}`); else todo.push(s); }
  const list = todo.flatMap(s => Array.from({ length: s.b - s.a + 1 }, (_, i) => ({ s, i, t: (s.a + i) / 30 }))); const got = new Map(); let next = 0, ff = null, since = Date.now(), broke = null;
  // frames arrive a little out of order; each shot's go to its own ffmpeg, and its clip gets its name only once it is whole
  const start = s => { fs.readdirSync(seg).filter(f => f.startsWith(`${s.id}-`) && /-[0-9a-f]{12}\.mp4$/.test(f) && f.length === s.id.length + 17).forEach(f => fs.rmSync(path.join(seg, f))); const p = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '9', '-g', '15', '-pix_fmt', 'yuv420p', '-r', '30', `${s.file}.part.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
    p.stdin.on('error', () => {}); return { p, done: new Promise((ok, no) => p.on('close', c => c ? no(new Error(`ffmpeg failed on shot ${s.id}`)) : ok())) }; };
  const ends = []; const flush = () => { while (got.has(next)) { const { s, i } = list[next]; if (i === 0) ff = start(s); ff.p.stdin.write(got.get(next)); got.delete(next);
      if (i === s.b - s.a) { ff.p.stdin.end(); const took = (Date.now() - since) / 1000; since = Date.now(); ends.push(ff.done.then(() => { fs.renameSync(`${s.file}.part.mp4`, s.file); console.log(`  drawn  ${s.id}  ${s.b - s.a + 1} frames, ${took.toFixed(0)} s`); }).catch(e => { broke = e; })); } next++; } };
  if (list.length) await render({ ts: list.map(x => x.t), w: 720, h: 1280, log: !!process.env.DRAW_LOG }, (b, f) => { got.set(f, b); flush(); }); await Promise.all(ends); if (broke) throw broke;
  if (!rest.length) fs.writeFileSync(path.join(seg, 'list.txt'), shots.map(s => `file '${s.file}'`).join('\n') + '\n'); }
console.log(`${mode} done in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
