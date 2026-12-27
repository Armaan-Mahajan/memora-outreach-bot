// The still pictures of a reel: its cover, and the carousel (cover, planned slides, closer) at 1080 × 1350.
import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import { labelsAt } from '../scene/flat.ts';
import type { Scene } from '../scene/types.ts';
import { AMBER, EndWords, LILAC, Labels, Made, NIGHT, SANS, SERIF, SHADOW, Title } from './parts.tsx';
import { type Timed, useFonts } from './Reel.tsx';
import { marked } from './text.ts';

/** a slide shows the reel's 1080 x 1920 picture from this height down */
const FROM = 430, W = 1080, PAD = 64;
const Pic: React.FC<{ src: string; top?: number; soft?: number; light?: number }> = ({ src, top = -FROM, soft = 0, light = 1 }) => <Img src={staticFile(src)} style={{ position: 'absolute', left: 0, top, width: W, height: 1920, ...(soft ? { filter: `blur(${soft}px) brightness(${light})`, transform: 'scale(1.05)' } : {}) }} />;

const title = (R: Timed) => { const m = marked(R.hook); return { words: m.words, hot: (i: number) => m.hot[i] }; };

/** the reel's cover. The picture stands 150 px lower than in the reel, so the title has room above the subject; what is missing at the top is its mirror image. Instagram's grid shows y 240 … 1680. */
export const Cover: React.FC<{ R: Timed; pic: string }> = ({ R, pic }) => { if (!useFonts()) return null; const D = 150;
  return <AbsoluteFill style={{ background: '#223', overflow: 'hidden' }}><Pic src={pic} top={D} /><Img src={staticFile(pic)} style={{ position: 'absolute', left: 0, top: D - 1919, width: W, height: 1920, transform: 'scaleY(-1)' }} />
    <AbsoluteFill style={{ background: `linear-gradient(rgba(${NIGHT},.60), rgba(${NIGHT},.46) 27%, rgba(${NIGHT},0) 43%)` }} /><Title {...title(R)} size={150} top={262} room={960} /><Made y={1628} /></AbsoluteFill>; };

const Brand: React.FC<{ n: number; of: number }> = ({ n, of }) => <div style={{ position: 'absolute', left: PAD, right: PAD, top: 48, display: 'flex', alignItems: 'center', fontFamily: SANS, color: '#fff', textShadow: SHADOW }}><Img src={staticFile('logo.png')} style={{ width: 50, height: 50 }} /><span style={{ marginLeft: 12, fontSize: 36, fontWeight: 700, letterSpacing: -.8 }}>Memora</span>
  <span style={{ marginLeft: 'auto', padding: '7px 20px 8px', borderRadius: 99, background: `rgba(${NIGHT},.62)`, fontSize: 30, fontWeight: 650, textShadow: 'none', fontVariantNumeric: 'tabular-nums' }}>{n} / {of}</span></div>;
const Next: React.FC = () => <svg width={92} height={46} viewBox="0 0 92 46" style={{ filter: 'drop-shadow(0 2px 6px rgba(4,4,20,.7))' }}><path d="M4 23 H84 M64 5 L86 23 L64 41" fill="none" stroke="#fff" strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" /></svg>;
const Save: React.FC = () => <svg width={34} height={42} viewBox="0 0 34 42"><path d="M4 3 H30 V38 L17 28 L4 38 Z" fill="none" stroke={LILAC} strokeWidth={5} strokeLinejoin="round" /></svg>;

/** n: 1 = the cover, 2 … = plan.carousel, the last = the closer */
export const Slide: React.FC<{ R: Timed; scene: Scene; n: number; pic: string }> = ({ R, scene, n, pic }) => { if (!useFonts()) return null; const S = R.slides ?? [], of = S.length + 2, s = S[n - 2];
  if (n === of) return <AbsoluteFill style={{ background: '#112' }}><Pic src={pic} soft={14} light={.42} /><EndWords k={1} k2={1} /></AbsoluteFill>;
  if (n === 1) return <AbsoluteFill style={{ background: '#223', overflow: 'hidden' }}><Pic src={pic} top={-150} /><AbsoluteFill style={{ background: `linear-gradient(rgba(${NIGHT},.62), rgba(${NIGHT},.44) 26%, rgba(${NIGHT},0) 44%, rgba(${NIGHT},0) 84%, rgba(${NIGHT},.80) 97%)` }} /><Brand n={1} of={of} />
    <div style={{ position: 'absolute', left: PAD, right: PAD, top: 122 }}><Title {...title(R)} size={136} room={W - 2 * PAD} align="left" /></div>
    <div style={{ position: 'absolute', left: PAD, right: PAD, bottom: 34, display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontFamily: SANS, fontSize: 38, fontWeight: 650, color: LILAC, textShadow: SHADOW }}><span>Made with Memora · the-memora.com</span><Next /></div></AbsoluteFill>;
  if (s.recap) return <AbsoluteFill style={{ background: '#112' }}><Pic src={pic} soft={16} light={.36} /><Brand n={n} of={of} /><div style={{ position: 'absolute', left: PAD, right: PAD, top: 176, bottom: 70, display: 'flex', flexDirection: 'column', fontFamily: SANS, color: '#fff' }}>
    <div style={{ fontFamily: SERIF, fontWeight: 600, fontSize: 104, letterSpacing: -2.4, lineHeight: 1, color: AMBER, textShadow: SHADOW }}>{s.title}</div>
    <div style={{ flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'space-evenly', padding: '26px 0' }}>{s.recap.map((x, i) => <div key={i} style={{ display: 'flex', gap: 30, alignItems: 'flex-start' }}><span style={{ flex: 'none', width: 74, height: 74, borderRadius: 37, background: `rgba(${NIGHT},.6)`, border: `3px solid ${LILAC}`, color: LILAC, fontSize: 40, fontWeight: 750, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>{i + 1}</span><span style={{ fontSize: 55, fontWeight: 650, letterSpacing: -1.3, lineHeight: 1.16, paddingTop: 5, textShadow: SHADOW, textWrap: 'balance' } as React.CSSProperties}>{x}</span></div>)}</div>
    <div style={{ display: 'flex', alignItems: 'center', gap: 18, fontSize: 38, fontWeight: 600, color: LILAC }}><Save />Save this for later<span style={{ marginLeft: 'auto' }}><Next /></span></div></div></AbsoluteFill>;
  return <AbsoluteFill style={{ background: '#223' }}><Pic src={pic} /><AbsoluteFill style={{ background: `linear-gradient(rgba(${NIGHT},.35), rgba(${NIGHT},0) 16%, rgba(${NIGHT},0) 54%, rgba(${NIGHT},.84) 74%, rgba(${NIGHT},.93))` }} /><Labels marks={labelsAt(scene, R, s.t)} dy={-FROM} box={{ x0: 44, x1: 1036, y0: 120, y1: 900 }} /><Brand n={n} of={of} />
    <div style={{ position: 'absolute', left: PAD, right: PAD, bottom: 56 }}><Title words={s.title.split(' ')} size={84} room={W - 2 * PAD} most={2} align="left" /><div style={{ marginTop: 20, fontFamily: SANS, fontSize: 43, fontWeight: 500, lineHeight: 1.24, letterSpacing: -.7, color: 'rgba(255,255,255,.94)', textWrap: 'pretty', textShadow: SHADOW } as React.CSSProperties}>{s.text}</div></div></AbsoluteFill>; };
