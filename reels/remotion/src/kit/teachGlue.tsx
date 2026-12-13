// Teach reels (REELS-RUNBOOK.md "The reel"): the learning bot's look and scene kit (../teach, a copy of
// memora-teaching-bot's kit) around the real app. One wrapper, <TeachReel>, puts the parts together on the reel clock:
//   hook   the teach scene FROZEN at `show` (its payoff picture), the claim title block, line 1      (cold open, cover)
//   ask…   the app footage (the reel's own <Seg> + <AppWindow layout={TEACH_WINDOW}> children); the title steps aside
//   teach* the teach scene, running on the reel clock: beats(teachVo(R)) gives every line's real time
//   outro  the end card: Memora, the line, the-memora.com
// Scene code is the learning bot's: a component that reads useCurrentFrame() and draws with ../../teach. It is rendered at
// the top of the reel (never inside a <Seg>), so its frame is the reel's frame and its beats are reel seconds.
import React, { useMemo } from 'react';
import { AbsoluteFill, Freeze, Img, getInputProps, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { C as TC, FONT as TFONT, BAND, SAFE } from '../teach/tokens';
import { enter, easeOut } from '../teach/motion';
import { Captions as TeachCaptions, CornerMark, EndCard, Title, END_FADE } from '../teach/chrome';
import type { Vo } from '../teach/types';
import type { Resolved, Segment } from './types';
import type { WindowLayout } from './AppWindow';
import { seg } from './timeline';
import { ReelAudio } from './Audio';

/** The voiceover as the teach kit reads it: line ids (B.line('<id>')), reel seconds. Lines without an id get "_<n>". */
export const teachVo = (R: Resolved): Vo => {
  const lines = R.vo.lines.map((l, i) => ({ id: l.id ?? `_${i + 1}`, at: l.at, dur: l.dur, text: l.text, words: l.words }));
  const last = lines[lines.length - 1];
  return { source: 'elevenlabs', lines, end: last ? last.at + last.dur : 0 }; };

/** Where the app footage sits in a teach reel: between the title band and the captions (y ≈ 470–1330). */
export const TEACH_WINDOW: WindowLayout = { w: 960, midY: 900, hMax: 860 };

/** The parts of a teach reel's timeline, by segment id: hook, the app part (ask… up to the first teach), teach*, outro. */
export const teachParts = (R: Resolved) => {
  const teach = R.segments.filter(s => /^teach/.test(s.id));
  if (!teach.length) throw new Error('teach reel: the timeline has no "teach" segment');
  return { hook: seg(R, 'hook'), outro: seg(R, 'outro'), teach, teachStart: teach[0].start, teachEnd: teach[teach.length - 1].end }; };

const Chip: React.FC = () => <div style={{ position: 'absolute', left: 0, right: 0, top: BAND.caption - 34, display: 'flex', justifyContent: 'center' }}>
  <div style={{ display: 'flex', alignItems: 'center', gap: 16, padding: '14px 30px', borderRadius: 40, background: 'rgba(7,11,24,0.82)',
    border: `2px solid ${TC.violetL}66`, fontSize: 36, fontWeight: 650, color: TC.text, letterSpacing: -0.4 }}>
    <Img src={staticFile('logo.png')} style={{ width: 46, height: 46 }} />Made with Memora</div></div>;

/**
 * The whole teach reel around its parts. `scene`: the teach scene element (<Scene />). `show`: the reel time (s) of its payoff
 * picture: the hook and the cover show the scene frozen there, so it must be inside the teach part. `reveal.at`: when the
 * title swaps to the answer (R.meta.reveal). children: the app part, i.e. <Seg R={R} id="ask"><AppWindow R={R} id="ask"
 * layout={TEACH_WINDOW} /></Seg> and the same for "turn". `sfx`: extra sounds (the app's clicks and keys play on their own).
 */
export const TeachReel: React.FC<{ R: Resolved; scene: React.ReactNode; show: number; reveal?: { at: number };
  endLine?: string; sfx?: { at: number; kind: 'click' | 'key' | 'done' | 'whoosh'; volume?: number }[]; children?: React.ReactNode }> =
  ({ R, scene, show, reveal, endLine = 'Sign up free. Learn anything this way.', sfx, children }) => {
  const { fps } = useVideoConfig(); const t = useCurrentFrame() / fps;
  const meta = R.meta; if (!meta) throw new Error('teach reel: resolved.json has no meta (plan kicker / title / subtitle)');
  const { hook, outro, teachStart, teachEnd } = teachParts(R);
  if (!(show >= teachStart && show <= teachEnd - 0.3))
    throw new Error(`TeachReel: show (${show.toFixed(2)} s) must be the payoff picture, inside the teach part (${teachStart.toFixed(2)}–${teachEnd.toFixed(2)} s)`);
  if (reveal && !meta.reveal) throw new Error('TeachReel: reveal given but the plan has no "reveal" text');
  const vo = useMemo(() => teachVo(R), [R]);
  const thumb = !!getInputProps().thumb;
  const inHook = t < hook.end;
  // the scene: the payoff picture under the hook (leaning in a little), gone while the app is on, the story in the teach part
  const sceneOp = inHook ? 1 - enter(t, hook.end - 0.3, 0.3) : enter(t, teachStart, 0.35);
  const lean = inHook ? 1 + 0.035 * easeOut(t / hook.end) : 1;
  // the title block steps aside for the app (it would sit on the window) and comes back for the teach part
  const titleOp = 1 - enter(t, hook.end - 0.25, 0.3) * (1 - enter(t, teachStart - 0.1, 0.35));
  const fade = 1 - enter(t, outro.start - END_FADE, END_FADE);
  return <AbsoluteFill style={{ background: TC.bg, fontFamily: TFONT, color: TC.text }}>
    <style>{`@font-face{font-family:Geist;src:url(${staticFile('geist.woff2')}) format('woff2');font-weight:100 900;}
@font-face{font-family:Newsreader;src:url(${staticFile('newsreader.woff2')}) format('woff2');font-weight:200 800;font-style:normal;}
@font-face{font-family:Newsreader;src:url(${staticFile('newsreader-italic.woff2')}) format('woff2');font-weight:200 800;font-style:italic;}`}</style>
    <Img src={staticFile(TC.ground)} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }} />
    <AbsoluteFill style={{ opacity: fade }}>
      {sceneOp > 0 && <AbsoluteFill style={{ opacity: sceneOp, transform: lean !== 1 ? `scale(${lean})` : undefined, transformOrigin: '50% 58%' }}>
        <Freeze frame={Math.round(show * fps)} active={inHook}>{scene}</Freeze>
      </AbsoluteFill>}
      {children}
      {titleOp > 0 && <div style={{ position: 'absolute', inset: 0, opacity: titleOp }}>
        <Title text={meta.title} kicker={meta.kicker} subtitle={meta.subtitle} reveal={reveal && meta.reveal ? { at: reveal.at, text: meta.reveal } : undefined} /></div>}
      <TeachCaptions vo={vo} />
    </AbsoluteFill>
    {!thumb && <CornerMark until={outro.start} />}
    {thumb && <Chip />}
    <EndCard at={outro.start} line={endLine} />
    <ReelAudio R={R} sfx={sfx} />
  </AbsoluteFill>; };

export type { Segment };
export { SAFE as TEACH_SAFE };
