// stills.mjs <slug> <outDir> [chromeExecutable] [all|thumbnail] — bundle once, then render stills of a resolved reel.
//   all (default)  one still per timeline segment (at 60% into each) and one per voiceover line (line-<n>.jpg, 60% into it,
//                  to compare with the line's "shows"), for the planner's visual check, plus the thumbnails
//   thumbnail      only the thumbnails
// Thumbnails: resolved.json "thumbs" (resolve_plan.py, from the plan's "thumbnail" / "thumbnail_alt"), rendered at full
// 1080×1920 with inputProps.thumb = its name, which hides the captions and lays the hook over the footage (kit/Shell.tsx) → <out>/thumbnail.jpg (and thumbnail-alt.jpg). They are the
// Instagram cover and the YouTube Shorts thumbnail; plan/thumb_check.py then checks them against Instagram's 3:4 grid crop.
import { bundle } from '@remotion/bundler';
import { selectComposition, renderStill } from '@remotion/renderer';
import fs from 'fs'; import path from 'path'; import url from 'url';
const [slug, outDir, chrome, mode = 'all'] = process.argv.slice(2);
if (!slug || !outDir || !['all', 'thumbnail'].includes(mode)) { console.error('usage: node tools/stills.mjs <slug> <outDir> [chromeExecutable] [all|thumbnail]'); process.exit(2); }
const root = path.join(path.dirname(url.fileURLToPath(import.meta.url)), '..');
const R = JSON.parse(fs.readFileSync(path.join(root, 'src', 'reels', slug, 'resolved.json'), 'utf8'));
if (!Array.isArray(R.thumbs) || !R.thumbs.length) { console.error(`${slug}: resolved.json has no thumbs (re-run plan.sh check ${slug})`); process.exit(1); }
fs.mkdirSync(outDir, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.join(root, 'src', 'index.ts'), publicDir: path.join(root, 'public') });
const browserExecutable = chrome || null;
const comp = await selectComposition({ serveUrl, id: slug, inputProps: { R }, browserExecutable });
const frameAt = t => Math.min(comp.durationInFrames - 1, Math.max(0, Math.round(t * 30)));
if (mode === 'all') {
  const shots = R.segments.map(s => ({ name: `seg-${s.id}`, t: s.start + 0.6 * (s.end - s.start) }));
  for (const s of shots) {
    const frame = frameAt(s.t);
    await renderStill({ composition: comp, serveUrl, frame, output: path.join(outDir, `${s.name}.jpg`), imageFormat: 'jpeg', jpegQuality: 85, inputProps: { R }, browserExecutable });
    console.log(`  still ${s.name} @ ${(frame / 30).toFixed(2)}s`);
  }
  for (const [i, l] of R.vo.lines.entries()) {
    const frame = frameAt(l.at + 0.6 * l.dur);
    await renderStill({ composition: comp, serveUrl, frame, output: path.join(outDir, `line-${i + 1}.jpg`), imageFormat: 'jpeg', jpegQuality: 85, inputProps: { R }, browserExecutable });
    console.log(`  still line-${i + 1} @ ${(frame / 30).toFixed(2)}s`);
  }
}
for (const th of R.thumbs) {
  const frame = frameAt(th.t);
  await renderStill({ composition: comp, serveUrl, frame, output: path.join(outDir, `${th.name}.jpg`), imageFormat: 'jpeg', jpegQuality: 90, inputProps: { R, thumb: th.name }, browserExecutable });
  console.log(`  ${th.name} @ ${(frame / 30).toFixed(2)}s (segment ${th.seg})`);
}
