// r1-orbit-falling: "Orbit is falling". Hook (the full orbit, frozen) → Memora builds the course → Newton's cannon in 3D.
// Every path and number comes from compute.py (data.json): the shots are RK4 flights from 400 km at 3, 5, 6.5 and 7.7 km/s.
import React, { useMemo } from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { AppWindow, Seg, TEACH_WINDOW, TeachReel, teachVo } from '../../kit';
import type { Resolved } from '../../kit';
import { Ball, C, FONT, Halo, SERIF, Solid, Stage3D, Tube, beats, easeInOut, enter, lerp, move, orbitCam, project } from '../../teach';
import type { Cam, V3 } from '../../teach';
import D from './data.json';

const P = { cx: 540, cy: 835, unit: 300 };                 // 1 plane unit = the Earth's radius ≈ 300 px in the wide shot
const R0 = D.r0;                                            // the station's orbit, in Earth radii
const SHOTS = D.shots.map(s => s.path as V3[]);
const ring = (r: number, n = 120): V3[] => Array.from({ length: n + 1 }, (_, i) => [r * Math.sin((2 * Math.PI * i) / n), r * Math.cos((2 * Math.PI * i) / n), 0]);
const RING = ring(R0);
// the globe's lines: latitudes (tilted rings) and meridians, just off the surface, so the ball reads as the Earth
const GRID: V3[][] = [
  ...[-0.6, -0.3, 0, 0.3, 0.6].map(la => ring(Math.cos(la) * 1.004, 96).map(([x, y]): V3 => [x, Math.sin(la) * 1.004, y])),
  ...[0, 0.5, 1.0, 1.5, 2.0, 2.5].map(lo => ring(1.004, 96).map(([x, y]): V3 => [x * Math.cos(lo), y, x * Math.sin(lo)]))];
const WIDE = (t: number): Cam => orbitCam({ az: 0.22 * Math.sin(0.13 * t), el: 0.1, framing: 2.75, target: [0, 0.12, 0] });
const CLOSE = (t: number): Cam => orbitCam({ az: 0.3 + 0.04 * Math.sin(0.2 * t), el: 0.12, framing: 1.15, target: [0.28, 0.86, 0] });
const blend = (a: Cam, b: Cam, k: number): Cam => ({ target: [lerp(a.target[0], b.target[0], k), lerp(a.target[1], b.target[1], k), lerp(a.target[2], b.target[2], k)],
  az: lerp(a.az, b.az, k), el: lerp(a.el, b.el, k), fov: a.fov, dist: lerp(a.dist, b.dist, k) });

/** the part of a path flown by k (0–1), with its head */
const flown = (path: V3[], k: number): { pts: V3[]; head: V3 } => {
  const n = Math.max(2, Math.round(1 + k * (path.length - 1))); const pts = path.slice(0, n);
  return { pts, head: pts[pts.length - 1] }; };

const Label: React.FC<{ at: [number, number]; children: React.ReactNode; op: number; color?: string; size?: number }> = ({ at, children, op, color = C.text, size = 40 }) =>
  op <= 0 ? null : <div style={{ position: 'absolute', left: at[0], top: at[1], transform: 'translate(-50%, -50%)', opacity: op, fontFamily: FONT,
    fontSize: size, fontWeight: 650, color, letterSpacing: -0.5, whiteSpace: 'nowrap', textShadow: '0 2px 12px rgba(0,0,0,0.7)' }}>{children}</div>;

/** the payoff diagram on the ball: its sideways speed (violet) and gravity pulling it in (amber), at once */
const Arrows: React.FC<{ at: [number, number]; k: number }> = ({ at, k }) => {
  const head = (x: number, y: number, dx: number, dy: number) => `${x},${y} ${x - 26 * dx - 14 * dy},${y - 26 * dy + 14 * dx} ${x - 26 * dx + 14 * dy},${y - 26 * dy - 14 * dx}`;
  const vx = at[0] + 30 + 190 * k, gy = at[1] + 30 + 130 * k;
  return <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0, opacity: k, overflow: 'visible' }}>
    <line x1={at[0] + 30} y1={at[1]} x2={vx - 20} y2={at[1]} stroke={C.violetL} strokeWidth={10} strokeLinecap="round" />
    <polygon points={head(vx, at[1], 1, 0)} fill={C.violetL} />
    <line x1={at[0]} y1={at[1] + 30} x2={at[0]} y2={gy - 20} stroke={C.amber} strokeWidth={10} strokeLinecap="round" />
    <polygon points={head(at[0], gy, 0, 1)} fill={C.amber} />
    <text x={vx + 18} y={at[1] + 14} fill={C.violetL} fontFamily={FONT} fontSize={40} fontWeight={650}>{D.labels.v[3]}</text>
    <text x={at[0] + 22} y={gy + 6} fill={C.amber} fontFamily={FONT} fontSize={40} fontWeight={650}>falling</text>
  </svg>; };

