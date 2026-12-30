// Runs a reel's scene in Node, without drawing it: finds mistakes in seconds and tells whether a shot's picture changed.
//   serve(dir, mod, name, to)            the bundle that draw.mjs and words.mjs render from
//   load(dir) → { scene, R, kit }        scene.ts and resolved.json of a reel; kit has labelsAt, moment, sweep, camOf …
//   dry(kit, scene, R, shot) → { print, most, … }   every frame of a shot through a stand-in for the drawing: throws where the real one would
import { buildSync } from 'esbuild';
import crypto from 'crypto'; import fs from 'fs'; import path from 'path'; import url from 'url';
// a mistake in a plan or a scene is told in one line, not with a stack (DEBUG=1 for that)
if (!process.env.DEBUG) process.on('uncaughtException', e => { console.error(`error: ${e?.message ?? e}`); process.exit(1); });
export const ROOT = path.join(path.dirname(url.fileURLToPath(import.meta.url)), '..');
const SCENE = path.join(ROOT, 'src', 'scene');
/** a reel by its slug (src/reels/<slug>) or by its folder */
export const reelDir = a => a.includes('/') ? path.resolve(a) : path.join(ROOT, 'src', 'reels', a);
const run = async (code, dir) => { const r = buildSync({ stdin: { contents: code, resolveDir: dir, loader: 'ts' }, bundle: true, format: 'esm', platform: 'neutral', write: false, logLevel: 'silent', external: ['three', 'react', 'remotion'] });
  return import('data:text/javascript;base64,' + Buffer.from(r.outputFiles[0].text).toString('base64')); };
export const load = async a => { const dir = reelDir(a), R = JSON.parse(fs.readFileSync(path.join(dir, 'resolved.json'), 'utf8'));
  const at = n => JSON.stringify(path.join(SCENE, n)); let m;
  try { m = await run(`export { scene } from ${JSON.stringify(path.join(dir, 'scene'))}; export * from ${at('cam.ts')}; export * from ${at('clock.ts')}; export * from ${at('flat.ts')}; export * from ${at('look.ts')}; export * from ${at('formula.ts')}; export * from ${at('fx.ts')}; export * as math from ${at('math.ts')};`, dir); }
  catch (e) { if (e.errors) throw new Error('scene.ts does not compile:\n' + e.errors.map(x => `  ${x.location ? `${path.basename(x.location.file)}:${x.location.line}: ` : ''}${x.text}`).join('\n')); throw e; }
  if (!m.scene) throw new Error('scene.ts has no `export const scene`'); return { dir, scene: m.scene, R, kit: m }; };

const PLANETS = ['earth', 'moon', 'mars', 'jupiter', 'saturn', 'sun'], SHAPES = ['ball', 'rod', 'pill', 'box', 'ring', 'disc', 'cone', 'arrow', 'tube', 'slab', 'sheet', 'sculpt', 'turned', 'solid', 'dots', 'beam', 'glow', 'card', 'planet', 'group', 'mood', 'label', 'dim', 'trace'];
/** bundles a reel for the browser, with the root component `name` of src/<mod> around its scene; returns the bundle's folder */
/** where the pages being drawn are served from: Remotion alone would take the first free port from 3000, and an app reel may be recorded there (plan.sh) while another reel draws */
export const PORT = 3200 + process.pid % 700;
export const serve = async (dir, mod, name, to) => { const { bundle } = await import('@remotion/bundler'), entry = path.join(ROOT, 'out', 'entry', `${path.basename(dir)}-${name}-${process.pid}.ts`), q = JSON.stringify; fs.mkdirSync(path.dirname(entry), { recursive: true });
  fs.writeFileSync(entry, `import { registerRoot } from 'remotion';\nimport { ${name} } from ${q(path.join(ROOT, 'src', mod))};\nimport { scene } from ${q(path.join(dir, 'scene'))};\nimport R from ${q(path.join(dir, 'resolved.json'))};\nregisterRoot(${name}(scene as any, R as any));\n`);
  try { return await bundle({ entryPoint: entry, publicDir: path.join(ROOT, 'public'), outDir: to, enableCaching: true, symlinkPublicDir: true }); } finally { fs.rmSync(entry, { force: true }); } };
