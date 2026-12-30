// Formulas made of solid letters that stand in the scene, and that fly from one formula into the next. No three.js in here: a
// letter is a g.slab. The outlines (letters.json) come from tools/make_letters.py.
import letters from './letters.json';
import { COLORS } from './look.ts';
import { type Frame, type P2, back, clamp, lerp, out3, rand, smooth } from './math.ts';
import type { Draw, Look } from './types.ts';

type Glyph = [number, P2[][][]];
const SET = letters as unknown as { i: Record<string, Glyph>; r: Record<string, Glyph> };
/** a letter or a bar where it stands in its formula; units: 1 = the height of the type, y up from the line it stands on */
export type Piece = { id: string; at: P2; size: P2; color?: string; tag?: string; glyph?: Glyph; /** a plain bar, or the root sign, as an outline of its own */ shape?: P2[] };
type Box = { w: number; up: number; down: number; pieces: Piece[]; kind?: 'op' | 'rel' | 'open' | 'text' };
type Now = { color?: string; tag?: string; deep: number };

const AXIS = .27, BAR = .055, HIGH = .72;
const SIGN: Record<string, string> = { pm: '±', cdot: '·', times: '×', div: '÷', approx: '≈', neq: '≠', leq: '≤', geq: '≥', infty: '∞', to: '→', pi: 'π', theta: 'θ', alpha: 'α', beta: 'β', lambda: 'λ', mu: 'μ', rho: 'ρ', sigma: 'σ', varphi: 'φ', phi: 'φ', omega: 'ω', Delta: 'Δ', Omega: 'Ω' };
const OPS = '+−±·×÷', RELS = '=≈≠≤≥→<>', OPEN = '([', CLOSE = ')]';

const move = (b: Box, x: number, y: number, k = 1): Piece[] => b.pieces.map(p => ({ ...p, at: [p.at[0] * k + x, p.at[1] * k + y] as P2, size: [p.size[0] * k, p.size[1] * k] as P2 }));
const row = (parts: Box[]): Box => { let x = 0; const out: Piece[] = [];
  parts.forEach((b, i) => { const was = parts[i - 1], sign = b.kind === 'op' && (!was || was.kind === 'op' || was.kind === 'rel' || was.kind === 'open'), room = b.kind === 'rel' ? .2 : b.kind === 'op' && !sign ? .12 : 0; if (i) x += room; out.push(...move(b, x, 0)); x += b.w + (i < parts.length - 1 ? sign ? -.06 : room : 0) + (b.kind === 'text' || b.kind ? 0 : .025); });
  return { w: x, up: Math.max(HIGH * .6, ...parts.map(b => b.up)), down: Math.max(0, ...parts.map(b => b.down)), pieces: out }; };

/** the same sign several times: the first, the second, … */
const number = (P: Piece[]): Piece[] => { const seen: Record<string, number> = {}; return P.map(p => ({ ...p, id: `${p.id}:${seen[p.id] = (seen[p.id] ?? 0) + 1}` })); };

