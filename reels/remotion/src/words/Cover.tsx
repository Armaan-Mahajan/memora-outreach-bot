// The reel's cover, a still at 1080 × 1920.
import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import { Made, NIGHT, Title } from './parts.tsx';
import { type Timed, useFonts } from './Reel.tsx';
import { marked } from './text.ts';

const W = 1080;
const title = (R: Timed) => { const m = marked(R.hook); return { words: m.words, hot: (i: number) => m.hot[i] }; };

/** the reel's cover. The picture stands 150 px lower than in the reel, so the title has room above the subject; what is missing at the top is its mirror image. Instagram's grid shows y 240 … 1680. */
export const Cover: React.FC<{ R: Timed; pic: string }> = ({ R, pic }) => { if (!useFonts()) return null; const D = 150;
  return <AbsoluteFill style={{ background: '#223', overflow: 'hidden' }}><Img src={staticFile(pic)} style={{ position: 'absolute', left: 0, top: D, width: W, height: 1920 }} /><Img src={staticFile(pic)} style={{ position: 'absolute', left: 0, top: D - 1919, width: W, height: 1920, transform: 'scaleY(-1)' }} />
    <AbsoluteFill style={{ background: `linear-gradient(rgba(${NIGHT},.60), rgba(${NIGHT},.46) 27%, rgba(${NIGHT},0) 43%)` }} /><Title {...title(R)} size={150} top={262} room={960} />{!R.loop && <Made y={1628} />}</AbsoluteFill>; };