/** which argument of a call is its look, and what it is made of if nothing is said */
const LOOK = { ball: 2, rod: 3, pill: 3, box: 2, ring: 3, disc: 3, cone: 3, arrow: 3, tube: 2, slab: 2, sheet: 1, sculpt: 6, turned: 1, solid: 2, dots: 2 }, WORDS = new Set(['label', 'dim', 'trace']);
const nums = (v, where) => { if (typeof v === 'number') { if (!Number.isFinite(v)) throw new Error(`${where}: ${v} is not a number that can be drawn`); } else if (Array.isArray(v)) for (const x of v) nums(x, where); else if (v && typeof v === 'object') for (const x of Object.values(v)) nums(x, where); };
const kitPrint = () => { const h = crypto.createHash('sha1'); for (const f of fs.readdirSync(SCENE).sort()) if (/\.tsx?$|^letters\.json$/.test(f)) h.update(fs.readFileSync(path.join(SCENE, f))); return h.digest('hex'); };
let kitHash;
/** a few points of what a call draws, in the units of its group: enough to say where on the screen it is */
const some = (p, n = 12) => p.length <= n ? p : Array.from({ length: n }, (_, i) => p[Math.floor(i * (p.length - 1) / (n - 1))]), ends = a => [0, .25, .5, .75, 1].map(k => a[0].map((x, i) => x + (a[1][i] - x) * k)), hoop = i => a => { const n = a[i] ?? [0, 1, 0], l = Math.hypot(...n) || 1, [x, y, z] = n.map(v => v / l), u = Math.abs(y) < .9 ? [z, 0, -x] : [0, -z, y], q = Math.hypot(...u), p = u.map(v => v / q), w = [y * p[2] - z * p[1], z * p[0] - x * p[2], x * p[1] - y * p[0]]; return Array.from({ length: 8 }, (_, j) => a[0].map((c, d) => c + a[1] * (Math.cos(j * Math.PI / 4) * p[d] + Math.sin(j * Math.PI / 4) * w[d]))); }, round = (c, x, y, z) => [c, [c[0] + x, c[1], c[2]], [c[0] - x, c[1], c[2]], [c[0], c[1] + y, c[2]], [c[0], c[1] - y, c[2]], [c[0], c[1], c[2] + z], [c[0], c[1], c[2] - z]];
const PTS = { ball: a => { const r = typeof a[1] === 'number' ? [a[1], a[1], a[1]] : a[1]; return round(a[0], ...r); }, rod: ends, pill: ends, cone: ends, arrow: ends, beam: ends, box: a => round(a[0], a[1][0] / 2, a[1][1] / 2, a[1][2] / 2), ring: hoop(4), disc: hoop(4), tube: a => some(a[0]), solid: a => some(a[0]), dots: a => some(a[0], 40),
  slab: a => some(a[0]).map(([x, z]) => [x, 0, z]), sheet: a => [0, .25, .5, .75, 1].flatMap(u => [0, .5, 1].map(v => a[0](u, v))), sculpt: a => [a[3], a[4]], turned: a => some(a[0]).map(([, y]) => [0, y, 0]), card: a => [a[0]], planet: a => round(a[1], a[2], a[2], a[2]) };
