/** One spoken word with its time in reel seconds. From ElevenLabs' character alignment, or estimated until the voiceover exists. */
export type Word = { w: string; s: number; e: number; hl?: 'accent' | 'brand' | 'wrong' };
/** One line of the script. `id` is what scene code keys its beats to: beat('flip') = when that line starts. */
export type VoLine = { id: string; at: number; dur: number; text: string; words: Word[]; file?: string };
export type Vo = { source: 'estimate' | 'elevenlabs'; lines: VoLine[]; end: number;
  /** the one-take audio (public/<file>), placed at `at` s; only once the real voice exists */
  audio?: { file: string; at: number }; voice?: string; model?: string };
/** Input props for still renders (tools/stills.mjs): `slide` shows the whole of a line as the caption instead of the
 *  current 4-word phrase, for carousel slides and single images. `thumb` is the cover / Shorts thumbnail: the hook title
 *  (never the answer) placed inside Instagram's 3:4 grid crop, no caption. */
/** nocap: the same frame without captions, for tools/caption_check.py (stills only; never in a delivered file) */
export type StillProps = { slide?: { line: string }; thumb?: boolean; nocap?: boolean };
/** A span of reel time where the shell is mid-animation (the title swapping to the answer, the stage fading into the end
 *  card). A still taken inside one catches two states at once, so tools/stills.mjs refuses those frames. */
/** 'moment': the reel's one 3D moment (the camera off flat, labels hidden; FORMAT.md "3D"). */
/** 'cold': the cold open rewinding from the payoff picture to the start of the story (FORMAT.md "The hook"). */
export type Window = { kind: 'title' | 'end' | 'moment' | 'cold'; from: number; to: number };
/** The cold open: line 1 plays over the scene frozen at `show` (its payoff picture); at `at` it rewinds over `dur` s to the
 *  scene's own time and the story runs from there. Made by kit coldOpen(vo, show). */
export type ColdOpen = { show: number; at: number; dur: number };
/** What the shell reads from script.json: the title block (FORMAT.md "The look") and the series part, if any. */
export type ScriptMeta = { title: string; kicker?: string; subtitle?: string; reveal?: string;
  series?: { id: string; name?: string; part: number; of: number } };
