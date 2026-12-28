// (Freeze 0 + trimBefore picks one frame of the recording: the frame number itself is capped at the reel's length.)
// The app part of a reel: the real app, recorded, in a browser window over the softened picture, with the automatic camera (director.ts).
import React, { useMemo } from 'react';
import { Freeze, OffthreadVideo, interpolate, staticFile } from 'remotion';
import { type Beat, type Ev, PAGE, type Regions, direct, played } from './director.ts';
import { io, out3, prog } from '../scene/math.ts';

/** resolved.json's app part. at/end: when the window is there; from/to: the piece of the recording; rate: how much faster it plays; view: the camera's own rules (plan.json) */
export type App = { at: number; end: number; clip: string; from: number; to: number; rate: number; length: number; events: Ev[]; view?: { regions?: Regions; beats?: Beat[]; /** the recording has a camera and a pointer of its own */ still?: boolean; cursor?: boolean; url?: string } };
const FPS = 30, W = 960, MID = 924, TALL = 850, BAR = 56, RAD = 26, LINE = 'rgba(255,255,255,.16)';
const AGENT: Regions = { dialog: { x: 170, y: 32, w: 980, h: 796 }, outline: { x: 190, y: 90, w: 640, h: 430 }, toast: { x: 900, y: 16, w: 404, h: 110 }, results: { x: 330, y: 150, w: 660, h: 640 } };
const Arrow: React.FC<{ size: number }> = ({ size }) => <svg width={size * .72} height={size} viewBox="0 0 18 25" style={{ overflow: 'visible', filter: 'drop-shadow(0 2px 3px rgba(0,0,0,.55))' }}><path d="M1.5 1.5 L1.5 19.2 L6.1 15.0 L9.3 22.6 L12.3 21.3 L9.2 13.9 L15.4 13.9 Z" fill="#fff" stroke="#0b0b0f" strokeWidth="1.4" strokeLinejoin="round" /></svg>;
/** 0 … 1 while the window is on screen */
export const open = (a: App | undefined, t: number) => a ? out3(prog(t, a.at, a.at + .34)) * (1 - io(prog(t, a.end - .24, a.end))) : 0;

const Inside: React.FC<{ a: App; t: number }> = ({ a, t }) => {
  const t0 = a.events.find(e => e.type === 'rec_start')!.t, still = a.view?.still, D = useMemo(() => direct(still ? a.events.filter(e => e.type === 'rec_start') : played(a.events, t0, a.rate, a.to), { ...AGENT, ...a.view?.regions }, { w: W, hMax: TALL }, FPS, t0, a.from / a.rate + (a.end - a.at) + 3, a.view?.beats ?? []), [a]);
  const clip = Math.min(a.to, a.length - .08, a.from + Math.max(0, t - a.at) * a.rate), now = a.from / a.rate + Math.max(0, t - a.at), i = Math.max(0, Math.min(D.cam.length - 1, Math.round(now * FPS))), cam = D.cam[i], cur = D.cursor[i], h = cam.h, top = MID - h / 2 + BAR / 2, X = (1080 - W) / 2, tx = W / 2 - cam.cx * cam.s, ty = h / 2 - cam.cy * cam.s;
  const rip = D.ripples.find(r => now >= r.t && now < r.t + .45), q = rip ? (now - rip.t) / .45 : 0, rr = 10 + 38 * (1 - Math.pow(1 - q, 3)), spd = a.events.filter(e => e.type === 'speed'), end = a.events[a.events.length - 1].t;
  const quick = a.rate > 1.2 ? interpolate(t, [a.at + .2, a.at + .4, a.at + (a.to - a.from) / a.rate - .1, a.at + (a.to - a.from) / a.rate + .2], [0, 1, 1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 0;
  const chip = Math.max(quick, ...spd.flatMap((e, n) => (e.F ?? 1) > 1 ? [[e.t - t0, Math.max(e.t + .3, spd[n + 1]?.t ?? end) - t0]] : []).map(([p, r]) => interpolate(clip, [p - .15, p + .15, r - .1, r + .2], [0, 1, 1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })));
  return <>
    <div style={{ position: 'absolute', left: X, top: top - BAR, width: W, height: h + BAR, borderRadius: RAD, boxShadow: '0 30px 90px rgba(0,0,0,.6), 0 6px 20px rgba(0,0,0,.45)' }} />
    <div style={{ position: 'absolute', left: X, top: top - BAR, width: W, height: BAR + 1, borderRadius: `${RAD}px ${RAD}px 0 0`, background: '#1c1c22', boxShadow: `0 0 0 1.5px ${LINE}`, display: 'flex', alignItems: 'center', padding: '0 24px', gap: 11, boxSizing: 'border-box' }}>
      {['#ff5f57', '#febc2e', '#28c840'].map(c => <div key={c} style={{ width: 16, height: 16, borderRadius: 8, background: c }} />)}
      <div style={{ margin: '0 auto', padding: '6px 30px 7px', borderRadius: 11, background: '#2b2b33', color: '#dcdce2', fontSize: 25, fontWeight: 500 }}>{a.view?.url ?? 'the-memora.com'}</div><div style={{ width: 70 }} /></div>
    <div style={{ position: 'absolute', left: X, top, width: W, height: h, borderRadius: `0 0 ${RAD}px ${RAD}px`, overflow: 'hidden', background: '#000', boxShadow: `0 0 0 1.5px ${LINE}` }}>
      <div style={{ position: 'absolute', left: 0, top: 0, width: PAGE.w * 2, height: PAGE.h * 2, transformOrigin: '0 0', transform: `translate(${tx}px, ${ty}px) scale(${cam.s / 2})` }}><Freeze frame={0}><OffthreadVideo src={staticFile(a.clip)} trimBefore={Math.round(clip * FPS)} style={{ width: PAGE.w * 2, height: PAGE.h * 2 }} muted /></Freeze></div>
      {rip && <div style={{ position: 'absolute', left: rip.x * cam.s + tx - rr, top: rip.y * cam.s + ty - rr, width: 2 * rr, height: 2 * rr, borderRadius: '50%', border: '3px solid #a78bfa', background: '#a78bfa22', opacity: .85 * (1 - q) }} />}
      {!still && a.view?.cursor !== false && <div style={{ position: 'absolute', left: cur.x * cam.s + tx - 2, top: cur.y * cam.s + ty - 2, opacity: cur.opacity }}><Arrow size={38 * Math.pow(cam.s / 1.3, .35) * (cur.press ? .82 : 1)} /></div>}
    </div>
    {chip > 0 && <div style={{ position: 'absolute', top: top + h + 18, right: X + 6, opacity: chip, padding: '9px 20px 10px', borderRadius: 99, background: 'rgba(14,14,20,.86)', border: `1.5px solid ${LINE}`, color: '#fff', fontSize: 27, fontWeight: 600 }}>▸▸ Sped up</div>}</>; };

export const AppWindow: React.FC<{ a: App; t: number }> = ({ a, t }) => { const k = open(a, t); if (k <= 0) return null;
  return <div style={{ position: 'absolute', inset: 0, fontFamily: 'Geist, sans-serif', opacity: Math.min(1, k * 1.6), transform: `translateY(${(1 - k) * 120}px) scale(${.94 + .06 * k})`, transformOrigin: `540px ${MID}px` }}><Inside a={a} t={t} /></div>; };
