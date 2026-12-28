#!/usr/bin/env node
// Lays the words over a reel's picture: hook, captions, labels, the app window, the mark, the end card.
//   words.mjs <reel> <out> film        <out>/graded.mp4 → <out>/words.mp4: the finished picture, no sound yet; as many bits a second as
//                                      fit (rate.mjs): the bucket Instagram fetches it from takes 50 MB a file
//   words.mjs <reel> <out> look        <out>/look/*.jpg (draw.mjs look) → <out>/words/<same name>, 540 px wide
//   words.mjs <reel> <out> at <t> …    <out>/stills/*.jpg (draw.mjs stills 1080 <the same t> …) → <out>/at/<n>.jpg, full size
//   words.mjs <reel> <out> cover       <out>/cover/0000.jpg (draw.mjs cover) → <out>/cover.jpg
// <reel> is a slug (src/reels/<slug>) or a folder with scene.ts and resolved.json.
import { renderFrames, renderMedia, renderStill, selectComposition } from '@remotion/renderer';
import fs from 'fs'; import os from 'os'; import path from 'path';
import { rate } from './rate.mjs'; import { PORT, ROOT, load, serve } from './scene.mjs';

const [reel, outArg, mode, ...rest] = process.argv.slice(2);
if (!reel || !outArg || !['film', 'look', 'at', 'cover'].includes(mode)) { console.error('usage: node tools/words.mjs <reel> <out> film | look | at <seconds> … | cover'); process.exit(2); }
const t0 = Date.now(), out = path.resolve(outArg), { dir, R } = await load(reel), concurrency = Math.max(1, Math.min(4, os.cpus().length)), need = f => { if (!fs.existsSync(f)) throw new Error(`${f} is missing: draw the picture first (tools/draw.mjs)`); return f; };
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'words-')), pub = path.join(ROOT, 'public', 'reels', `.words-${process.pid}`); fs.mkdirSync(pub, { recursive: true });
process.on('exit', () => { for (const d of [tmp, pub]) fs.rmSync(d, { recursive: true, force: true }); }); for (const s of ['SIGINT', 'SIGTERM']) process.on(s, () => process.exit(130));
/** the page can only show files under public/: the picture gets a second name there while this runs */
const lend = f => { const to = path.join(pub, path.basename(f)); try { fs.linkSync(need(f), to); } catch (e) { if (!['EXDEV', 'EPERM', 'EMLINK'].includes(e.code)) throw e; fs.copyFileSync(f, to); } return `reels/${path.basename(pub)}/${path.basename(f)}`; };
const base = { port: PORT, browserExecutable: process.env.CHROME_SHELL || null, logLevel: 'error', timeoutInMilliseconds: 240000, onBrowserLog: l => { if (l.type === 'error') console.log('  ' + l.text.slice(0, 600)); } };
const serveUrl = await serve(dir, 'words/Reel', 'words', path.join(tmp, 'bundle')), comp = (id, inputProps) => selectComposition({ serveUrl, id, inputProps, ...base });
const pics = d => fs.readdirSync(need(path.join(out, d))).filter(f => f.endsWith('.jpg')).sort().map(f => path.join(out, d, f));
const moments = async (ts, files, to, scale) => { const inputProps = { ts, pics: files.map(lend) }, d = path.join(out, to); fs.rmSync(d, { recursive: true, force: true }); fs.mkdirSync(d, { recursive: true });
  await renderFrames({ composition: await comp('words', inputProps), serveUrl, inputProps, scale, imageFormat: 'jpeg', jpegQuality: 90, concurrency: Math.min(concurrency, ts.length), outputDir: null, muted: true, onStart: () => {}, onFrameUpdate: () => {}, onFrameBuffer: (b, f) => fs.writeFileSync(path.join(d, path.basename(files[f])), b), ...base }); };
if (mode === 'film') { const inputProps = { bg: lend(path.join(out, 'graded.mp4')) }, to = path.join(out, 'words.mp4'), [encodingMaxRate, encodingBufferSize] = rate(R.dur);
  await renderMedia({ composition: await comp('words', inputProps), serveUrl, inputProps, codec: 'h264', crf: 18, x264Preset: 'slow', encodingMaxRate, encodingBufferSize, pixelFormat: 'yuv420p', colorSpace: 'bt709', imageFormat: 'jpeg', jpegQuality: 95, concurrency, muted: true, outputLocation: `${to}.part.mp4`, ...base }); fs.renameSync(`${to}.part.mp4`, to);
} else if (mode === 'look') { const files = pics('look'), at = JSON.parse(fs.readFileSync(need(path.join(out, 'look', 'times.json')), 'utf8')); await moments(files.map(f => at[path.basename(f)]), files, 'words', .5);
} else if (mode === 'at') { const files = pics('stills'); if (files.length !== rest.length) throw new Error(`${files.length} stills for ${rest.length} moments: run draw.mjs ${reel} ${outArg} stills 1080 ${rest.join(' ')}`); await moments(rest.map(Number), files, 'at', 1);
} else { const inputProps = { pic: lend(pics('cover')[0]) }; await renderStill({ composition: await comp('cover', inputProps), serveUrl, inputProps, output: path.join(out, 'cover.jpg'), imageFormat: 'jpeg', jpegQuality: 93, ...base }); }
console.log(`words: ${mode} done in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