const Scene: React.FC<{ R: Resolved }> = ({ R }) => {
  const t = useCurrentFrame() / useVideoConfig().fps;
  const B = useMemo(() => beats(teachVo(R)), [R]);
  // the camera: wide for the station, in close to the mountain for the slow shots, back out as the ground curves away
  const inK = move(t, B.line('cannon'), 1.4), outK = move(t, B.line('curve') - 0.2, 1.8);
  const cam = (tt: number) => blend(WIDE(tt), CLOSE(tt), inK * (1 - outK));
  const c = cam(t);
  // when each shot is fired and how long it flies (the orbit takes until just after the payoff line starts)
  const fire = [B.line('slow') + 0.9, B.line('faster') + 0.2, B.line('faster') + 1.1, B.word('fast', 'eight')];
  const fly = [1.3, 1.5, 1.9, B.line('payoff') + 0.6 - fire[3]];
  const k = fire.map((f, i) => easeInOut((t - f) / fly[i]));
  const pay = enter(t, B.line('payoff'), 0.6);
  const ringOp = enter(t, B.line('gravity'), 0.5) * (1 - 0.6 * enter(t, B.line('cannon'), 0.5));
  const station = 1 - enter(t, B.line('cannon') + 0.4, 0.4);
  const mount = enter(t, B.line('cannon'), 0.9);
  const ST: V3 = [-Math.sin(0.6) * R0, Math.cos(0.6) * R0, 0];
  const gOp = enter(t, B.word('gravity', 'ninety'), 0.4) * (1 - enter(t, B.line('cannon'), 0.4));
  const v = k.reduce((a, kk, i) => (t >= fire[i] ? i : a), -1);           // the shot being fired now
  const vOp = v >= 0 ? enter(t, fire[v] - 0.2, 0.3) * (1 - pay) : 0;
  const centre = project(c, [0, 0, 0]);
  return <AbsoluteFill>
    {pay > 0 && <Halo x={centre[0]} y={centre[1]} r={560} opacity={pay} />}
    <Stage3D P={P} cam={cam}>
      <Ball at={[0, 0, 0]} r={P.unit} color="#1e40af" />
      {GRID.map((g, i) => <Tube key={i} path={g} r={1.6} color={C.blueL} opacity={0.35} />)}
      <Tube path={RING} r={2.5} color={C.muted} opacity={ringOp} />
      {station > 0 && <Ball at={ST} r={9} color={C.text} opacity={station * enter(t, B.line('gravity'), 0.4)} glow />}
      {mount > 0 && <Solid pts={[[-0.09, 0.985], [-0.012, R0 - 0.004], [0.012, R0 - 0.004], [0.09, 0.985], [0, 0.97]]} color={C.violet} depth={30} bevel={3} opacity={mount} />}
      {mount > 0 && <Solid pts={[[-0.008, R0 - 0.006], [0.045, R0 + 0.004], [0.045, R0 + 0.016], [-0.008, R0 + 0.012]]} color={C.textSoft} depth={14} bevel={1} opacity={mount} />}
      {SHOTS.map((p, i) => {
        if (k[i] <= 0) return null;
        const { pts, head } = flown(p, k[i]);
        const last = i === SHOTS.length - 1;
        const later = i < SHOTS.length - 1 && t > fire[i + 1] ? 0.45 : 1;   // a landed shot steps back when the next is fired
        const col = last ? (pay > 0.5 ? C.amber : C.violetL) : C.blueL;
        return <React.Fragment key={i}>
          <Tube path={pts} r={last ? 6 : 4} color={col} opacity={later} />
          {(k[i] < 1 || last) && <Ball at={head} r={last ? 14 : 10} color={last && pay > 0.5 ? C.amber : C.text} glow />}
        </React.Fragment>; })}
    </Stage3D>
    <Label at={[project(c, ST)[0] - 20, project(c, ST)[1] - 120]} op={gOp} color={C.amber} size={60}>{D.labels.pct}</Label>
    <Label at={[project(c, ST)[0] - 20, project(c, ST)[1] - 60]} op={gOp} color={C.textSoft} size={36}>{`gravity · ${D.labels.g}`}</Label>
    <Label at={[project(c, ST)[0] + 150, project(c, ST)[1] + 10]} op={enter(t, B.line('gravity'), 0.5) * (1 - enter(t, B.line('cannon'), 0.4))} color={C.muted} size={34}>{D.labels.height}</Label>
    {v >= 0 && <Label at={[860, 1270]} op={vOp} color={v === 3 ? C.violetL : C.blueL} size={52}>{D.labels.v[v]}</Label>}
    {pay > 0 && <Arrows at={project(c, SHOTS[3][0])} k={pay} />}
    {pay > 0 && <Label at={[540, 1270]} op={pay} color={C.amber} size={44}><span style={{ fontFamily: SERIF, fontStyle: 'italic' }}>{`one lap: ${D.lap_min} minutes`}</span></Label>}
  </AbsoluteFill>; };

const Reel: React.FC<{ R: Resolved }> = ({ R }) => {
  const B = beats(teachVo(R));
  const win = { ...TEACH_WINDOW, cursor: false, url: 'the-memora.com/agent' };
  return <TeachReel R={R} scene={<Scene R={R} />} show={B.line('payoff') + 1.3} reveal={{ at: B.line('payoff') }}>
    <Seg R={R} id="ask"><AppWindow R={R} id="ask" layout={win} /></Seg>
    <Seg R={R} id="turn"><AppWindow R={R} id="turn" layout={win} /></Seg>
  </TeachReel>; };
export default Reel;
