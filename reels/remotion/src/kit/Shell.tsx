import React from 'react';
import { AbsoluteFill, getInputProps, staticFile } from 'remotion';
import type { Resolved } from './types';
import { C, FONT } from './tokens';
import { Captions } from './Captions';
import { ReelAudio } from './Audio';
/**
 * Outer wrapper every generated reel uses: black ground, Geist, voiceover + music + app sound effects, and captions.
 * captions={false} hides them (only if the reel shows the spoken words some other way, e.g. kinetic type).
 */
export const ReelShell: React.FC<{ R: Resolved; children: React.ReactNode; captions?: false | { y?: number; variant?: 'pill' | 'lower' };
  sfx?: { at: number; kind: 'click' | 'key' | 'done' | 'whoosh'; volume?: number }[] }> = ({ R, children, captions = {}, sfx }) => (
  <AbsoluteFill style={{ background: C.bg, fontFamily: FONT, color: C.text }}>
    <style>{`@font-face{font-family:Geist;src:url(${staticFile('geist.woff2')}) format('woff2');font-weight:100 900;}`}</style>
    {children}
    {captions !== false && <Captions R={R} {...captions} />}
    <CoverTitle R={R} />
    <ReelAudio R={R} sfx={sfx} />
  </AbsoluteFill>);

/** On the cover only (tools/stills.mjs sets inputProps.thumb to the thumbnail's name): the hook over the app footage, at the
 *  top of Instagram's 3:4 grid crop (y 240–1680), on a dark panel so it reads over any screen. Never in the video itself. */
const CoverTitle: React.FC<{ R: Resolved }> = ({ R }) => {
  const name = getInputProps().thumb; if (!name) return null;
  const title = R.thumbs?.find(th => th.name === name)?.title; if (!title) return null;
  const size = title.length <= 34 ? 76 : title.length <= 60 ? 64 : 54;
  return <>
    <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: 640, background: 'linear-gradient(180deg, rgba(0,0,0,0.85) 45%, rgba(0,0,0,0))' }} />
    <div style={{ position: 'absolute', top: 282, left: 60, right: 60, display: 'flex', justifyContent: 'center' }}>
      <div style={{ maxWidth: 960, padding: '20px 34px', borderRadius: 26, background: 'rgba(10,10,12,0.88)', border: `2px solid ${C.violet}`,
        textAlign: 'center', fontSize: size, fontWeight: 750, letterSpacing: -1.4, lineHeight: 1.1, color: C.text }}>{title}</div></div>
  </>; };
