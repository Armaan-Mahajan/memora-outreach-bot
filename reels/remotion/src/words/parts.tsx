// The pieces of the words layer: hook, captions, labels, the Memora line, the mark, the end card. All times are seconds of the reel.
import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import type { Mark as SceneMark } from '../scene/flat.ts';
import type { Line, Resolved, Word } from '../scene/types.ts';
import { back, clamp, lerp, out3, prog, smooth } from '../scene/math.ts';
import { type Chunk, YOU, rows } from './text.ts';

export const AMBER = '#ffc23d', LILAC = '#c9bbff', SANS = 'Geist, sans-serif', SERIF = 'Newsreader, serif', NIGHT = '7,8,26';
export const SHADOW = '0 2px 5px rgba(4,4,20,.8), 0 4px 32px rgba(4,4,20,.75)';
let fonts: Promise<unknown> | null = null;
export const loadFonts = () => fonts ??= Promise.all(([['Geist', 'geist.woff2', { weight: '100 900' }], ['Newsreader', 'newsreader.woff2', { weight: '200 800' }], ['Newsreader', 'newsreader-italic.woff2', { weight: '200 800', style: 'italic' }]] as [string, string, FontFaceDescriptors][]).map(([n, f, o]) => new FontFace(n, `url(${staticFile(f)}) format('woff2')`, o).load().then(x => document.fonts.add(x))));
let pen: CanvasRenderingContext2D | null = null;
/** width in px of a text set in a font (CSS shorthand), after loadFonts */
export const width = (text: string, font: string, track = 0) => { pen ??= document.createElement('canvas').getContext('2d')!; pen.font = font; return pen.measureText(text).width + track * text.length; };

/** a title in the serif, in even rows that fit; lit(i) 0 … 1: how much word i is lit, key(i): amber once lit */
export const Title: React.FC<{ words: string[]; size: number; top?: number; room?: number; most?: number; lit?: (i: number) => number; hot?: (i: number) => boolean; align?: 'center' | 'left' }> = ({ words, size, top, room = 996, most = 3, lit = () => 1, hot = () => false, align = 'center' }) => {
  const font = `600 ${size}px Newsreader`, track = -.022 * size, r = rows(words.map(w => width(w, font, track)), size * .22, room, most), s = size * r.k;
  return <div style={{ ...(top === undefined ? {} : { position: 'absolute', left: 0, right: 0, top }), fontFamily: SERIF, fontWeight: 600, fontSize: s, lineHeight: .99, letterSpacing: track * r.k, whiteSpace: 'nowrap', textAlign: align, textShadow: SHADOW, color: '#fff' }}>
    {r.rows.map((row, n) => <div key={n}>{row.map((i, j) => { const k = lit(i), h = hot(i); return <span key={i} style={{ display: 'inline-block', marginLeft: j ? s * .22 : 0, opacity: lerp(.6, 1, k), color: h && k > 0 ? AMBER : '#fff', transform: `scale(${1 + (h ? .10 : .05) * k * (1 - k) * 4})` }}>{words[i]}</span>; })}</div>)}</div>; };

export const Hook: React.FC<{ line: Line; until: number; t: number }> = ({ line, until, t }) => { const o = 1 - smooth(prog(t, until - .1, until + .02)); if (o <= 0) return null; const W = line.words;
  return <div style={{ opacity: o }}><Title words={W.map(w => w.w)} size={104} top={196} lit={i => out3(prog(t, W[i].s - .05, W[i].s + .12))} hot={i => !!W[i].key} /></div>; };

export const Caption: React.FC<{ c: Chunk; t: number; top?: number }> = ({ c, t, top = 268 }) => { const k = out3(prog(t, c.s, c.s + .13)), text = c.words.map(w => w.w).join(' '), long = width(text, '800 78px Geist', -2), size = long <= 950 ? 78 : 74;
  return <div style={{ position: 'absolute', left: 56, right: 56, top, textAlign: 'center', fontFamily: SANS, fontWeight: 800, fontSize: size, letterSpacing: -2, lineHeight: 1.07, textWrap: 'balance', textShadow: SHADOW, transform: `translateY(${(1 - k) * 16}px) scale(${.96 + .04 * k})` } as React.CSSProperties}>
    {c.words.map((w, i) => <span key={i} style={{ color: t >= w.s - .04 ? w.key ? AMBER : '#fff' : 'rgba(255,255,255,.55)' }}>{w.w}{i < c.words.length - 1 ? ' ' : ''}</span>)}</div>; };