/** reads a formula written the TeX way: x^2, b_1, \frac{b}{2a}, \sqrt{…}, \pm, \pi, \text{area}, \blue{x^2} (any color of the kit), \tag{corner}{…} */
const read = (src: string): Box => { let i = 0; const s = src.replace(/-/g, '−').replace(/\*/g, '·'), bad = (m: string): never => { throw new Error(`formula "${src}": ${m}`); };
  const letter = (c: string, now: Now): Box => { const slant = /[a-zπθαβλμρσφω]/i.test(c) && c !== 'Δ' && c !== 'Ω', g = (slant ? SET.i[c] : undefined) ?? SET.r[c] ?? bad(`there is no "${c}"`); return { w: g[0], up: OPS.includes(c) || RELS.includes(c) ? .5 : /[acemnopqrsuvwxyzπαμρσω]/.test(c) ? .47 : HIGH, down: /[gjpqyμρφβ]/.test(c) ? .2 : 0, kind: OPS.includes(c) ? 'op' : RELS.includes(c) ? 'rel' : undefined, pieces: [{ id: c, at: [0, 0], size: [1, 1], color: now.color, tag: now.tag, glyph: g }] }; };
  const group = (now: Now): Box => { while (s[i] === ' ') i++; if (s[i] !== '{') return one(now); i++; const b = line(now, '}'); i++; return b; };
  const raw = () => { while (s[i] === ' ') i++; if (s[i] !== '{') bad('a { is missing'); const e = s.indexOf('}', i); if (e < 0) bad('a } is missing'); const t = s.slice(i + 1, e); i = e + 1; return t; };
  const one = (now: Now): Box => { const c = s[i];
    if (c === '{') return group(now);
    if (OPEN.includes(c)) { i++; const inside = line(now, CLOSE[OPEN.indexOf(c)]), shut = s[i++], tall = Math.max(1, (inside.up + inside.down + .12) / .86), y = (inside.up - inside.down) / 2 - .29 * tall, [a, z] = [c, shut].map(q => SET.r[q]);
      const at = (q: Glyph, id: string, x: number): Piece => ({ id, at: [x, y], size: [Math.min(1.35, .7 + .3 * tall), tall], color: now.color, tag: now.tag, glyph: q }), wide = a[0] * Math.min(1.35, .7 + .3 * tall);
      return { w: 2 * wide + inside.w, up: inside.up + .08, down: inside.down + .08, pieces: [at(a, c, 0), ...move(inside, wide, 0), at(z, shut, wide + inside.w)] }; }
    if (c !== '\\') { i++; return letter(c, now); }
    const name = /^[a-zA-Z]+/.exec(s.slice(++i))?.[0] ?? bad('a word has to follow \\'); i += name.length;
    if (name === 'frac') { const k = now.deep ? .72 : .84, n = group({ ...now, deep: now.deep + 1 }), d = group({ ...now, deep: now.deep + 1 }), w = Math.max(n.w, d.w) * k + .14, up = AXIS + .13 + n.down * k, low = AXIS - .13 - d.up * k;
      return { w: w + .08, up: up + n.up * k, down: -(low - d.down * k), pieces: [...move(n, .04 + (w - n.w * k) / 2, up, k), { id: 'bar', at: [.04, AXIS - BAR / 2], size: [1, 1], color: now.color, tag: now.tag, shape: [[0, 0], [w, 0], [w, BAR], [0, BAR]] }, ...move(d, .04 + (w - d.w * k) / 2, low, k)] }; }
    if (name === 'sqrt') { const x = group(now), t = x.up + .13, b = -x.down - .04, e = .46 + x.w + .06, h = BAR; return { w: e + .04, up: t + h, down: x.down + .04, pieces: [{ id: 'root', at: [0, 0], size: [1, 1], color: now.color, tag: now.tag, shape: [[0, .2], [.05, .29], [.14, .33], [.245, b + .2], [.4, t + h], [e, t + h], [e, t], [.45, t], [.27, b], [.21, b], [.1, .245]] }, ...move(x, .46, 0)] }; }
    if (name === 'text') { const w = [...raw()].map(q => q === ' ' ? { w: .24, up: 0, down: 0, pieces: [] } : { ...letter(q, now), ...(SET.r[q] ? { w: SET.r[q][0], pieces: [{ id: q, at: [0, 0] as P2, size: [1, 1] as P2, color: now.color, tag: now.tag, glyph: SET.r[q] }] } : {}), kind: undefined }); return { ...row(w), kind: undefined }; }
    if (name === 'tag') { const tag = raw(); return group({ ...now, tag }); }
    if (SIGN[name]) return letter(SIGN[name], now);
    if (s[i] === '{' && Object.prototype.hasOwnProperty.call(COLORS, name)) return group({ ...now, color: name });
    return bad(`\\${name} is not known. There is \\frac{}{}, \\sqrt{}, \\text{}, \\tag{name}{}, \\blue{} and the other colors, ${Object.keys(SIGN).map(x => '\\' + x).join(' ')}`); };
  const line = (now: Now, end?: string): Box => { const parts: Box[] = []; for (;;) { while (s[i] === ' ') i++; if (i >= s.length) { if (end) bad(`a ${end} is missing`); break; } if (s[i] === end) break; if (s[i] === '}' || CLOSE.includes(s[i])) bad(`a "${s[i]}" too many`);
      if (s[i] === '^' || s[i] === '_') { const high = s[i++] === '^', b = parts.pop() ?? bad('^ and _ stand after something'), k = .6, x = group({ ...now, color: b.pieces[0]?.color ?? now.color, tag: b.pieces[0]?.tag ?? now.tag, deep: now.deep + 1 }), y = high ? Math.max(.4, b.up - .26) : -.17 - b.down * .5;
        parts.push({ w: b.w + x.w * k + .05, up: Math.max(b.up, y + x.up * k), down: Math.max(b.down, -y + x.down * k), kind: b.kind, pieces: [...b.pieces, ...move(x, b.w + .03, y, k)] }); continue; }
      parts.push(one(now)); } return row(parts); };
  // several lines (\n): one under the other, each in the middle; y = 0 is the middle of the whole
  const lines = s.split('\n'); let all: Box; if (lines.length === 1) all = line({ deep: 0 }); else { const rows = src.split('\n').map(read), w = Math.max(...rows.map(r => r.w)), high = rows.reduce((a, r) => a + r.up + r.down, .26 * (rows.length - 1)); let y = high / 2; const out: Piece[] = []; for (const r of rows) { y -= r.up; out.push(...move(r, (w - r.w) / 2, y)); y -= r.down + .26; } return { w, up: high / 2, down: high / 2, pieces: number(out.map(p => ({ ...p, id: p.id.replace(/:\d+$/, '') }))) }; }
  return { ...all, pieces: number(all.pieces.map(p => ({ ...p, id: `${p.tag ?? p.color ?? ''}:${p.id}` }))) }; };

