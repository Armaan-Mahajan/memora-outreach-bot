// What a scene is made of. A reel's scene.ts exports `scene`: one entry per shot of plan.json, each a camera and a draw().
import type { Axis, Ease, Frame, P2, Turn, V3 } from './math.ts';
export type { Axis, Ease, Frame, P2, Turn, V3 };

export type Cam = { pos: V3; look: V3; fov: number; roll?: number; up?: V3 };

/** The moment a shot is drawn at. Everything in a scene is worked out from it: nothing remembers the frame before. */
export type S = {
  /** seconds since the shot began */ t: number;
  /** 0 → 1 through the shot */ k: number;
  /** seconds into the reel */ T: number;
  /** the shot's length, seconds */ dur: number;
  /** beats of the music since the reel began: Math.floor(s.beat) counts them, s.beat % 1 is how far into one */ beat: number;
  /** seconds since the voice began this word (below 0: not yet). n: which time, if it is said more than once */ said: (word: string, n?: number) => number;
  /** 0 → 1 over `sec` seconds from the start of a word */ on: (word: string, sec?: number, ease?: Ease, n?: number) => number;
  /** seconds since a line of the script began */ line: (id: string) => number;
  /** how long that line lasts, seconds: talk: chat(s.line('ha'), s.long('ha')) */ long: (id: string) => number;
  /** the length of the reel, seconds: s.T - s.reel is the time before the start of the next round */ reel: number;
  /** the same moment as clay people see it: twelve steps a second. draw: (g, { step: s }) => … for a shot with people */ readonly step: S;
};

export type Mat = 'matte' | 'plastic' | 'metal' | 'steel' | 'chrome' | 'brass' | 'gold' | 'copper' | 'wood' | 'paper' | 'stone' | 'glass' | 'rubber' | 'water' | 'ice' | 'glow' | 'clay';
/** 'steel', 'plastic red', 'wood', '#ff3b22', or the long form. A colour is a name of the palette (COLORS) or #rrggbb. */
export type Look = string | { mat?: Mat; color?: string; opacity?: number; /** how much light it gives off, 0 … 3 */ glow?: number; rough?: number };

export type LabelOpts = { /** 0 → 1: appears */ k?: number; /** which side of the point, px away */ side?: 'up' | 'down' | 'left' | 'right' | 'on'; gap?: number; size?: number; color?: string; /** a small second line */ sub?: string; /** a dark plate behind it (default yes) */ plate?: boolean };
export type DimOpts = { k?: number; color?: string; size?: number; /** px to the side of the line the text stands */ off?: number };
export type TraceOpts = { k?: number; color?: string; width?: number; dash?: boolean; close?: boolean };
export type Paint = (c: CanvasRenderingContext2D, w: number, h: number) => void;
export type Planet = 'earth' | 'moon' | 'mars' | 'jupiter' | 'saturn' | 'sun';
export type Mood = { /** 0 day of the place … 1 almost night: glowing things stand out */ dark?: number; /** a colour the light leans to, and how much */ tint?: string; lean?: number;
  /** one extra lamp */ lamp?: { at: V3; color?: string; k?: number }; /** hides the place's own ground or things (space, inside a body) */ bare?: boolean };

/** What a shot draws with. y is up, the ground (or table top) is y = 0, the subject stands at the origin, about 6 units tall. */
export interface Draw {
  /** a ball; r as [x, y, z] makes an egg */ ball(at: V3, r: number | V3, look?: Look): void;
  /** a round stick from a to b */ rod(a: V3, b: V3, r: number, look?: Look): void;
  /** the same with round ends */ pill(a: V3, b: V3, r: number, look?: Look): void;
  /** a block with softened edges; at is its middle */ box(at: V3, size: V3, look?: Look, turn?: Turn): void;
  /** a hoop, thick is the radius of its wire; axis is the way it faces (up) */ ring(at: V3, r: number, thick: number, look?: Look, axis?: V3): void;
  /** a coin h thick, at its middle; hole: radius cut out of it */ disc(at: V3, r: number, h: number, look?: Look, axis?: V3, hole?: number): void;
  cone(base: V3, tip: V3, r: number, look?: Look): void;
  arrow(a: V3, b: V3, r: number, look?: Look): void;
  /** a bent round tube through points */ tube(pts: V3[], r: number, look?: Look, closed?: boolean): void;
  /** an outline [x, z] with a thickness, lying on y = 0 */ slab(outline: P2[], h: number, look?: Look, holes?: P2[][]): void;
  /** a curved surface: f(u, v) with u and v from 0 to 1 */ sheet(f: (u: number, v: number) => V3, look?: Look, n?: [number, number]): void;
  /** a solid piece from a distance function (key: what it depends on) */ sculpt(key: string, d: (x: number, y: number, z: number) => number, tint: (x: number, y: number, z: number) => [number, number, number], lo: V3, hi: V3, step: number, look?: Look): void;
  /** a profile [radius, height] turned about the y axis, like on a lathe */ turned(profile: P2[], look?: Look): void;
  /** any shape with flat faces: points and, per face, the numbers of its corners */ solid(pts: V3[], faces: number[][], look?: Look): void;
  /** many balls at once */ dots(pts: V3[], r: number | number[], look?: Look, colors?: string[]): void;
  /** a line of light */ beam(a: V3, b: V3, width: number, color?: string, k?: number): void;
  /** a soft blob of light */ glow(at: V3, r: number, color?: string, k?: number): void;
  /** a picture painted on a canvas (key: a name for it; put what changes into the key), standing upright unless turned; lit: takes the place's light */
  card(at: V3, w: number, h: number, key: string, paint: Paint, o?: { turn?: Turn; lit?: boolean; opacity?: number; px?: number }): void;
  planet(name: Planet, at: V3, r: number, o?: { /** degrees */ spin?: number; tilt?: number; /** way to the sun */ sun?: V3 }): void;
  /** everything drawn inside is moved, turned and sized together */ group(f: Frame, fn: () => void): void;
  mood(m: Mood): void;
  /** text at a point */ label(text: string, at: V3, o?: LabelOpts): void;
  /** a measured length between two points */ dim(a: V3, b: V3, text: string, o?: DimOpts): void;
  /** a bright line drawn over the picture */ trace(pts: V3[], o?: TraceOpts): void;
}

export type Shot = { cam: (s: S) => Cam; draw: (g: Draw, s: S) => void; /** in-between moments averaged per frame, when things (not the camera) move fast: up to 5 */ blur?: number; /** how much the hand-held camera breathes: 1 */ hand?: number };
export type Scene = Record<string, Shot>;

export type Word = { w: string; s: number; e: number; /** a key word: amber in the captions */ key?: boolean };
export type Line = { id: string; at: number; dur: number; text?: string; file?: string; words: Word[] };
/** a story's captions are big and low; those of every other reel stand at the top, under the title's place */
export const low = (R: { kind?: string; shape?: string | null }) => R.kind === 'story' || R.shape === 'story';
export type Resolved = { slug: string; kind: 'app' | 'line' | 'music' | 'story' | 'education'; /** 'story': people in a scene; its captions are big and low */ shape?: string | null; dur: number; bpm: number; /** when it comes; in a reel that runs round it never does */ end_card: number; /** the end runs into the first frame */ loop?: boolean; lines: Line[]; shots: { id: string; place: string; at: number; end: number }[] };
