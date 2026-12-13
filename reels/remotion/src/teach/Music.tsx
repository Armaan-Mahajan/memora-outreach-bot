import React from 'react';
import { Audio, Sequence, staticFile, useVideoConfig } from 'remotion';
/**
 * The Memora backing track under every reel: "Second Derivative" (ElevenLabs Music, 2:37, 74 BPM, E minor, beatless neo-soul).
 * The same file and component live in memora-outreach-bot (reels/remotion/src/kit/Music.tsx); keep them identical apart from LEVELS.
 *
 * Placement: the track's last chord (CADENCE, 142.77 s into the file: an Em chord that rings out for ~14 s) lands on `anchor`, the moment
 * the end card / outro arrives, so every reel ends on the same chord: the sonic logo. The reel therefore starts partway
 * into the track; it is one steady groove (loudness range 4.7 LU), so any start point works. Fades in over FADE_IN.
 *
 * Levels (linear gain on the file, which is mastered at -13.5 LUFS; ElevenLabs voice lines sit around -25 LUFS):
 * `speaking` while any voice line is playing (±DUCK_PAD), `gap` between lines, ramping over RAMP. The final loudnorm
 * moves the whole mix together, so these set the music-to-voice balance (outreach uses about 18 dB under the voice
 * while it speaks and 10 dB in the gaps; teaching sits a little lower, below).
 */
export const MUSIC = { file: 'music/second-derivative.mp3', CADENCE: 142.77, FADE_IN: 0.8, FADE_OUT: 0.6, RAMP: 0.3, DUCK_PAD: 0.15 };
const LEVELS = { speaking: 0.025, gap: 0.056 };   // a touch lower than outreach: about 20 dB under the voice, 13 dB in the gaps
export const MusicBed: React.FC<{ lines: { at: number; dur: number }[]; anchor: number }> = ({ lines, anchor }) => {
  const { fps, durationInFrames } = useVideoConfig(); const end = durationInFrames / fps;
  const offset = MUSIC.CADENCE - anchor;                        // track time at reel t = 0 (negative: the reel is longer than the cadence)
  const ramp = (x: number) => Math.min(1, Math.max(0, x));
  const duck = (t: number) => { let d = 0;                       // 0 = gap level, 1 = fully ducked; smooth ramps either side of each line
    for (const l of lines) d = Math.max(d, Math.min(ramp((t - (l.at - MUSIC.DUCK_PAD - MUSIC.RAMP)) / MUSIC.RAMP), ramp((l.at + l.dur + MUSIC.DUCK_PAD + MUSIC.RAMP - t) / MUSIC.RAMP)));
    return d; };
  const vol = (t: number) => (LEVELS.gap + (LEVELS.speaking - LEVELS.gap) * duck(t))
    * ramp((t - Math.max(0, -offset)) / MUSIC.FADE_IN) * ramp((end - t) / MUSIC.FADE_OUT);
  const from = Math.max(0, Math.round(-offset * fps));
  return <Sequence from={from} name="music">
    <Audio src={staticFile(MUSIC.file)} trimBefore={Math.max(0, Math.round(offset * fps))} volume={f => vol((f + from) / fps)} />
  </Sequence>; };