const span = (s: P2[]) => Math.max(...s.map(q => q[0])) - Math.min(...s.map(q => q[0]));
const kept = new Map<string, Box>();
/** a formula laid out: how wide it is, how far it goes up and down from the line it stands on, and its pieces (type 1 high) */
export const layout = (tex: string): Box => { let b = kept.get(tex); if (!b) kept.set(tex, b = read(tex)); return b; };

export type FormulaOpts = { /** how high the type is */ size?: number; /** at most this wide: a longer one gets smaller */ wide?: number; /** a dark plate with a lit edge behind it, for a busy or bright background */ plate?: boolean; /** how thick the letters are, a share of size */ depth?: number;
  /** what all letters are made of; the colors come from the formula */ look?: Exclude<Look, string>; /** letters without a color of their own */ color?: string; align?: 'middle' | 'left';
  /** the formula it was before: letters that are in both fly over, new ones pop up, old ones drop away. Letters are the same when they have the same sign and color, or the same \tag{name}{…} */ from?: string;
  /** 0 to 1: how far it has got, from `from` or from nothing */ k?: number; /** a tag or a color whose letters shine, and how much, 0 to 1 */ hot?: string; heat?: number;
  /** how far the letters come to the front while they fly */ lift?: number };

/** a formula of solid letters, standing upright and facing the camera at az 90; `at` of its frame is the middle of it (align 'left': its left end), on the line it stands on */
export const formula = (g: Draw, f: Frame, tex: string, o: FormulaOpts = {}) => { const k = clamp(o.k ?? 1), to = layout(tex), was = o.from === undefined ? undefined : layout(o.from), fit = (b: Box) => Math.min(o.size ?? 1, (o.wide ?? 1e9) / b.w), go = smooth(k / .8), S = lerp(was ? fit(was) : fit(to), fit(to), go), D = (o.depth ?? .16) * S, lift = (o.lift ?? .9) * S;
  const x0 = (b: Box) => o.align === 'left' ? 0 : -b.w / 2, look = (p: Piece, shine = 0, opacity = 1): Look => { const hot = o.hot && (p.tag === o.hot || p.color === o.hot) ? o.heat ?? 1 : 0; return { mat: 'plastic', rough: .3, ...o.look, color: p.color ?? o.color ?? 'white', glow: (o.look?.glow ?? .32) + 1.1 * hot + shine, ...(opacity < 1 ? { opacity } : {}) }; };
  const draw = (p: Piece, at: P2, size: P2, z: number, turn: number, l: Look, big = 1) => { if (big < .02) return; const w = p.shape ? [Math.min(...p.shape.map(q => q[0])), Math.max(...p.shape.map(q => q[0]))] : [0, p.glyph![0]], mx = (w[0] + w[1]) / 2 * size[0], my = .25 * size[1];
    // grows and turns about its own middle, not about its corner
    g.group({ at: [(at[0] + mx) * S, (at[1] + my) * S, z], turn: ['y', turn], size: big }, () => g.group({ at: [-mx * S, -my * S, -D / 2], turn: ['x', 90], size: [size[0] * S, 1, size[1] * S] }, () => { for (const [out, ...holes] of p.shape ? [[p.shape]] : p.glyph![1]) g.slab(out.map(q => [q[0], -q[1]] as P2), D, l, holes.map(h => h.map(q => [q[0], -q[1]] as P2))); })); };
  const plate = () => { const a = was ?? to, side = (p: (b: Box) => number) => lerp(p(a), p(to), go) * S, pop = was ? 1 : out3(k * 2.5), w = side(b => b.w) + .7 * S, up = side(b => b.up) + .26 * S, low = side(b => b.down) + .26 * S, h = up + low, r = Math.min(.24 * S, h / 2), c: P2[] = []; if (pop < .02) return; for (const [x, z, q] of [[w / 2 - r, -h / 2 + r, -90], [w / 2 - r, h / 2 - r, 0], [-w / 2 + r, h / 2 - r, 90], [-w / 2 + r, -h / 2 + r, 180]]) for (let i = 0; i <= 5; i++) c.push([x + r * Math.cos((q + i * 18) * Math.PI / 180), z + r * Math.sin((q + i * 18) * Math.PI / 180)]);
    g.group({ at: [o.align === 'left' ? w / 2 - .35 * S : 0, (up - low) / 2, -D / 2 - .07 * S], size: pop }, () => { g.group({ at: [0, 0, -.12 * S], turn: ['x', 90] }, () => g.slab(c, .12 * S, { mat: 'plastic', color: '#0c1030', rough: .35 })); g.tube([...c, c[0]].map(p => [p[0], -p[1], .01 * S] as [number, number, number]), .018 * S, { mat: 'glow', color: '#8f9bff' }); }); };
  g.group(f, () => { if (o.plate) plate(); if (!was) { const n = to.pieces.length; to.pieces.forEach((p, i) => { const q = k >= 1 ? 1 : clamp((k * 1.5 - .5 * i / n)); draw(p, [p.at[0] + x0(to), p.at[1]], p.size, (1 - out3(q)) * lift, (1 - out3(q)) * 70, look(p, .9 * (1 - q)), q >= 1 ? 1 : back(q)); }); return; }
    const old = new Map(was.pieces.map(p => [p.id, p])), fresh = new Set(to.pieces.map(p => p.id));
    to.pieces.forEach((p, i) => { const a = old.get(p.id); if (!a) { const q = clamp((k - .45 - .15 * rand(i, 5)) / .4); draw(p, [p.at[0] + x0(to), p.at[1]], p.size, (1 - out3(q)) * lift * .6, (1 - out3(q)) * 90, look(p, 1.2 * (1 - q)), back(q)); return; }
      const late = .22 * rand(i, 3), q = smooth((k - late) / (1 - .22)), up = Math.sin(Math.PI * q), far = Math.hypot(p.at[0] + x0(to) - a.at[0] - x0(was), p.at[1] - a.at[1]), wide = a.shape && p.shape ? span(a.shape) / span(p.shape) : 1;
      draw(p, [lerp(a.at[0] + x0(was), p.at[0] + x0(to), q), lerp(a.at[1], p.at[1], q) + up * Math.min(.5, far * .16)], [lerp(a.size[0] * wide, p.size[0], q), lerp(a.size[1], p.size[1], q)], up * lift * Math.min(1, far), 0, look(p, .5 * up * Math.min(1, far))); });
    was.pieces.forEach((p, i) => { if (fresh.has(p.id)) return; const q = clamp((k - .12 * rand(i, 7)) / .4); if (q < 1) draw(p, [p.at[0] + x0(was), p.at[1] - .5 * q * q], p.size, 0, q * 50, look(p), 1 - q); }); }); };