/** a line of a reel without a voice: the whole line in the title's letters, its words landing on the half beats. The room for the words still to come is kept. */
export const Say: React.FC<{ words: Word[]; t: number; pop?: number }> = ({ words, t, pop = t }) => { const size = 112, font = `600 ${size}px Newsreader`, track = -.022 * size, r = rows(words.map(w => width(w.w, font, track)), size * .22, 984), s = size * r.k;
  return <div style={{ position: 'absolute', left: 0, right: 0, top: 190, fontFamily: SERIF, fontWeight: 600, fontSize: s, lineHeight: 1, letterSpacing: track * r.k, whiteSpace: 'nowrap', textAlign: 'center', textShadow: SHADOW }}>
    {r.rows.map((row, n) => <div key={n}>{row.map((i, j) => { const w = words[i], k = back(prog(t, w.s - .02, w.s + .16)), hit = Math.max(0, 1 - Math.abs(pop - w.s - .06) / .16); return <span key={i} style={{ display: 'inline-block', marginLeft: j ? s * .22 : 0, opacity: prog(t, w.s - .02, w.s + .05), color: w.key ? AMBER : '#fff', transform: `translateY(${(1 - k) * 26}px) scale(${.8 + .2 * k + .06 * hit})` }}>{w.w}</span>; })}</div>)}</div>; };

/** a story's captions: two or three big words under the picture, white with a black edge, landing on the word */
export const Shout: React.FC<{ c: Chunk; t: number; y?: number }> = ({ c, t, y = 1345 }) => { const k = back(prog(t, c.s, c.s + .15)), text = c.words.map(w => w.w).join(' '), size = Math.min(112, 112 * 940 / width(text, '850 112px Geist', -3) * (c.words.length > 2 && text.length > 16 ? 1.9 : 1));
  return <div style={{ position: 'absolute', left: 50, right: 50, top: y, textAlign: 'center', fontFamily: SANS, fontWeight: 850, fontSize: size, letterSpacing: -3 * size / 112, lineHeight: 1.0, textWrap: 'balance', color: '#fff', WebkitTextStroke: `${size * .15}px #0b0b14`, paintOrder: 'stroke fill', textShadow: '0 7px 0 rgba(8,8,18,.55)', transform: `translateY(-50%) scale(${.84 + .16 * k})` } as React.CSSProperties}>
    {c.words.map((w, i) => <span key={i} style={{ color: w.key ? '#ffd23d' : '#fff' }}>{w.w.replace(/^"/, '“').replace(/"$/, '”')}{i < c.words.length - 1 ? ' ' : ''}</span>)}</div>; };

/** the small line of a "line" reel, with the logo: If you used Memora, you'd know that … and under it the fact, as captions */
export const YouKnow: React.FC<{ line: Line; until: number; t: number }> = ({ line, until, t }) => { const a = line.words[0].s - .12, k = back(prog(t, a, a + .3)), o = Math.min(1, prog(t, a, a + .14)) * (1 - smooth(prog(t, until - .12, until))); if (o <= 0) return null; const W = YOU.split(' ');
  return <div style={{ position: 'absolute', left: 0, right: 0, top: 206, display: 'flex', justifyContent: 'center', opacity: o, transform: `scale(${.86 + .14 * k})` }}><div style={{ display: 'flex', alignItems: 'center', gap: 18, padding: '13px 32px 14px 18px', borderRadius: 999, background: `rgba(${NIGHT},.82)`, border: '2px solid rgba(185,164,255,.55)', boxShadow: '0 8px 40px rgba(124,92,255,.35)', fontFamily: SANS, fontWeight: 700, fontSize: 45, letterSpacing: -1.1, whiteSpace: 'nowrap' }}>
    <Img src={staticFile('logo.png')} style={{ width: 62, height: 62, filter: 'brightness(1.4)' }} /><span>{W.map((w, i) => { const on = t >= line.words[i].s - .04; return <span key={i} style={{ color: !on ? 'rgba(255,255,255,.55)' : /Memora/.test(w) ? LILAC : '#fff' }}>{line.words[i].w}{i < W.length - 1 ? ' ' : ''}</span>; })}</span></div></div>; };