/** the part of the 1080 x 1920 picture that no words cover: under the captions, above the mark; in a story, above its captions */
const FREE = { x: [20, 1060], y: [430, 1490] }, LOW = { x: [20, 1060], y: [150, 1270] };
/** every frame of one shot, drawn with a stand-in that checks what it is given. print changes when the picture would; inside: how much of what can be seen of it is in the free part of the picture (null: only light; what runs off the screen in a close-up does not count, unless nearly nothing is left on it). */
export const dry = (kit, scene, R, id, step = 1) => { const free_ = R.kind === 'story' ? LOW : FREE, b = R.shots.find(s => s.id === id), shot = kit.shotOf(scene, id), h = crypto.createHash('sha1'); h.update((kitHash ??= kitPrint()) + b.place); let most = 0, n = 0, beams = 0, slide = 0, cam = null, m = kit.math.ID, own = [0, 0, 0], sum = 0, count = 0;
  const f0 = Math.ceil(b.at * 30 - 1e-6), f1 = Math.ceil(b.end * 30 - 1e-6) - 1; let T = 0;
  const g = new Proxy({}, { get: (_, name) => { if (typeof name !== 'string' || !SHAPES.includes(name)) throw new Error(`g.${String(name)} does not exist. There is: ${SHAPES.join(', ')}`);
    return (...a) => { nums(a.filter(x => typeof x !== 'function'), `g.${name}`); if (WORDS.has(name)) return; n += name === 'dots' ? a[0].length : 1; if (name === 'beam') beams++;
      if (name in LOOK) kit.skin(a[LOOK[name]]); if (name === 'beam' && a[3]) kit.color(a[3]); if (name === 'glow' && a[2]) kit.color(a[2]); if (name === 'dots') a[3]?.forEach(c => kit.color(c)); if (name === 'mood') { if (a[0].tint) kit.color(a[0].tint); if (a[0].lamp?.color) kit.color(a[0].lamp.color); }
      if (name === 'planet' && !PLANETS.includes(a[0])) throw new Error(`g.planet: there is no "${a[0]}". Planets: ${PLANETS.join(', ')}`);
      if (PTS[name] && cam) { const p = PTS[name](a); let seen = 0, free = 0; for (const q of p) { const [x, y, z] = kit.project(kit.math.apply(m, q), cam); if (z > 0 && x >= 0 && x <= 1080 && y >= 0 && y <= 1920) { seen++; if (x > free_.x[0] && x < free_.x[1] && y > free_.y[0] && y < free_.y[1]) free++; } } own[0]++; own[1] += seen / p.length; own[2] += free / p.length; }
      h.update(name + JSON.stringify(a, (_, v) => typeof v === 'function' ? undefined : typeof v === 'number' ? +v.toFixed(5) : v));
      if (name === 'sheet') { const p = []; for (let i = 0; i <= 12; i++) for (let j = 0; j <= 12; j++) p.push(...a[0](i / 12, j / 12)); nums(p, 'g.sheet'); h.update(p.map(x => x.toFixed(5)).join()); }
      if (name === 'card') { if (typeof a[4] !== 'function') throw new Error('g.card(at, w, h, key, paint): the fifth argument is the function that paints it'); h.update(String(a[4])); }
      if (name === 'group') { if (typeof a[1] !== 'function') throw new Error('g.group(frame, fn): the second argument is a function that draws'); const was = m; m = kit.math.mul(m, kit.math.frame(a[0])); a[1](); m = was; } }; } });
  for (let f = f0; f <= f1; f += step) { T = f / 30; n = beams = 0; own = [0, 0, 0]; try { const s = kit.moment(R, T); cam = kit.camOf(shot, s); nums(cam, 'cam'); h.update(JSON.stringify(cam, (_, v) => typeof v === 'number' ? +v.toFixed(5) : v)); shot.draw(g, s); kit.labelsAt(scene, R, T); if (beams > 600) throw new Error(`${beams} beams in one frame, at most 600`);
      slide = Math.max(slide, kit.sweep(x => kit.camOf(shot, kit.moment(R, Math.min(Math.max(x, b.at), b.end - 1e-4))), T)); } catch (e) { throw new Error(`shot "${id}" at ${T.toFixed(2)} s (${(T - b.at).toFixed(2)} s in): ${e.message}`); } most = Math.max(most, n); if (own[0]) { sum += own[1] / own[0] < .06 ? 0 : own[2] / own[1]; count++; } }
  return { inside: count ? +(sum / count).toFixed(3) : null, print: h.update(String(shot.blur ?? '')).digest('hex').slice(0, 12), frames: f1 - f0 + 1, most, slide }; };
