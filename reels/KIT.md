# KIT — writing a teach reel

Every outreach reel is a teach reel (REELS-RUNBOOK.md "The reel"): hook → ask Memora → the app generates → turn → teach →
outro. The hook and the teach part use the learning bot's kit (`../../teach`, a copy of memora-teaching-bot's kit kept in
step by `remotion/tools/sync_teach.sh`); the app part is the real recording. `reels/examples/r1-orbit-falling/` is a
complete example of every file below.

A planned reel is a folder `~/reels-run/plans/<slug>/`:

| File | What it is |
|---|---|
| `plan.json` | feature, topic, shape, title block, length, timeline, voiceover |
| `compute.py` → `data.json` | every number and every path or shape the teach part shows, computed and asserted (see Accuracy) |
| `capture.json` | the recording script the runner plays against the demo app (APP-MAP.md has the pages and selectors) |
| `content/*.json` | what the app "generates" on camera: `course.json`, `quiz.json` or `flashcards.json`, matching `feature` |
| `Reel.tsx` (+ any `./*.tsx`) | the reel's own Remotion code: `<TeachReel>` around a 3D teach scene and the app windows |

`plan.sh validate <slug>` runs `compute.py` and checks all of it offline in seconds. Run it after every edit.

## plan.json
```json
{
 "slug": "r1-orbit-falling",               // = folder name; starts with the assigned reel number r<n>-
 "feature": "course",                      // course | quiz | flashcards (the assigned one)
 "shape": "build-up",                      // the assigned shape (see Shapes)
 "topic": {"slug": "<assigned topic slug>", "topic": "Orbits: falling, not floating", "subject": "Physics", "level": "upper"},
 "seconds": [38, 45],                      // inside 35-45; the final length must land inside
 "kicker": "Orbits",                       // the title block: a small caps topic word,
 "title": "Orbit is *falling*",            //   a claim (never a question; *word* is the highlight),
 "subtitle": "you just keep missing the ground",   // an italic line under it,
 "reveal": "Falling, *forever*",           //   and what the title becomes at the payoff (optional)
 "timeline": [
  {"id": "hook",  "kind": "scene", "dur": "fit", "min": 3},       // "fit": as long as its lines need (+0.6 s), at least min
  {"id": "ask",   "kind": "footage", "from": "rec_start", "to": "card_open", "max": 7},   // the app generating; max = at most 7 s
  {"id": "turn",  "kind": "footage", "from": "card_open", "to": "rec_end"},               // one thing from what it generated
  {"id": "teach", "kind": "scene", "dur": "fit"},                 // the lesson; more teach_… scenes may follow
  {"id": "outro", "kind": "scene", "dur": 3}
 ],
 "thumbnail": {"seg": "hook", "at": 0.5},  // the cover: a hook or teach frame (see Thumbnail)
 "beats": [{"ev": "click:card", "region": "WIDE"}],   // optional camera framing for the footage (see Beats)
 "vo": {"voice": "Justin Case", "tone": "matter-of-fact", "lines": [
   {"id": "hook",   "text": "Astronauts in orbit aren't floating. They're falling, the whole time.", "at": "seg:hook+0.3", "shows": "…"},
   {"id": "ask",    "text": "So I asked Memora to teach me orbits.", "at": "seg:ask+0.2", "shows": "…"},
   {"id": "turn",   "text": "Now that I've learnt it from Memora, let me take you through it.", "at": "seg:turn+0.1", "shows": "…"},
   {"id": "gravity","text": "Up at the space station, gravity is still about ninety percent as strong.", "at": "seg:teach+0.3", "shows": "…"},
   {"id": "cannon", "text": "Picture a cannon on a mountain that high, firing sideways.", "at": "next", "shows": "…"},
   {"id": "payoff", "text": "So it's falling, and it never lands. That's an orbit.", "at": "next", "shows": "…"}
   // "id": required, lowercase, unique: the scene times itself by it (B.line('cannon')).
   // "at": "seg:<id>+s" (seconds into a segment), "ev:<anchor>" (a recording moment), or "next" (0.15 s after the line before)
   // "shows" (required): what is on screen while the line is spoken, specifically (see Narrate the screen)
 ]}
}
```
`validate` (plan/teach_rules.py) holds the reel to the format:
- the timeline is `hook`, optional `ask_…` scenes, `ask` (footage), `turn` (footage), one or more `teach…` scenes, `outro`;
- line 1 is in the hook and is a claim, not a question; the title is a claim too;
- an `ask` line asks Memora in the first person ("I asked Memora…"), and the `turn` line names Memora;
- the line with id `payoff` is in the teach part and calls back to line 1 or the title (shares its key words);
- every number said outside the ask and turn lines is in `data.json` and in `content/` (spelled-out numbers count);
- 5-20 lines, ≤ 1000 characters, 35-45 s; the shape's own check (see Shapes).

