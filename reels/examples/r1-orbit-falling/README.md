# r1-orbit-falling: the example teach reel

A complete plan folder in the new format (REELS-RUNBOOK.md "The reel"), written as the reference for the routine:

| File | What it is |
|---|---|
| `plan.json` | feature `course`, shape `build-up`, title block, timeline `hook → ask → turn → teach → outro`, 11 voice lines with ids |
| `capture.json` | the recording: the orbits prompt typed into Memora Agent, the outline, a flashcard from the course flipped, lesson 1.2 |
| `content/course.json` | the course the app "generates": *Orbits and Gravity*, 8 nodes, the first 3 written out |
| `compute.py` → `data.json` | every number and path the teach part shows: RK4 flights from 400 km at 3, 5, 6.5 and 7.7 km/s, gravity at 400 km (88.5% ≈ 90%, 8.7 m/s²), one lap 92 min; each claim is asserted |
| `Reel.tsx` | `<TeachReel>` around the 3D scene (Newton's cannon on a globe) and the two app windows |

How it was made here, and what differs from a routine run:

- **Footage.** This session could not record the demo app (no demo password), so `footage/make_footage.sh` cuts the app
  window out of the 2026-12-13 reel 1 ("Orbit isn't zero gravity", a real recording of the Agent building this course) and
  `footage/events.json` marks the cuts by hand. That footage was already zoomed, so the plan's `beats` keep the window wide.
  A routine run records `capture.json` instead.
- **Voice.** The render uses a silent stand-in voiceover timed at 2.4 words/s (the roster's measured pace), so the timings
  are estimates. A real take (`plan.sh voice r1-orbit-falling`) costs about 600 ElevenLabs characters and moves every
  beat to the real word times with no scene edits.

To check it like the routine does: `python3 compute.py`, then `plan/validate_plan.py`, `validate_content.py`,
`validate_capture.py` and `remotion/tools/lint_reel.py` on this folder.
