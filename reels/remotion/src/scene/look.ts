// How things look, in a few words: 'steel', 'plastic red', '#ff3b22', or { mat, color, opacity, glow, rough }.
import type { Look, Mat } from './types.ts';

/** the palette: strong colours that hold up against real settings. A picture uses two or three of them. */
export const COLORS = {
  white: '#f4f1ea', cream: '#f3e2c0', sand: '#d8b88a', brown: '#8a5a34', black: '#17181c', ink: '#101733', grey: '#8b90a0', silver: '#c9ccd6',
  red: '#ff3b22', orange: '#ff8420', amber: '#ffb31f', yellow: '#ffd84a', green: '#22b867', leaf: '#4c9a3b', teal: '#12b8b4', blue: '#2f7bff', sky: '#6fc3ff', navy: '#1d2a6b',
  violet: '#7a55f0', lilac: '#b9a4ff', pink: '#ff5fa2', skin: '#e0a884', blood: '#b3202a' } as const;
export type Color = keyof typeof COLORS;

/** each material's own colour, how rough and how metallic it is */
export const MATS: Record<Mat, { color: string; rough: number; metal: number; opacity?: number; env?: number; map?: 'wood' | 'stone' }> = {
  matte: { color: '#d9dbe2', rough: .85, metal: 0 }, plastic: { color: '#f4f1ea', rough: .36, metal: 0, env: 1.1 }, rubber: { color: '#ffb31f', rough: .6, metal: 0 },
  metal: { color: '#aab0bd', rough: .42, metal: 1, env: 1.2 }, steel: { color: '#c9ccd6', rough: .3, metal: .9, env: 1.2 }, chrome: { color: '#eef1f6', rough: .07, metal: 1, env: 1.3 },
  brass: { color: '#e9b65c', rough: .30, metal: 1, env: 2 }, gold: { color: '#ffcb62', rough: .2, metal: 1, env: 2 }, copper: { color: '#e79468', rough: .3, metal: 1, env: 1.8 },
  wood: { color: '#ffdca6', rough: .6, metal: 0, map: 'wood' }, stone: { color: '#c9c6c2', rough: .88, metal: 0, map: 'stone' }, paper: { color: '#f8f3e8', rough: .92, metal: 0 },
  glass: { color: '#dff1ff', rough: .04, metal: 0, opacity: .16, env: 1.6 }, water: { color: '#3f9fe8', rough: .06, metal: 0, opacity: .5, env: 1.4 }, ice: { color: '#cfeaff', rough: .22, metal: 0, opacity: .6, env: 1.3 },
  clay: { color: '#d9dbe2', rough: .6, metal: 0, env: 1.05 },
  glow: { color: '#ffc23d', rough: 1, metal: 0 } };

export type Skin = { mat: Mat; color: string; opacity: number; glow: number; rough: number };
const own = (o: object, k: string) => Object.prototype.hasOwnProperty.call(o, k);
export const color = (c: string): string => { if (own(COLORS, c)) return COLORS[c as Color]; if (/^#[0-9a-f]{6}$/i.test(c)) return c; throw new Error(`scene: "${c}" is neither a material nor a colour. Materials: ${Object.keys(MATS).join(', ')}. Colours: #rrggbb or ${Object.keys(COLORS).join(', ')}`); };
export const skin = (l: Look | undefined, usual: Mat = 'plastic'): Skin => {
  const o = typeof l === 'string' ? l.split(/\s+/).filter(Boolean).reduce((a, w) => own(MATS, w) ? { ...a, mat: w as Mat } : { ...a, color: color(w) }, {} as Exclude<Look, string>) : l ?? {};
  if (o.mat && !own(MATS, o.mat)) throw new Error(`scene: "${o.mat}" is not a material. Use one of: ${Object.keys(MATS).join(', ')}`);
  const mat = o.mat ?? usual, m = MATS[mat];
  return { mat, color: o.color ? color(o.color) : m.color, opacity: Math.max(0, Math.min(1, o.opacity ?? m.opacity ?? 1)), glow: o.glow ?? 0, rough: o.rough ?? m.rough }; };
