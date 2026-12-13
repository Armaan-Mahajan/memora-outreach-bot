// Everything around the diagram: the hook title, word-timed captions, the corner mark, the end card, and the shell that
// puts them together. Scene code only draws the diagram.
import React, { useMemo } from 'react';
import { AbsoluteFill, Audio, Freeze, Img, Sequence, getInputProps, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { BAND, C, FONT, GRAD, SAFE, SERIF, TYPE } from './tokens';
import { enter, easeInOut, easeOut, lerp } from './motion';
import type { ColdOpen, ScriptMeta, StillProps, Vo, Window, Word } from './types';
import { MusicBed } from './Music';

// Shell animation timings, in one place: the components below use them, and shellWindows() reports them to the still
// tools so no carousel slide, image or thumbnail lands mid-change.
export const TITLE_SWAP = 0.35;        // the hook title cross-fades to the answer over this long after `reveal.at`
export const END_FADE = 0.4;           // the stage fades out over this long before `endAt`
export const END_CARD_IN = 0.8;        // the end card's logo, line and address finish arriving this long after `endAt`
export const COLD_REWIND = 0.8;        // the cold open rewinds from the payoff picture to the story over this long
export const shellWindows = (revealAt: number | null, endAt: number, moment: { at: number; dur: number } | null = null,
  cold: ColdOpen | null = null): Window[] => [
  ...(revealAt === null ? [] : [{ kind: 'title' as const, from: revealAt - 0.05, to: revealAt + TITLE_SWAP + 0.05 }]),
  ...(cold === null ? [] : [{ kind: 'cold' as const, from: cold.at - 0.05, to: cold.at + cold.dur + 0.05 }]),
  ...(moment === null ? [] : [{ kind: 'moment' as const, from: moment.at - 0.05, to: Math.min(moment.at + moment.dur, endAt) + 0.05 }]),
  { kind: 'end', from: endAt - END_FADE - 0.05, to: endAt + END_CARD_IN + 0.05 }];

const HL: Record<NonNullable<Word['hl']>, string> = { accent: C.amber, brand: C.violetL, wrong: C.red };

/** Light markup for on-screen text: *word* = accent (amber), _word_ = brand (violet), ~word~ = wrong (red). */
export const parseMarkup = (s: string): { t: string; hl?: Word['hl'] }[] => {
  const out: { t: string; hl?: Word['hl'] }[] = []; const re = /\*([^*]+)\*|_([^_]+)_|~([^~]+)~|([^*_~]+)/g; let m;
  while ((m = re.exec(s))) out.push(m[1] ? { t: m[1], hl: 'accent' } : m[2] ? { t: m[2], hl: 'brand' } : m[3] ? { t: m[3], hl: 'wrong' } : { t: m[4] });
  return out; };
const Marked: React.FC<{ s: string; glow?: boolean }> = ({ s, glow }) => <>{parseMarkup(s).map((p, i) => <span key={i} style={{ color: p.hl ? HL[p.hl] : undefined,
  textShadow: glow && p.hl ? `0 0 28px ${HL[p.hl]}66, 0 0 6px ${HL[p.hl]}40` : undefined }}>{p.t}</span>)}</>;

/** The title block, held at the top for the whole reel (FORMAT.md "The look"): a small-caps kicker (the series part, then
 *  the name of the thing), the hook claim in Newsreader with its keyword in colour and a soft glow, and an italic subtitle.
 *  `reveal` swaps the claim for the answer/name at the end (the subtitle steps aside). A cover (thumb) never shows the answer. */
export const Title: React.FC<{ text: string; reveal?: { at: number; text: string }; kicker?: string; subtitle?: string;
  series?: ScriptMeta['series'] }> = ({ text, reveal: revealProp, kicker, subtitle, series }) => {
  let reveal = revealProp;
  const t = useCurrentFrame() / useVideoConfig().fps; const thumb = !!(getInputProps() as StillProps).thumb;
  if (thumb) reveal = undefined;
  const swap = reveal ? easeOut((t - reveal.at) / TITLE_SWAP) : 0;
  const head = [series ? `Part ${series.part} of ${series.of}` : null, kicker].filter(Boolean).join('  ·  ');
  const claim: React.CSSProperties = { fontFamily: SERIF, fontSize: TYPE.title, fontWeight: 500, letterSpacing: -0.5, lineHeight: 1.06,
    color: C.text, fontVariationSettings: "'opsz' 72" };
  return <div style={{ position: 'absolute', left: SAFE.left, right: SAFE.left, top: BAND.title }}>
    {head && <div style={{ fontFamily: SERIF, fontSize: TYPE.kicker, fontWeight: 500, letterSpacing: 4, textTransform: 'uppercase',
      color: C.muted, paddingBottom: 12, marginBottom: 18, borderBottom: `2px solid ${C.line}`, display: 'inline-block' }}>{head}</div>}
    <div style={{ position: 'relative' }}>
      <div style={{ ...claim, opacity: 1 - swap }}><Marked s={text} glow /></div>
      {reveal && swap > 0 && <div style={{ ...claim, position: 'absolute', left: 0, right: 0, top: 0, opacity: swap,
        transform: `scale(${0.97 + 0.03 * swap})`, transformOrigin: 'left top' }}><Marked s={reveal.text} glow /></div>}
    </div>
    {subtitle && <div style={{ fontFamily: SERIF, fontStyle: 'italic', fontSize: TYPE.subtitle, fontWeight: 400, color: C.textSoft,
      opacity: 0.82 * (1 - swap), marginTop: 14, fontVariationSettings: "'opsz' 24" }}>{subtitle}</div>}
  </div>; };

/** A soft light behind the payoff (px, centre and radius): the answer glows, nothing else does. */
export const Halo: React.FC<{ x: number; y: number; r: number; color?: string; opacity?: number }> = ({ x, y, r, color = C.amber, opacity = 1 }) =>
  <div style={{ position: 'absolute', left: x - r, top: y - r, width: 2 * r, height: 2 * r, borderRadius: '50%', opacity, pointerEvents: 'none',
    background: `radial-gradient(circle, ${color}59 0%, ${color}26 35%, ${color}0d 55%, transparent 70%)` }} />;

/** The cold open for a reel (FORMAT.md "The hook"): line 1 plays over the scene at `show` (its payoff picture, a time
 *  after the hook); then it rewinds to the story. Export it as COLD_OPEN and pass it to <TeachShell coldOpen>. */
export const coldOpen = (vo: Vo, show: number, dur = COLD_REWIND): ColdOpen => {
  const L = vo.lines[0]; const at = L.at + L.dur + 0.15;
  if (!(show >= at + dur)) throw new Error(`coldOpen: show (${show.toFixed(2)} s) must be the payoff, after the hook and its rewind (≥ ${(at + dur).toFixed(2)} s)`);
  return { show, at, dur }; };

/** scene time for reel time t under a cold open: frozen on `show`, then a rewind (eased) back to t */
export const coldTime = (t: number, c: ColdOpen | null | undefined): { time: number; on: boolean } => {
  if (!c || t >= c.at + c.dur) return { time: t, on: false };
  if (t < c.at) return { time: c.show, on: true };
  return { time: lerp(c.show, c.at + c.dur, easeInOut((t - c.at) / c.dur)), on: true }; };

type Phrase = { words: Word[]; s: number; e: number };
const phrasesOf = (vo: Vo): Phrase[] => { const out: Phrase[] = [];
  for (const L of vo.lines) { let cur: Word[] = [];
    const flush = () => { if (cur.length) out.push({ words: cur, s: cur[0].s - 0.04, e: cur[cur.length - 1].e + 0.3 }); cur = []; };
    for (const w of L.words) { cur.push(w); if (/[.,:;!?]$/.test(w.w) || cur.length >= 4) flush(); } flush(); }
  out.forEach((p, i) => { const n = out[i + 1]; if (n && p.e > n.s) p.e = n.s; }); return out; };

/** One short phrase at a time under the diagram (≤ 4 words), keywords in their highlight color. Readable with the sound off. */
export const Captions: React.FC<{ vo: Vo; y?: number }> = ({ vo, y = BAND.caption }) => {
  const phrases = useMemo(() => phrasesOf(vo), [vo]); const t = useCurrentFrame() / useVideoConfig().fps;
  const { slide, thumb, nocap } = getInputProps() as StillProps;
  if (thumb || nocap) return null;
  if (slide) { const L = vo.lines.find(l => l.id === slide.line); if (!L) throw new Error(`no line "${slide.line}"`);
    return <div style={{ position: 'absolute', top: y, left: SAFE.left, right: SAFE.left, textAlign: 'center', transform: 'translateY(-50%)',
      fontSize: TYPE.caption * 0.8, fontWeight: 800, letterSpacing: -1, lineHeight: 1.15, color: C.text }}>
      {L.words.map((w, i) => <span key={i} style={{ color: w.hl ? HL[w.hl] : undefined }}>{w.w}{i < L.words.length - 1 ? ' ' : ''}</span>)}</div>; }
  const p = phrases.find(p => t >= p.s && t < p.e); if (!p) return null; const k = enter(t, p.s, 0.12);
  return <div style={{ position: 'absolute', top: y, left: SAFE.left, right: SAFE.left, textAlign: 'center', opacity: k,
    transform: `translateY(-50%) scale(${0.95 + 0.05 * k})`, fontSize: TYPE.caption, fontWeight: 800, letterSpacing: -1.2, color: C.text,
    textShadow: '0 2px 18px rgba(3,6,16,0.9)' }}>
    {p.words.map((w, i) => <span key={i} style={{ color: w.hl ? HL[w.hl] : undefined }}>{w.w}{i < p.words.length - 1 ? ' ' : ''}</span>)}</div>; };

/** Small Memora mark in the lower-left corner, inside Instagram's safe area, for the whole teaching part. */
export const CornerMark: React.FC<{ until: number }> = ({ until }) => {
  const t = useCurrentFrame() / useVideoConfig().fps; const o = 0.72 * enter(t, 0.3, 0.5) * (1 - enter(t, until - 0.2, 0.3));
  const slide = !!(getInputProps() as StillProps).slide;   // stills are cropped to y 200…1550: sit inside that
  return <div style={{ position: 'absolute', left: SAFE.left, top: slide ? BAND.mark - 30 : BAND.mark, display: 'flex', alignItems: 'center', gap: 12, opacity: o,
    fontSize: 32, fontWeight: 600, color: C.textSoft }}><Img src={staticFile('logo.png')} style={{ width: 40, height: 40 }} />Memora</div>; };

/** The closing card: logo, the one line, the site. Starts at `at` (s), lasts to the end of the reel. */
export const EndCard: React.FC<{ at: number; line?: string }> = ({ at, line = 'Learn it. Then actually remember it.' }) => {
  const t = useCurrentFrame() / useVideoConfig().fps; if (t < at) return null; const k = enter(t, at, 0.45), k2 = enter(t, at + END_CARD_IN - 0.45, 0.45);
  return <AbsoluteFill style={{ background: `rgba(5,8,20,${0.94 * k})`, alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: 34 }}>
    <div style={{ opacity: k, transform: `scale(${0.9 + 0.1 * k})`, display: 'flex', alignItems: 'center', gap: 26, fontSize: 92, fontWeight: 700, color: C.text, letterSpacing: -2 }}>
      <Img src={staticFile('logo.png')} style={{ width: 112, height: 112 }} />Memora</div>
    <div style={{ opacity: k2, fontSize: 48, fontWeight: 600, color: C.textSoft, letterSpacing: -0.6 }}>{line}</div>
    <div style={{ opacity: k2, fontSize: 40, fontWeight: 700, backgroundImage: GRAD, WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent' }}>the-memora.com</div>
  </AbsoluteFill>; };

/** Outer wrapper for every teaching reel: the navy ground, Geist and Newsreader, the title block, the diagram (children),
 *  captions, corner mark, end card, the one-take voiceover once it exists (vo.audio), and optional synthesized sound effects
 *  (public/audio/<kind>.wav). `script`: script.json (title, kicker, subtitle, reveal text, series); `title` stands in for it
 *  on reels made before 2026-12-10. `coldOpen`: COLD_OPEN (FORMAT.md "The hook"): the scene plays its payoff picture under
 *  line 1, then rewinds. `endAt` = when the end card starts (s). The Memora backing track plays under everything
 *  (kit/Music.tsx), ducked under the voice, its final chord landing on the end card; music={false} leaves it out (only for a
 *  reel whose own sound must stand alone). */
export type Sfx = { at: number; kind: 'tick' | 'whoosh' | 'pop' | 'chime'; volume?: number };
export const TeachShell: React.FC<{ vo: Vo; script?: ScriptMeta; title?: string; reveal?: { at: number; text?: string }; endAt: number;
  coldOpen?: ColdOpen | null; sfx?: Sfx[]; music?: boolean; children: React.ReactNode }> =
  ({ vo, script, title, reveal, endAt, coldOpen: cold = null, sfx = [], music = true, children }) => {
  const { fps } = useVideoConfig(); const f = useCurrentFrame(); const t = f / fps;
  const fade = interpolate(t, [endAt - END_FADE, endAt], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const head = title ?? script?.title; if (!head) throw new Error('TeachShell: pass script={S} (script.json) or a title');
  const rv = reveal ? { at: reveal.at, text: reveal.text ?? script?.reveal ?? '' } : undefined;
  if (rv && !rv.text) throw new Error('TeachShell: the reveal has no text (script.json "reveal")');
  const ct = coldTime(t, cold);
  // under the hook the payoff picture leans in a little; the rewind settles it back
  const lean = cold ? (t < cold.at ? 1 + 0.035 * easeOut(t / cold.at) : 1 + 0.035 * (1 - easeInOut((t - cold.at) / cold.dur))) : 1;
  return <AbsoluteFill style={{ background: C.bg, fontFamily: FONT, color: C.text }}>
    <style>{`@font-face{font-family:Geist;src:url(${staticFile('geist.woff2')}) format('woff2');font-weight:100 900;}
@font-face{font-family:Newsreader;src:url(${staticFile('newsreader.woff2')}) format('woff2');font-weight:200 800;font-style:normal;}
@font-face{font-family:Newsreader;src:url(${staticFile('newsreader-italic.woff2')}) format('woff2');font-weight:200 800;font-style:italic;}`}</style>
    <Img src={staticFile(C.ground)} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }} />
    <AbsoluteFill style={{ opacity: fade }}>
      <AbsoluteFill style={{ transform: lean !== 1 ? `scale(${lean})` : undefined, transformOrigin: '50% 58%' }}>
        <Freeze frame={Math.round(ct.time * fps)} active={ct.on}>{children}</Freeze>
      </AbsoluteFill>
      {/* the title block is painted after the scene */}
      <Title text={head} reveal={rv} kicker={script?.kicker} subtitle={script?.subtitle} series={script?.series} />
      <Captions vo={vo} />
    </AbsoluteFill>
    <CornerMark until={endAt} />
    <EndCard at={endAt} />
    {vo.audio && <Sequence from={Math.round(vo.audio.at * fps)}><Audio src={staticFile(vo.audio.file)} /></Sequence>}
    {music && <MusicBed lines={vo.lines} anchor={endAt} />}
    {sfx.map((x, i) => <Sequence key={'sfx' + i} from={Math.round(x.at * fps)} durationInFrames={Math.round(1.5 * fps)}>
      <Audio src={staticFile(`audio/${x.kind}.wav`)} volume={x.volume ?? 0.25} /></Sequence>)}
  </AbsoluteFill>; };