const plate: React.CSSProperties = { background: `rgba(${NIGHT},.80)`, borderRadius: 18, fontFamily: SANS, fontWeight: 750, letterSpacing: -1, whiteSpace: 'nowrap', color: '#fff', lineHeight: 1.1, textAlign: 'center' };
const boxOf = (text: string, sub: string | undefined, size: number) => { const w = Math.max(width(text, `750 ${size}px Geist`, -1), sub ? width(sub, `600 ${size * .62}px Geist`) : 0) + size * .9; return [w, size * 1.42 + (sub ? size * .76 : 0)] as const; };
const inside = (x: number, y: number, w: number, h: number, B: { x0: number; x1: number; y0: number; y1: number }) => [clamp(x, B.x0 + w / 2, B.x1 - w / 2), clamp(y, B.y0 + h / 2, B.y1 - h / 2)] as const;
/** labels, measures and bright lines that a scene puts on its own points; kept inside the picture area */
export const Labels: React.FC<{ marks: SceneMark[]; box?: { x0: number; x1: number; y0: number; y1: number }; dy?: number }> = ({ marks, box = { x0: 44, x1: 1036, y0: 470, y1: 1452 }, dy = 0 }) => { const lines: React.ReactNode[] = [], texts: React.ReactNode[] = [];
  marks.forEach((m, i) => { const k = clamp(m.k ?? 1), col = m.color ?? (m.kind === 'dim' ? AMBER : '#fff');
    if (m.kind === 'trace') { lines.push(<polyline key={i} points={m.pts.map(p => `${p[0]},${p[1] + dy}`).join(' ')} fill="none" stroke={col} strokeWidth={m.width ?? 9} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={m.dash ? '4 22' : undefined} style={{ filter: 'drop-shadow(0 2px 6px rgba(4,4,20,.6))' }} />); return; }
    if (m.kind === 'dim') { const s = m.size ?? 56, [ax, ay] = m.a, [bx, by] = m.b, g = out3(k), ex = lerp(ax, bx, g), ey = lerp(ay, by, g), L = Math.hypot(bx - ax, by - ay) || 1, up = (bx - ax) / L < 0 ? 1 : -1, nx = -(by - ay) / L * up * -1, ny = (bx - ax) / L * up, [w, h] = boxOf(m.text, undefined, s), off = m.off ?? Math.abs(nx) * w / 2 + Math.abs(ny) * h / 2 + 26, [tx, ty] = inside((ax + bx) / 2 + nx * off, (ay + by) / 2 + dy + ny * off, w, h, box), c = 17, cap = (x: number, y: number, q: string, wd: number) => <line key={q} x1={x - nx * c} y1={y + dy - ny * c} x2={x + nx * c} y2={y + dy + ny * c} stroke={wd > 9 ? 'rgba(5,8,25,.55)' : col} strokeWidth={wd} strokeLinecap="round" />;
      lines.push(<g key={i}>{[15, 8].map(wd => <React.Fragment key={wd}>{cap(ax, ay, 'a' + wd, wd)}<line x1={ax} y1={ay + dy} x2={ex} y2={ey + dy} stroke={wd > 9 ? 'rgba(5,8,25,.55)' : col} strokeWidth={wd} strokeLinecap="round" />{g > .97 && cap(bx, by, 'b' + wd, wd)}</React.Fragment>)}</g>);
      if (m.text) texts.push(<div key={'t' + i} style={{ ...plate, position: 'absolute', left: tx, top: ty, transform: `translate(-50%,-50%) scale(${.8 + .2 * back(k)})`, opacity: prog(k, 0, .4), fontSize: s, padding: `${s * .13}px ${s * .42}px ${s * .17}px`, color: col, fontVariantNumeric: 'tabular-nums' }}>{m.text}</div>); return; }
    const s = m.size ?? 44, side = m.side ?? 'up', gap = m.gap ?? 58, [w, h] = boxOf(m.text, m.sub, s), [x, y] = [m.at[0], m.at[1] + dy], [lx, ly] = { up: [0, -gap - h / 2], down: [0, gap + h / 2], left: [-gap - w / 2, 0], right: [gap + w / 2, 0], on: [0, 0] }[side], [tx, ty] = inside(x + lx, y + ly, w, h, box), g = out3(k);
    if (side !== 'on') { const dx = x - tx, ddy = y - ty, q = Math.min(1, (w / 2) / (Math.abs(dx) || 1e-6), (h / 2) / (Math.abs(ddy) || 1e-6)), sx = tx + dx * q, sy = ty + ddy * q; if (Math.hypot(x - sx, y - sy) > 14) lines.push(<g key={i} opacity={g}><line x1={sx} y1={sy} x2={x} y2={y} stroke="rgba(5,8,25,.5)" strokeWidth={9} strokeLinecap="round" /><line x1={sx} y1={sy} x2={x} y2={y} stroke="#fff" strokeWidth={4} strokeLinecap="round" /><circle cx={x} cy={y} r={9} fill="#fff" stroke="rgba(5,8,25,.6)" strokeWidth={3} /></g>); }
    texts.push(<div key={'t' + i} style={{ ...(m.plate === false ? { ...plate, background: 'none', textShadow: SHADOW } : plate), position: 'absolute', left: tx, top: ty, transform: `translate(-50%,-50%) scale(${.8 + .2 * back(k)})`, opacity: prog(k, 0, .4), fontSize: s, padding: `${s * .14}px ${s * .42}px ${s * .18}px`, color: col }}>{m.text}{m.sub && <div style={{ fontSize: s * .62, fontWeight: 600, letterSpacing: 0, opacity: .8 }}>{m.sub}</div>}</div>); });
  return <><svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0, overflow: 'visible' }}>{lines}</svg>{texts}</>; };

