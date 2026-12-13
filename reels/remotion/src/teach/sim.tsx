// Physics-simulation helpers. The simulation itself runs in compute.py (checked against closed forms); the scene only
// plays its samples back. Playback speed is always honest: slow motion is labelled with <SpeedTag>.
import React from 'react';
import { C, FONT } from './tokens';
import type { Plane } from './math';

/** Samples exported by compute.py at `hz` per simulated second: rows [x, y, ...extra]. The last row may be the exact
 *  finish (off the hz grid), so pass its time as `tEnd`: from then on the last row holds. */
export const sampleAt = (rows: number[][], hz: number, t: number, tEnd?: number): number[] => {
  if (t <= 0) return rows[0];
  const end = tEnd ?? (rows.length - 1) / hz;
  if (t >= end) return rows[rows.length - 1];
  const i = Math.floor(t * hz), last = rows.length - 1;
  const t0 = i / hz, t1 = i + 1 === last ? end : (i + 1) / hz;
  const a = rows[Math.min(i, last)], b = rows[Math.min(i + 1, last)], k = Math.max(0, Math.min(1, (t - t0) / (t1 - t0)));
  return a.map((v, j) => v + (b[j] - v) * k); };

/** A polyline in plane values (a track, a trajectory). `reveal` 0→1 draws it from its start. */
export const Path: React.FC<{ P: Plane; pts: number[][]; color?: string; width?: number; reveal?: number; opacity?: number; dashed?: boolean }> =
  ({ P, pts, color = C.blueL, width = 7, reveal = 1, opacity = 1, dashed }) => {
  if (reveal <= 0 || pts.length < 2) return null;
  const n = Math.max(2, Math.ceil(pts.length * Math.min(1, reveal)));
  const d = pts.slice(0, n).map(([x, y], i) => `${i ? 'L' : 'M'}${P.x(x).toFixed(1)},${P.y(y).toFixed(1)}`).join(' ');
  return <path d={d} fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeLinejoin="round" opacity={opacity}
    strokeDasharray={dashed ? '4 16' : undefined} filter="url(#glowSoft)" />; };

const FRACTION: Record<number, string> = { 2: '½', 3: '⅓', 4: '¼', 5: '⅕', 6: '⅙', 8: '⅛', 10: '⅒' };
/** "⅛ speed" (or "real speed"): shown whenever simulated motion is slowed down. `slow` = how many times slower. */
export const SpeedTag: React.FC<{ slow: number; x: number; y: number; opacity?: number; align?: 'left' | 'right' }> = ({ slow, x, y, opacity = 1, align = 'right' }) => {
  if (!(slow in FRACTION) && slow !== 1) throw new Error(`SpeedTag: no label for 1/${slow} speed`);
  return <div style={{ position: 'absolute', top: y, ...(align === 'right' ? { right: 1080 - x } : { left: x }), opacity, padding: '8px 22px',
    borderRadius: 999, border: `2px solid ${C.line}`, background: 'rgba(0,0,0,0.7)', color: C.textSoft, fontFamily: FONT, fontSize: 32, fontWeight: 700 }}>
    {slow === 1 ? 'real speed' : `${FRACTION[slow]} speed`}</div>; };
