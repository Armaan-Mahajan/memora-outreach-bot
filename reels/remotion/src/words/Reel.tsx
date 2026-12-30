// The words pass: everything that is not the 3D picture, at 1080 × 1920 over the finished picture. tools/words.mjs drives it.
import React, { useLayoutEffect, useMemo, useState } from 'react';
import { AbsoluteFill, Composition, Img, OffthreadVideo, cancelRender, continueRender, delayRender, staticFile, useCurrentFrame } from 'remotion';
import { labelsAt } from '../scene/flat.ts';
import { out3, prog } from '../scene/math.ts';
import type { Resolved, Scene } from '../scene/types.ts';
import { type App, AppWindow, open } from './AppWindow.tsx';
import { Caption, EndWords, Hook, Labels, Made, Say, Shout, YouKnow, endOf, loadFonts } from './parts.tsx';
import { Cover } from './Cover.tsx';
import { captions, isYou } from './text.ts';

/** plain: no mark at the bottom */
export type Timed = Resolved & { hook: string; app?: App; plain?: boolean };
/** bg: a film under public/ whose frames are the reel's; or ts + pics: these moments over these pictures */
type Props = { bg?: string; ts?: number[]; pics?: string[]; pic?: string };
export const useFonts = () => { const [wait] = useState(() => delayRender('fonts')), [ok, set] = useState(false); useLayoutEffect(() => { loadFonts().then(() => { set(true); continueRender(wait); }).catch(cancelRender); }, []); return ok; };

export const Words: React.FC<Props & { scene: Scene; R: Timed }> = ({ scene, R, bg, ts, pics }) => {
  const f = useCurrentFrame(), t = ts ? ts[f] : f / 30, ready = useFonts(), caps = useMemo(() => captions(R), [R]); if (!ready) return null;
  const E = R.end_card, story = R.shape === 'story' || !!R.loop, music = R.kind === 'music', end = t >= E, first = R.lines[0], you = R.kind === 'line' ? R.lines.find(isYou) : undefined, app = open(R.app, t), k = out3(prog(t, E, E + .3)), k2 = out3(prog(t, E + .12, E + .45));
  const i = caps.findIndex(c => t >= c.s && t < c.e), c = i >= 0 && !end ? caps[i] : null, hookEnd = music ? R.lines[1].words[0].s : Math.min(first.words[first.words.length - 1].e + .4, R.lines[1].words[0].s - .04), next = you && R.lines[R.lines.indexOf(you) + 1], youEnd = you ? Math.min(you.words[you.words.length - 1].e + .35, next!.words[0].s - .06, E) : 0;
  const soft = Math.max(app * 7, k * 11), light = 1 - .25 * app - .5 * k, pic: React.CSSProperties = { position: 'absolute', width: 1080, height: 1920, ...(soft > .1 ? { filter: `blur(${soft.toFixed(1)}px) brightness(${light.toFixed(3)})`, transform: `scale(${1 + soft * .0025})` } : {}) };
  return <AbsoluteFill style={{ background: '#223', overflow: 'hidden' }}>
    {ts ? pics?.[f] && <Img src={staticFile(pics[f])} style={pic} /> : bg && <OffthreadVideo src={staticFile(bg)} style={pic} muted />}
    <AbsoluteFill style={{ background: 'linear-gradient(rgba(6,6,24,.46), rgba(6,6,24,.22) 22%, rgba(6,6,24,0) 34%)', opacity: R.plain || R.loop ? 0 : story ? .35 : 1 }} />
    {!end && app < .5 && <div style={{ opacity: 1 - 2 * app }}><Labels marks={labelsAt(scene, R, t)} /></div>}
    {R.app && <AppWindow a={R.app} t={t} />}
    {music && t < hookEnd && <Say words={first.words} t={t + 9} pop={t} />}{!story && !music && <Hook line={first} until={hookEnd} t={t} />}{you && <YouKnow line={you} until={youEnd} t={t} />}{c && story && <Shout c={c} t={t} />}{c && music && <Say words={c.words} t={t} />}{c && !story && !music && <Caption c={c} t={t} top={c.line === you?.id ? 326 : 268} />}
    {!R.plain && !R.loop && <Made o={1 - prog(t, E - .1, E + .05)} />}{end && <EndWords k={k} k2={k2} line={endOf(R)} t={t} dy={-40} />}
  </AbsoluteFill>; };

/** the root component of a words pass (tools/words.mjs writes the entry file that registers it) */
export const words = (scene: Scene, R: Timed): React.FC => { const W = (p: Props) => <Words {...p} scene={scene} R={R} />, C = (p: Props) => <Cover R={R} pic={p.pic!} />;
  return () => <><Composition id="words" component={W as React.FC<Record<string, unknown>>} fps={30} width={1080} height={1920} durationInFrames={1} defaultProps={{}} calculateMetadata={({ props }) => ({ durationInFrames: (props as Props).ts?.length ?? Math.ceil(R.dur * 30 - 1e-6) })} />
    <Composition id="cover" component={C as React.FC<Record<string, unknown>>} fps={30} width={1080} height={1920} durationInFrames={1} defaultProps={{}} /></>; };
