# KIT — writing a planned reel

A planned reel is a folder `~/reels-run/plans/<slug>/`:

| File | What it is |
|---|---|
| `plan.json` | type, topic, length target, timeline, voiceover, camera beats |
| `capture.json` | the recording script the runner plays against the demo app (APP-MAP.md has the pages and selectors) |
| `content/*.json` | optional: what the app "generates" on camera (flashcards.json / quiz.json / course.json) |
| `Reel.tsx` (+ any `./*.tsx`) | the reel's own Remotion code, built from the kit |

`plan.sh validate <slug>` checks all of it offline in seconds. Run it after every edit.

## plan.json
```json
{
 "slug": "r2-adaptive-forces-run",         // = folder name; starts with the assigned reel number r<n>-
 "feature": "adaptive",                    // agent | quiz | flashcards | autopilot | overview | adaptive
 "topic": {"slug": "<assigned topic slug>", "subject": "Physics", "topic": "Forces and motion", "level": "younger"},  // slug: agent/quiz/flashcards
 "shape": "walkthrough",                   // today's assigned shape (see Shapes); "shape_alt" only if the reel truly can't take it
 "format": "one line: how this reel plays its shape, and why it suits it",
 "hook": "the first words / on-screen line",
 "seconds": [25, 45],                      // the final length must land inside (15-60)
 "timeline": [
  {"id": "hook", "kind": "scene", "dur": 2.8},                                   // a designed scene, fixed length
  {"id": "run",  "kind": "footage", "from": "ff_start", "to": "ff_end", "max": 4}  // a slice of the recording between two anchors;
                                                                                 // "max": at most 4 reel seconds (plays faster to fit, ≤ 6×)
 ],
 "thumbnail": {"seg": "run", "at": 0.8},    // the cover + Shorts thumbnail: a FOOTAGE segment, how far through it (see Thumbnail)
 "thumbnail_alt": {"seg": "run", "at": 0.45}, // optional second choice, also footage
 "beats": [{"ev": "results_open", "region": "box"}],   // optional camera framing (see Beats)
 "vo": {"voice": "Lucan Rock", "lines": [
   {"text": "…", "at": "seg:hook+0.2", "shows": "the hook title"},       // seconds after a segment starts
   {"text": "…", "at": "ev:results_open+0.3", "shows": "results: 7 of 10, two cards marked to review"},  // a recording moment
   {"text": "…", "end": "end-1.2", "shows": "the outro with the-memora.com"}  // ends 1.2 s before the reel does
   // "shows" (required): what is on screen while the line is spoken, specifically (see Narrate the screen)
 ]}
}
```
**Anchors** name a moment in the recording: `rec_start`, `rec_end`, any `mark` you put on a capture step, or `click:<as>`;
then optional `#n` (n-th occurrence) and `+s`/`-s`. `resolve_plan.py` lists the known anchors when one is wrong.
**`max`** caps a footage segment's length: a longer slice plays faster to fit (frames dropped, up to 6×; beyond that `check` fails —
record that stretch faster with `speed` instead). Use it for fast-forwards; combine with `speed: fast` (x 8-12) in the capture so
little needs dropping.
**Narrate the screen.** Every voice line is about what the viewer sees **while it's spoken**: the thing just typed, the
number that just appeared, the card that just flipped, said specifically ("it split photosynthesis into nine lessons", not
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
- The ending stays a plain sign-up line; a dry one is fine ("It's free. Sign up, or keep rereading the same page.").

**Delivery tags.** The voice model (eleven_v4) takes audio tags in square brackets, so the dry lines can be *said* dry:
put one tag at the start of the line it colours, e.g. `[deadpan] Twelve cards. That's twelve more than I was going to
make.`. Allowed: `[deadpan]`, `[dry]`, `[flat]`, `[sarcastic]`, `[unimpressed]`, `[matter-of-fact]`, `[sighs]`,
`[pause]`, `[short pause]`, `[quietly]`, `[under breath]`, `[amused]`, `[curious]`, `[surprised]`. At most one per line
and four per script, only on spoken lines (never the hook, on-screen copy or captions), and only where the delivery
matters, usually the dry lines. Reach for `[deadpan]`, `[matter-of-fact]`, `[flat]` and `[short pause]` first;
`[sarcastic]` rarely. The voiceover is one take, and in one take **a tag holds until the next tag**, across line breaks:
`[sarcastic]` on line 2 colours every line after it too. So tag where the delivery changes, and if a later line (the
sign-up line especially) should go back to plain, start it with `[matter-of-fact]`. Tags are sent to the voice but never shown or counted: captions, timing, word counts and
the history drop them. `voice_lint` enforces all of this. List the tagged lines in the report so Armaan can check them
by ear; if he hears a tag read aloud or overacted, drop it and re-voice (`plan.sh voice <slug>`).

**Shapes.** `history.py assign` gives each reel a shape (least recently used first, none repeated on a day) and a fallback
`shape_alt`; `check-plan` holds the plan to them. The shape is the arc; type, angle, look and words are still yours.

| shape | the arc | `validate` checks |
|---|---|---|
| `cold-open` | No intro. The reel opens on the app mid-action and the first line drops you into it ("okay, it's writing lesson three"); what it is comes after. | the timeline starts on footage |
| `question` | Opens on a question a student actually asks ("how do I revise a whole topic tonight?"); the footage answers it. | line 1 ends with "?" |
| `walkthrough` | First person, as it happens: "I type this, I hit generate, it gives me…". One line per action. | ≥ 2 lines in the first person |
| `reaction` | The narrator reacts to what appears as it appears: short, specific, surprised ("wait, nine lessons?"). | ≥ 2 lines of ≤ 6 words |
| `mistake` | Starts from getting something wrong (a missed card, a wrong answer) and shows what the app does with it. | — |
| `challenge` | Gives the viewer something to try against the reel ("get this before I flip it") and pays it off on screen. | line 1 or 2 says "you" |

**Voice**: 2-10 lines, ≤ 600 characters. **Budget 2.4 words per second** (the roster voices on eleven_v4 measure 2.4-2.6;
estimating faster is how lines end up ~25% too long). `validate` prints each line's estimate. Overlapping lines are pushed later;
if the words outrun the picture the last segment is held up to 3 s, beyond that `check` fails: cut words or lengthen a segment.
Every reel keeps ≥ 1 s of picture after the last word.
**Thumbnail**: one frame of the reel is the Instagram cover **and** the YouTube Shorts thumbnail, and it **always shows the
app in action**: a frame from a **footage** segment, at a moment the app is visibly doing something (an answer just
marked, a card flipped, a course outline appearing, results open, a prompt half typed), never a designed scene, an empty
page or the untouched first screen. The hook is laid over that frame automatically, on the cover only (the video itself is
unchanged), in a panel at the top of the grid crop; set `"title": false` only if the frame already shows the hook. `check`
renders it at full 1080×1920 without captions (`thumbnail.jpg`, and `thumbnail-alt.jpg` from `thumbnail_alt`), and
`finish` delivers it as `<date>-reel <n>-thumbnail.jpg`.
- `validate` refuses a thumbnail on a scene segment; `check` (resolve_plan.py) also refuses a frame before the recording's
  first click, typing, key press or mark. Leave `thumbnail` out and it lands 1 s after the last action in the first
  footage segment that has one, which is usually right; pick the moment yourself when a later one says more.
- Keep the app window clear of the title panel (y ~280–500): the usual `midY: 950` does.
- Instagram's profile grid crops the cover to **3:4** (1080×1440, centred: y 240–1680). On that frame keep the hook text
  between **y 260 and 1660**; `check` fails if text-like ink (near-white) sits outside the crop (`plan/thumb_check.py`).
- The frame must be ≥ 0.5 s after its segment starts and ≥ 0.4 s before it ends (entrances and cuts would show two states at
  once); `check` names the allowed range of `at` if not.
- Look at `thumbnail.jpg` and `thumbnail-grid.jpg` in stage 6: the app mid-action and readable at grid size, the hook
  panel not covering what the app is doing, no half-faded word, no empty window, no "Sped up" chip.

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
`{"name": "<slug>", "start_url": "/autopilot", "viewport": {"w": 1320, "h": 860}, "steps": [...]}`
Steps: `pause {ms ≤ 5000}` · `hover {target}` · `click {target, as?, expect_url?, cut?}` (cut: edit out the wait for the next page) · `type {text}` (≤ 180 chars total) ·
`wait {for: {load|url|enabled|css|role+name|text}, cut?}` · `press {key, times?}` · `scroll {dy | to: "top"|"bottom", ms}` (scrolls the
open dialog if there is one, else the main scroll area; `to` goes exactly to that end) · `speed {k: fast|normal, x?}` ·
any step can carry `"mark": "name"` (plus `"box": <target>` to record where an element is, for a `"box"` beat). Start URL per
type is checked (`validate_capture.py`).
The recorder is frame-stepped: animations are smooth at any speed, the real mouse glides to each target, a missing target fails
in 20 s. Recording is slow in real time (roughly 10-13× the clip length: every frame is a lossless screenshot), so keep scripts purposeful.

## Reel.tsx
```tsx
import React from 'react';
import { ReelShell, Seg, AppWindow, Ground, Glow, Grad, Logo, Panel, Steps, C, TYPE, SAFE, useT, enter, exit, typed, rand, seg, mark, type Resolved } from '../../kit';
export default function Reel({ R }: { R: Resolved }) {
  return <ReelShell R={R}>                       {/* black ground, font, voice + music + sfx, captions */}
    <Ground pattern="grid" />
    <Seg R={R} id="hook">…your scene…</Seg>        {/* children only render during that segment; useT() = seconds into it */}
    <Seg R={R} id="run"><AppWindow R={R} id="run" layout={{ url: 'the-memora.com/flashcards', midY: 950 }} /></Seg>
  </ReelShell>; }
```
- `AppWindow` = the real recording in a browser frame, with the automatic camera, drawn cursor, click ripples and the
  "Sped up" chip (shown exactly while the recording ran fast). `layout`: `w` (920), `midY` (950), `hMax` (1100), `chrome`, `url`, `glow`.
- `Ground` (`dots` | `grid` | `cross` | `plain`), `Glow`, `Grad` (gradient text), `Panel`, `Logo`, `Steps` (step tracker).
- Motion: `useT()`, `enter(t, start, dur)`, `exit(t, end, dur)`, `typed(text, t, start, cps)`, `rand(seed)`, `easeOut`, `easeInOut`.
- `RunProgress` — a progress bar in the app's style pinned at the top of the reel, counting the recording's own clicks:
  `<RunProgress R={R} count={['correct','incorrect']} total={10} label="…" tally={{ correct: '✓', incorrect: '✗' }} />` (top level,
  not inside a `<Seg>`; it shows while those clicks are on screen). Don't put another label at the top while it shows.
- Click and typing sounds are automatically silent while the recording ran sped up.
- Music is automatic: `ReelShell` plays the Memora backing track (kit/Music.tsx), ducked under the voice, with its
  last chord landing as the last segment (the outro) starts. Don't add other music or change the track or its levels.
- `mark(R, 'results_open')` = reel time of a recording event (to sync scene graphics with the footage).
- `ReelShell` props: `captions={{ y, variant: 'pill' | 'lower' }}` or `false` (only if the words are shown another way);
  `sfx=[{ at, kind: 'click'|'key'|'done'|'whoosh' }]` in reel seconds (clicks and typing in footage already have sound).
- **Outro:** end on a screen that shows `the-memora.com` as text (lint checks for it). The voice over it closes with a
  sign-up line ("Sign up free."), never the address itself (lint rejects "the-memora.com" / "memora dot com" in `vo`).
- Tokens: `C` colors, `TYPE` sizes (nothing under 26 px), `SAFE` (keep text between y 220 and 1590: Instagram covers the rest).

`lint_reel.py` enforces: only `react`, `remotion`, `../../kit` and local imports; no network, timers, effects, randomness or
dates (frames render out of order — everything is a pure function of time); every timeline segment has a `<Seg>`, every footage
segment an `<AppWindow>` — each segment id must appear in the code as a string literal (`id="run"`, or listed in an array you
map over: `{['open', 'run'].map(id => <Seg R={R} id={id} key={id}>…)}`); no urgency copy, no user/scale counts.

## Agent courses (`content/course.json`)
Plan a real-sized course: **7-9 nodes**, even if the reel only opens the first two or three (nodes after the first generate in
parallel, so the build takes no longer on camera). Author `node_content` for at least the first 3 nodes (and any node the reel
opens); the rest get a key-concept outline from the demo app. `expected_tokens` and `structure.error` are optional (install fills
them; the outline no longer shows word estimates). `validate` checks all of this.

## Running phases
`prepare`, `record` and `finish` report in `status.json` (poll that). `validate`, `voice` and `check` report in
`status-<phase>.json` and their own output, so running them while `prepare` works never overwrites its status.
`check` also re-verifies the recording itself: a clip cut off mid-write (e.g. the container paused) fails with
"RECORDING UNREADABLE" — re-record it with `plan.sh record <slug>`.