/** bottom centre, in every shot: Made with Memora, the-memora.com */
export const Made: React.FC<{ y?: number; o?: number }> = ({ y = 1520, o = 1 }) => o <= 0 ? null : <div style={{ position: 'absolute', left: 540, top: y, transform: 'translate(-50%,-50%)', opacity: o, fontFamily: SANS, color: '#fff', textAlign: 'center', whiteSpace: 'nowrap' }}>
  <div style={{ position: 'absolute', left: '50%', top: '50%', width: 680, height: 220, transform: 'translate(-50%,-50%)', background: `radial-gradient(closest-side, rgba(${NIGHT},.72), rgba(${NIGHT},.50) 48%, rgba(${NIGHT},0))` }} />
  <div style={{ position: 'relative', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 13, fontSize: 38, fontWeight: 700, letterSpacing: -.8, textShadow: '0 1px 8px rgba(4,4,20,.7)' }}><Img src={staticFile('logo.png')} style={{ width: 50, height: 50, filter: 'brightness(1.55) saturate(1.15)' }} />Made with Memora</div>
  <div style={{ position: 'relative', fontSize: 31, fontWeight: 600, letterSpacing: -.2, color: LILAC, marginTop: 1, textShadow: '0 1px 8px rgba(4,4,20,.7)' }}>the-memora.com</div></div>;

/** the end card's words; lit: how much of "To learn more, sign up today" is lit */
export const EndWords: React.FC<{ k: number; k2: number; line?: Line; t?: number; dy?: number }> = ({ k, k2, line, t = 1e9, dy = 0 }) => { const W = (line?.words.map(w => w.w) ?? 'To learn more, sign up today.'.split(' ')).map(w => w.replace(/\.$/, ''));
  return <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', fontFamily: SANS, color: '#fff', transform: `translateY(${dy}px)` }}>
    <div style={{ display: 'flex', alignItems: 'center', gap: 28, fontSize: 118, fontWeight: 700, letterSpacing: -3.4, opacity: k, transform: `scale(${.86 + .14 * back(k)})`, textShadow: SHADOW }}><Img src={staticFile('logo.png')} style={{ width: 140, height: 140 }} />Memora</div>
    <div style={{ marginTop: 44, width: 860, textAlign: 'center', textWrap: 'balance', fontSize: 82, fontWeight: 800, letterSpacing: -2.4, lineHeight: 1.06, opacity: k2, textShadow: SHADOW } as React.CSSProperties}>{W.map((w, i) => <span key={i} style={{ color: !line || t >= line.words[i].s - .04 ? i > 2 ? AMBER : '#fff' : 'rgba(255,255,255,.5)' }}>{w}{i < W.length - 1 ? ' ' : ''}</span>)}</div>
    <div style={{ marginTop: 56, padding: '20px 54px 23px', borderRadius: 999, background: 'linear-gradient(100deg, #7a55f0, #3b7bf2)', boxShadow: '0 14px 60px rgba(100,80,255,.5)', fontSize: 56, fontWeight: 750, letterSpacing: -1.2, opacity: k2, transform: `scale(${.9 + .1 * back(k2)})` }}>the-memora.com</div></AbsoluteFill>; };

export const endOf = (R: Resolved) => R.lines[R.lines.length - 1];
