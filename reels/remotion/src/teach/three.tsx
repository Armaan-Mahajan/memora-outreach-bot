// The kit's 3D layer: lit solids for every reel (FORMAT.md "3D"). A reel never imports three.js; it uses these.
// <Stage3D> covers the stage band with a transparent WebGL canvas, the house lights and the glow; its camera is a pure
// function of time (cam3d.ts). Coordinates are plane units: a point (x, y, 0) is the plane value (x, y), z comes out of the
// screen. Sizes default from pixels through the plane's unit, so a solid looks the same weight on any plane.
// Rendered on the CPU by SwiftShader (plan.sh / stills.mjs pass gl 'swangle'). Determinism: geometry in useMemo, the camera
// set during render, no useFrame, no clocks.
import React, { createContext, useContext, useEffect, useMemo } from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { C } from './tokens';
import { STAGE3D, basis, camAt, momentK, momentProblem } from './cam3d';
import { weldNormals } from './mesh3d';
import { solidGeometry } from './geo3d';
import type { Cam, CamSpec, Moment, PlaneLike, V3 } from './cam3d';

const Unit = createContext(100);
const px = (n: number, unit: number) => n / unit;
/** The house glow on the 3D layer (true bloom doesn't survive Remotion's renderer; see docs/superpowers/specs). */
export const GLOW3D = 'drop-shadow(0 0 16px rgba(167,139,250,0.35)) drop-shadow(0 0 42px rgba(96,165,250,0.18))';

const CamRig: React.FC<{ c: Cam }> = ({ c }) => {
  const { camera } = useThree(); const cam = camera as THREE.PerspectiveCamera; const b = basis(c);
  cam.fov = c.fov; cam.aspect = STAGE3D.w / STAGE3D.h; cam.near = c.dist * 0.05; cam.far = c.dist * 4;
  cam.position.set(...b.pos); cam.up.set(...b.up); cam.lookAt(...c.target); cam.updateProjectionMatrix();
  return null; };

/** The 3D stage. `cam`: 'flat' (face-on, labels stay aligned) or an orbit { az, el, fov?, dist? | framing?, target? } or
 *  (t) => Cam. `moment`: the reel's one 3D moment ({ at, dur }, flat topics); `end`: END_AT, so it's over before the end card. */
export const Stage3D: React.FC<{ P: PlaneLike; cam?: CamSpec; moment?: Moment | null; end?: number; glow?: string; children: React.ReactNode }> =
  ({ P, cam = 'flat', moment = null, end = Infinity, glow = GLOW3D, children }) => {
  const t = useCurrentFrame() / useVideoConfig().fps;
  const bad = momentProblem(moment, end); if (bad) throw new Error(bad);   // stops check/render with the numbers
  const c = camAt(P, cam, t, moment, end);
  return <AbsoluteFill style={{ top: STAGE3D.top, height: STAGE3D.h, bottom: 'auto', filter: glow }}>
    <ThreeCanvas width={STAGE3D.w} height={STAGE3D.h} flat gl={{ antialias: true, alpha: true }}>
      <Unit.Provider value={P.unit}>
        <CamRig c={c} />
        <ambientLight intensity={0.55} />
        <directionalLight position={[-3, 4, 6]} intensity={2.0} color="#fff6e8" />
        <directionalLight position={[2, -3, 4]} intensity={0.45} />
        <directionalLight position={[4, -2, -5]} intensity={1.1} color={C.violetL} />
        {children}
      </Unit.Provider>
    </ThreeCanvas>
  </AbsoluteFill>; };

/** 0 → 1 → 0 across the moment: fade 2D labels with `opacity * (1 - useMoment(MOMENT, END_AT))`. */
export const useMoment = (m: Moment | null | undefined, end = Infinity) => momentK(useCurrentFrame() / useVideoConfig().fps, m, end);

/** Free a geometry's GPU buffers when it is replaced or unmounted: animated shapes rebuild their geometry every frame,
 *  and R3F only disposes objects it created itself, so without this a render's memory grows frame by frame. */
const useFreed = (geo: THREE.BufferGeometry | null) => useEffect(() => () => { geo?.dispose(); }, [geo]);

const Mat: React.FC<{ color: string; opacity: number; side?: THREE.Side; vertexColors?: boolean }> = ({ color, opacity, side, vertexColors }) =>
  // keyed on the fade so the material is rebuilt when it turns opaque: three keeps a material's transparent setup (no
  // depth writes, two-pass double-sided) after `transparent` flips, and a long render then draws the far side through
  <meshPhysicalMaterial key={opacity < 1 ? 'fade' : 'solid'} color={vertexColors ? '#ffffff' : color} vertexColors={vertexColors} roughness={0.34} metalness={0.05}
    clearcoat={0.6} clearcoatRoughness={0.25} transparent={opacity < 1} opacity={opacity} side={side ?? THREE.FrontSide} depthWrite={opacity >= 1} />;

