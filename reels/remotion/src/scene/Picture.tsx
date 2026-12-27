// The drawing pass: one composition whose frames are the moments it is asked for (ts), at whatever size. tools/draw.mjs drives it.
import React, { useLayoutEffect, useRef, useState } from 'react';
import { AbsoluteFill, Composition, cancelRender, continueRender, delayRender, staticFile, useCurrentFrame } from 'remotion';
import { type Stage, makeStage } from './gl.ts';
import type { Resolved, Scene } from './types.ts';

type Props = { ts: number[]; w: number; h: number; samples?: number; log?: boolean };
let fonts: Promise<unknown> | null = null;
/** painted cards (g.card) use the same letters as the captions */
const loadFonts = () => fonts ??= Promise.all([['Geist', 'geist.woff2', { weight: '100 900' }], ['Newsreader', 'newsreader.woff2', { weight: '200 800' }]].map(([name, file, o]) =>
  new FontFace(name as string, `url(${staticFile(file as string)}) format('woff2')`, o as FontFaceDescriptors).load().then(f => document.fonts.add(f))));

const view = (scene: Scene, R: Resolved): React.FC<Props> => ({ ts, w, h, samples, log }) => {
  const f = useCurrentFrame(), ref = useRef<HTMLCanvasElement>(null), [stage] = useState<Stage>(() => makeStage(staticFile, w, h));
  useLayoutEffect(() => { const wait = delayRender(`picture ${f} (${ts[f]} s)`, { timeoutInMilliseconds: 240000 }), c = ref.current!.getContext('2d')!, t0 = performance.now();
    loadFonts().then(() => stage.draw(scene, R, ts[f], c, samples)).then(n => { if (log) console.log(`frame ${f} at ${ts[f].toFixed(2)}: ${Math.round(performance.now() - t0)} ms, ${n} sample(s)`); continueRender(wait); }).catch(cancelRender); }, [f, stage]);
  return <AbsoluteFill style={{ background: '#000' }}><canvas ref={ref} width={w} height={h} style={{ width: w, height: h }} /></AbsoluteFill>; };

/** the root component of a drawing pass (tools/draw.mjs writes the entry file that registers it) */
export const picture = (scene: Scene, R: Resolved): React.FC => { const View = view(scene, R);
  return () => <Composition id="picture" component={View as unknown as React.FC<Record<string, unknown>>} fps={30} width={720} height={1280} durationInFrames={1} defaultProps={{ ts: [0], w: 720, h: 1280 }}
    calculateMetadata={({ props }) => { const p = props as unknown as Props; return { durationInFrames: p.ts.length, width: p.w, height: p.h }; }} />; };
