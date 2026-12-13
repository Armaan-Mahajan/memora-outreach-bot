import type { Ev, Regions, Beat } from '../director';
/** One piece of the reel timeline, in reel seconds. Footage segments play clip time [clipIn, clipOut], `rate`× fast when the plan capped their length. */
export type Segment = { id: string; kind: 'scene' | 'footage'; start: number; end: number; clipIn?: number; clipOut?: number; rate?: number };
export type Word = { w: string; s: number; e: number };
export type VoLine = { /** plan line id (teach reels: the teach kit finds timings by it) */ id?: string; at: number; dur: number; file: string; text: string; words: Word[]; /** plan: what's on screen while it's spoken */ shows?: string };
/** Everything a generated reel needs, produced by tools/resolve_plan.py from the plan + the real recording. */
export type Resolved = {
  slug: string; dur: number; hold: number;
  segments: Segment[];
  footage: { clip: string; events: { events: Ev[] }; regions: Regions; beats: Beat[]; clipDur: number };
  /** recording events mapped onto the reel clock: "click:generate", "results_open", … → reel seconds (only events inside footage segments) */
  marks: Record<string, number>;
  vo: { lines: VoLine[] }; voDir: string;
  /** teach reels: the title block (plan kicker / title / subtitle; reveal = the answer the title swaps to) */
  meta?: { title: string; kicker?: string; subtitle?: string; reveal?: string };
  /** thumbnail frames (reel seconds, always app footage), rendered by tools/stills.mjs with inputProps.thumb = their name (captions and run progress hidden) */
  thumbs?: { name: string; t: number; seg: string; /** the hook, laid over this frame on the cover only */ title?: string }[];
};