/** A 2D outline (plane values) extruded into a lit slab with bevelled edges, centred on z = 0: the 3D Region/Sector.
 *  depth/bevel in px. */
export const Solid: React.FC<{ pts: [number, number][]; color?: string; depth?: number; bevel?: number; z?: number; opacity?: number }> =
  ({ pts, color = C.blueL, depth = 36, bevel = 5, z = 0, opacity = 1 }) => {
  const unit = useContext(Unit);
  const geo = useMemo(() => {
    if (pts.length < 3) return null;
    return solidGeometry(pts, px(depth, unit), px(bevel, unit)); }, [JSON.stringify(pts), depth, bevel, unit]);
  useFreed(geo);
  if (!geo || opacity <= 0) return null;
  return <mesh geometry={geo} position={[0, 0, z]}><Mat color={color} opacity={opacity} /></mesh>; };

/** A thick arrow from `from` to `to` (plane values) as a lit solid. width = shaft width in px. */
export const Arrow3D: React.FC<{ to: [number, number]; from?: [number, number]; color?: string; width?: number; depth?: number; z?: number; opacity?: number }> =
  ({ to, from = [0, 0], color = C.blueL, width = 70, depth = 36, z = 0, opacity = 1 }) => {
  const unit = useContext(Unit);
  const dx = to[0] - from[0], dy = to[1] - from[1], L = Math.hypot(dx, dy);
  if (L < px(30, unit) || opacity <= 0) return null;
  const ux = dx / L, uy = dy / L, w = px(width, unit) / 2, hw = w * 1.85, h = Math.min(w * 2, L * 0.4);
  const at = (a: number, b: number): [number, number] => [from[0] + ux * a - uy * b, from[1] + uy * a + ux * b];
  return <Solid pts={[at(0, -w), at(L - h, -w), at(L - h, -hw), at(L, 0), at(L - h, hw), at(L - h, w), at(0, w)]} color={color} depth={depth} z={z} opacity={opacity} />; };

/** A tube along a 3D path (plane units). r in px. */
export const Tube: React.FC<{ path: V3[]; r?: number; color?: string; opacity?: number }> = ({ path, r = 7, color = C.muted, opacity = 1 }) => {
  const unit = useContext(Unit);
  const geo = useMemo(() => {
    if (path.length < 2) return null;
    const curve = new THREE.CatmullRomCurve3(path.map(p => new THREE.Vector3(...p)), false, 'centripetal');
    return new THREE.TubeGeometry(curve, Math.max(16, path.length * 2), px(r, unit), 16, false); }, [JSON.stringify(path), r, unit]);
  useFreed(geo);
  if (!geo || opacity <= 0) return null;
  return <mesh geometry={geo}><Mat color={color} opacity={opacity} /></mesh>; };

/** A ball at a point (plane units). r in px. */
export const Ball: React.FC<{ at: V3; r?: number; color?: string; opacity?: number; glow?: boolean }> = ({ at, r = 20, color = C.text, opacity = 1, glow }) => {
  const unit = useContext(Unit);
  if (opacity <= 0) return null;
  return <mesh position={at}><sphereGeometry args={[px(r, unit), 32, 24]} />
    {glow ? <meshBasicMaterial color={color} transparent={opacity < 1} opacity={opacity} /> : <Mat color={color} opacity={opacity} />}</mesh>; };

/** A surface through a rows × cols grid of 3D points (plane units, from data.json), double-sided. `colors`: an optional
 *  colour per grid point (hex), blended across faces. */
export const Surface: React.FC<{ grid: V3[][]; color?: string; colors?: string[][]; opacity?: number }> = ({ grid, color = C.blueL, colors, opacity = 1 }) => {
  const geo = useMemo(() => {
    const R = grid.length, K = grid[0]?.length ?? 0; if (R < 2 || K < 2) return null;
    const pos: number[] = [], col: number[] = [], idx: number[] = []; const c = new THREE.Color();
    for (let i = 0; i < R; i++) for (let j = 0; j < K; j++) {
      pos.push(...grid[i][j]); if (colors) { c.set(colors[i][j]); col.push(c.r, c.g, c.b); } }
    for (let i = 0; i < R - 1; i++) for (let j = 0; j < K - 1; j++) {
      const a = i * K + j, b = a + K; idx.push(a, b, a + 1, b, b + 1, a + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    if (colors) g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    g.setIndex(idx); g.computeVertexNormals();
    weldNormals(pos, g.getAttribute('normal').array as Float32Array);   // seams (a closed or Möbius grid) shade smoothly
    return g; }, [JSON.stringify(grid), JSON.stringify(colors)]);
  useFreed(geo);
  if (!geo || opacity <= 0) return null;
  return <mesh geometry={geo}><Mat color={color} opacity={opacity} side={THREE.DoubleSide} vertexColors={!!colors} /></mesh>; };