**Anchors** name a moment in the recording: `rec_start`, `rec_end`, any `mark` you put on a capture step, or `click:<as>`;
then optional `#n` (n-th occurrence) and `+s`/`-s`. `resolve_plan.py` lists the known anchors when one is wrong.
**`max`** caps a footage segment's length: a longer slice plays faster to fit (frames dropped, up to 6×; beyond that `check`
fails: record that stretch faster with `speed` instead). The app part is a bridge: keep `ask` + `turn` to about 12-16 s.

## Accuracy: compute.py
`compute.py` (plain Python 3, standard library only) works out every number the reel says or shows and every path, curve or
shape the teach scene draws, **asserts each claim** (`sys.exit` with the claim on failure) and writes `data.json` next to
itself. `plan.sh validate` runs it first; a failed assert stops the plan. The scene imports `./data.json` and draws from it;
it never hard-codes a number, a coordinate list or a label with a number in it. Round the way the voice says it ("about
ninety percent" → assert `round(x, -1) == 90`) and keep the exact value beside it. Write each claim as one line in
`data["claims"]`, so the fact-check subagent can read what was checked.

**Narrate the screen.** Every voice line is about what the viewer sees **while it's spoken**: in the app part, the thing
just typed, the outline that just appeared, the card that just flipped; in the teach part, the shape that just moved, the
number that just appeared, said specifically ("it split photosynthesis into nine lessons", not
"it builds a whole course"). Never a line about how useful the app is, how the viewer will feel, or what it "helps you" do.
Each line's `"shows"` says what's on screen then; `check` renders a frame 60% through every line (`line-<n>.jpg`, `lines.jpg`)
and lists them beside the `shows` (`lines.txt`). In stage 6 each frame must show what its line and `shows` say.

**How it should sound.** Said, not written: one student who knows the app cold, showing another something on their laptop.
Mostly short sentences, some very short ("Wait.", "Nine lessons."), the odd longer one; contractions; first person where
it fits; plain words. Aim for a median of about five words a sentence, with half the sentences five words or fewer and the
longest under twenty. Read every line out loud. `validate` runs `plan/voice_lint.py` on the lines (and the hook) and refuses what makes a script read as
LLM-made:
- contrast framing: "not just X", "it's not X, it's Y";
- set-ups and reveals: "here's the thing", "the best part?", "the result? …", "honestly?", "but wait", "get this";
- stock openers and presenter filler: "ever wondered", "did you know", "let's dive in", "let's break it down";
- buzzwords and ad copy: unlock, game-changer, level up, seamless, effortless, "study smarter", "whether you're…", "no more…";
- benefit claims instead of the screen: "saves you hours", "makes studying easier", "helps you remember", "so you can", "in seconds", "instantly";
- slogan triplets ("Fast, simple, free.") and slogan fragments ("One prompt. A whole course.");
- dashes and colons in spoken lines (two sentences instead), more than one "!";
- even rhythm: six or more sentences all about the same length, or none of 4 words or fewer.
When it flags a line, rewrite the line the way you'd say it; a synonym for the flagged word is the same habit.

**Attitude.** Deadpan and knowledgeable: the friend who has seen every study hack, knows exactly what this app does, and
says the impressive part as if it were routine. Calm and certain, never gushing; the surprise comes from what's on screen,
not the voice. Dry rather than sarcastic, and quietly unimpressed by the situation: exam season, cramming, the textbook,
the syllabus, making flashcards by hand, rereading the same page, study-hack hype. What that sounds like:
- **Ask, then answer flat.** A real question, then the answer in one to three words, no build-up: "How many lessons?
  Nine." / "Which ones did it bring back? The two I got wrong."
- **Understate.** Say what just happened on screen in the plainest words available and stop. No "insane", no "crazy",
  no "mind-blowing".
- **Use the exact numbers.** Read out the real numbers on screen, one at a time, instead of "loads" or "a whole course":
  "Twelve cards. Three due today. One I keep missing."
- **One exact detail.** Name the specific thing on screen (the term, the question, the score), not a summary of it.
- **Let the app act.** A dry line can treat the app as if it did it on purpose: "It retired the cards I already knew.
  Finally, something with standards."
- **Pause before the flat answer**, not after the joke: `[short pause]` on the answer line is usually enough.

A few lines it fits:
- "Nine lessons on photosynthesis. My textbook gave it two pages and a diagram."
- "Twelve cards. That's twelve more than I was going to make."
- "It marked me wrong. Fair enough."
- "I could write these out by hand. I could also not."
- "It's free. Sign up, or keep rereading the same page."
- "I typed one line. It came back with nine lessons."
- "Rereading your notes for the fourth time. Bold strategy."
- "It retired the cards I already knew. Finally, something with standards."
Limits, because the audience is 13–18 and every word goes out on Memora's account:
- **Two or three dry lines a reel**, and the hook can be one. The rest narrates the screen plainly, and the dry lines must
  narrate it too (the thing on screen is what they're dry about).
- **Tease the habit, never the person.** "Bold strategy" about rereading is fine; mocking the viewer, a person, a teacher,
  a school, an exam board or another product is not (no names, no brands).
  Never mean, no swearing, no slurs, nothing about bodies, money worries or mental health.
- **Cynical about the grind, never about learning**: no "school is pointless", no "you'll fail anyway", no hopelessness.
- **Jokes don't make claims.** Nothing about what Memora does beyond what's on screen, and no invented facts or numbers
  (the textbook line is a shrug, not a statistic). The content rules below still apply word for word.
- In the teach part the dryness is about the idea, never the facts: understate the surprising result and let the picture
  do the work. The voice ends on the payoff; the sign-up line is on the end card.

**Tone.** One tone for the entire reel. The voiceover is spoken as one take, and the plan names its tone once, as
`vo.tone`: `matter-of-fact` (the default), `deadpan`, `dry` or `flat`. The voice is told it once, at the start of the
take, and keeps it for every line; the dryness comes from the words, not from changing how a line is said. So no line
carries its own delivery tag (`[sarcastic]`, `[deadpan]`, `[sighs]` … in a line are refused by `validate`); the only tags
allowed inside a line are `[pause]` and `[short pause]`, for the beat before a flat answer. Pick the tone that suits the
whole script, say which in the report, and if Armaan hears the tone overacted, change `vo.tone` and re-voice
(`plan.sh voice <slug>`). Tags are never shown or counted: captions, timing, word counts and the history drop them.

**Shapes.** `history.py assign` gives each reel a shape (least recently used first, none repeated on a day) and a fallback
`shape_alt`. They are the learning bot's shapes, and they shape the **teach** part; hook, ask and turn stay as above.

| shape | the arc of the teach part | `validate` checks |
|---|---|---|
| `puzzle` | Pose the question the picture answers, then let the picture answer it. | the first or second teach line ends with "?" |
| `build-up` | Build the idea in small steps, each one a change on screen, to the payoff. | — |
| `wrong-guess` | Say the tempting wrong answer first, show why it fails, then the right one. | a teach line in the first half marks it `~wrong~` |
| `picture-first` | Show the picture almost alone first, then explain what you just saw. | the first two teach lines ≤ 12 words together |
| `backwards` | Start from the result and work back to why. | — |

**Voice**: 5-20 lines, ≤ 1000 characters, every line with an `id`. **Budget 2.4 words per second** (the roster voices on
eleven_v4 measure 2.4-2.6); `validate` prints each line's estimate and refuses a script that leaves under ~6 s of the reel
without words (the app's own moments and the outro need them): at 35-45 s that is about **70-90 words in all**, so the
teach part gets one idea and the few lines that land it. Time the teach lines with `"next"` and the teach scene grows
to fit them (`"dur": "fit"`), so the picture and the voice never fight over length.

**Thumbnail**: one frame is the Instagram cover **and** the YouTube Shorts thumbnail: the **payoff picture** with the title
block, exactly as the hook shows it (the hook is the teach scene frozen at `show`), plus a "Made with Memora" chip.
`"thumbnail": {"seg": "hook", "at": 0.5}` is the usual pick; a `teach…` frame is allowed when a moment there says more
(`validate` refuses footage frames). `check` renders it at 1080×1920 without captions (`thumbnail.jpg`).
- Make the payoff picture worth a cover: the whole idea in one frame (the orbit closed and glowing, the shape complete,
  the arrows that explain it), big, high-contrast, not an empty stage or a half-built shape.
- Instagram's grid crops the cover to **3:4** (y 240–1680): keep text between y 260 and 1660 (`plan/thumb_check.py`).
- In stage 6, look at `thumbnail.jpg` and `thumbnail-grid.jpg`: title readable at grid size, the picture readable on its own.

**Beats** (optional): the automatic camera frames typing (a read-zoom on the field, released 0.7 s after the typing ends unless
another shot takes over), the Agent flow, and results pages. In the Agent flow the outline and the build are framed as the
**whole dialog** (every node in view), and a course is shown **full-page**; it zooms in only for a flashcard or quiz used
inside a lesson — clicks whose `as` contains `card`, `flip`, `quiz`, `option`, `answer`, `check` or `mcq` — and goes back to
full-page 1.6 s after the last one. Held shots are perfectly still (no slow push-in). Everything else stays wide; add a beat to frame something it
wouldn't (a results panel, a chart, a card). `region` is one of:
- `"box"` — **preferred**: the element the event recorded. Clicks record their target; for any other moment put `"mark"` and
  `"box": <target>` on the capture step (e.g. `{"do":"wait","for":{"text":"Review Complete"},"mark":"results_open","box":{"css":"…"}}`).
- `"click"` — the click target with context around it. `"WIDE"` — the whole window.
- `{x, y, w, h}` — a box in the 1320×860 viewport. Only from a recording you've looked at, never guessed from what the page
  "probably" shows: content depends on the seeded data (e.g. Autopilot has two exam cards, not four).
`check` measures every beat against the real recording and **fails if the camera would settle on an empty area**.

## capture.json
`{"name": "<slug>", "start_url": "/agent", "viewport": {"w": 1320, "h": 860}, "steps": [...]}`
Steps: `pause {ms ≤ 5000}` · `hover {target}` · `click {target, as?, expect_url?, cut?}` (cut: edit out the wait for the next page) · `type {text}` (≤ 180 chars total) ·
`wait {for: {load|url|enabled|css|role+name|text}, cut?}` · `press {key, times?}` · `scroll {dy | to: "top"|"bottom", ms}` (scrolls the
open dialog if there is one, else the main scroll area; `to` goes exactly to that end) · `speed {k: fast|normal, x?}` ·
any step can carry `"mark": "name"` (plus `"box": <target>` to record where an element is, for a `"box"` beat). Start URL per
feature is checked (`validate_capture.py`: `/agent`, `/quizzes`, `/flashcards`).
The recorder is frame-stepped: animations are smooth at any speed, the real mouse glides to each target, a missing target fails
in 20 s. Recording is slow in real time (roughly 10-13× the clip length: every frame is a lossless screenshot), so keep scripts purposeful.

## Reel.tsx
```tsx
import React, { useMemo } from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { AppWindow, Seg, TEACH_WINDOW, TeachReel, teachVo, type Resolved } from '../../kit';
import { Stage3D, Ball, Tube, Solid, Halo, C, beats, enter, move, orbitCam } from '../../teach';
import D from './data.json';

const Scene: React.FC<{ R: Resolved }> = ({ R }) => {
  const t = useCurrentFrame() / useVideoConfig().fps;          // reel seconds: the scene runs on the reel's clock
  const B = useMemo(() => beats(teachVo(R)), [R]);             // B.line('cannon'), B.lineEnd(id), B.word(id, 'eight')
  return <AbsoluteFill>
    <Stage3D P={{ cx: 540, cy: 835, unit: 300 }} cam={tt => orbitCam({ az: 0.2 * Math.sin(0.13 * tt), el: 0.1, framing: 2.75 })}>
      <Ball at={[0, 0, 0]} r={300} color={C.blue} />
      {/* …solids and tubes from D, each change keyed to a line: enter(t, B.line('slow'), 0.4)… */}
    </Stage3D>
  </AbsoluteFill>; };

export default function Reel({ R }: { R: Resolved }) {
  const B = beats(teachVo(R));
  const win = { ...TEACH_WINDOW, url: 'the-memora.com/agent' };
  return <TeachReel R={R} scene={<Scene R={R} />} show={B.line('payoff') + 1.2} reveal={{ at: B.line('payoff') }}>
    <Seg R={R} id="ask"><AppWindow R={R} id="ask" layout={win} /></Seg>
    <Seg R={R} id="turn"><AppWindow R={R} id="turn" layout={win} /></Seg>
  </TeachReel>; }
```
- **`<TeachReel>`** puts the parts together: the hook (the scene frozen at `show`, leaning in, under the title block and
  line 1), the app part (its children: one `<Seg>` + `<AppWindow>` per footage segment), the teach part (the scene, live),
  the captions, the corner mark, the end card at the outro, voice, music and sounds. `show` = the reel second of the payoff
  picture (inside the teach part, so after the payoff line has drawn it); `reveal.at` = when the title turns into `reveal`;
  `endLine` = the end card's sign-up line (default "Sign up free. Learn anything this way."); `sfx` = extra sounds.
- **The scene** is the learning bot's kind of code (its FORMAT.md is the long guide): a component that reads
  `useCurrentFrame()` and draws with `../../teach`: `Stage3D` (camera `'flat'`, an orbit `{az, el, framing, target}`, or a
  function of time), `Solid` (an extruded 2D outline), `Tube` (a path), `Ball`, `Arrow3D`, `Surface`, `project(cam, point)` to
  pin DOM labels to 3D points, `Halo` (the payoff's glow), `C` colours, `enter` / `move` / `easeInOut`. World units are
  plane units; `P.unit` px per unit. Key **every** change to the voice with `B.line(id)` / `B.word(id, w)`, never to
  hand-picked seconds: with the real take the same calls return the real times.
- The scene is rendered at the top of the reel, not inside a `<Seg>`, so its frame is the reel's frame. Keep the stage
  between the title block and the captions (y ≈ 520–1330) and text inside `SAFE`.
- `TEACH_WINDOW` places the app window between the title band and the captions; add `cursor: false` only for footage that
  already shows a cursor.
- The voice never reads the address; the end card shows it.

`lint_reel.py` enforces: only `react`, `remotion`, `../../kit`, `../../teach`, `./data.json`, `./resolved.json`,
`./content/*.json` and local imports; no network, timers, effects, randomness or dates (frames render out of order:
everything is a pure function of time); `<TeachReel` and `<Stage3D` present; every footage segment has a `<Seg>` and an
`<AppWindow>`, its id as a string literal; no urgency copy, no user or scale counts.

## Courses (`content/course.json`)
Plan a real-sized course: **7-9 nodes**, even if the reel only opens the first two or three (nodes after the first generate in
parallel, so the build takes no longer on camera). Author `node_content` for at least the first 3 nodes (and any node the reel
opens); the rest get a key-concept outline from the demo app. `expected_tokens` and `structure.error` are optional (install fills
them; the outline no longer shows word estimates). `validate` checks all of this.

## Running phases
`prepare`, `record` and `finish` report in `status.json` (poll that). `validate`, `voice` and `check` report in
`status-<phase>.json` and their own output, so running them while `prepare` works never overwrites its status.
`check` also re-verifies the recording itself: a clip cut off mid-write (e.g. the container paused) fails with
"RECORDING UNREADABLE" — re-record it with `plan.sh record <slug>`.
