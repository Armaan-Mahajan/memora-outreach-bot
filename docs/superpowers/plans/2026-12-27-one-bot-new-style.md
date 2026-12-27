# One Bot, New-Style Reels Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One daily run that makes 2 template images, 4 new-style reels and a carousel from each reel, and posts them to Instagram as images → carousels → reels.

**Architecture:** A new scene kit in `reels/remotion/src/scene/`: a reel is a table of shots, each a camera and a `draw(g, s)` that is a pure function of time. `plan.json` hangs shots and sounds on lines and words; `resolve_reel.py` turns that and the recorded voice into `resolved.json` on the beat. Three passes: 3D shots at 720×1280 (`draw.mjs`), join + grade (ffmpeg), words at 1080×1920 (`words.mjs`), then `sound.py`. `plan.sh`, `history.py`, `reel_sql.py`, the Instagram SQL and the runbooks are reworked around that. The learning bot's topics and history move in.

**Tech Stack:** TypeScript, Remotion 4.0.529, three 0.171 (CPU, `gl: 'swangle'`), Python 3 + numpy + Pillow, ffmpeg, bash, PL/pgSQL; `node --test`, pytest.

**Spec:** `docs/superpowers/specs/2026-12-27-one-bot-new-style-design.md`

## Global Constraints

- All work on `claude/keen-hypatia-jaf0ze` (improvement bot: a branch). `main` stays untouched until Armaan approves the samples: the current bots run from it every night at 22:30 UTC.
- Reels: 35–40 s, 1080×1920, 30 fps; voice **Jack John** (`7EzWGsX10sAS4c9m9cPf`, `eleven_v4`); tracks Orbit 110, Eclipse 116, Monolith 105, Rockets 120, Daybreak 115 BPM.
- On screen for the whole reel, bottom centre, above y 1590: `Made with Memora` / `the-memora.com`. Last line, said and shown: `To learn more, sign up today`.
- Kinds: `app` (window with a real recording, about 6 s) and `line` (one line starting `If you used Memora, you'd know`).
- Runs: 2 images, 4 reels (2 of each kind), 1 carousel per reel; Instagram order images → carousels → reels; at most 12 posts per IST day.
- Image layouts: `flow-outline`, `chat-mockup`, `flashcard-mockup`, `autopilot-plan`, `adaptive-rebuild` only.
- Public repository: no figures from YouTube, Instagram or the app, and nothing on how a channel or the app is doing, also not in tests (made-up values), comments or commits.
- Assets: CC0 (Poly Haven) or public domain (NASA) only, credited in `public/places/CREDITS.md`, under 30 MB together.
- Never apply SQL (Armaan does). New public functions: SECURITY DEFINER, `search_path ''`, `service_role` only.
- The daily run's network has no Poly Haven and no fonts: everything a reel needs is in the repository.
- Commit trailer as on earlier plans. No figures of ours in commit messages.

## Review Focus

1. A voice take that runs long or short: the reel must still land in 35–40 s, or the check says by how many words to change the script; it never renders 44 s.
2. A shot whose picture barely moves, is nearly black, or has its subject behind the captions or the mark: refused at the check, before the slow drawing.
3. One reel of the four failing (plan, recording, drawing): the other three, their carousels and the images still go out.
4. A run that is interrupted and restarted: shots already drawn are not drawn again, and a shot whose code changed is.
5. A topic already posted by either bot under another slug (the two lists have twins): never assigned again.

---

### Task 1: Scene kit — maths, clock and labels (no GPU)

**Files:** Create `reels/remotion/src/scene/{types.ts,math.ts,cam.ts,clock.ts,flat.ts}`; Test `reels/remotion/tools/test_scene.mjs`

**Interfaces (produces):**
- `math.ts`: `V3`, `add sub mul mix dot cross len unit rot(v, axis, deg)`, `clamp lerp prog(t,a,b) smooth in3 out3 out5 io back`, `noise(seed, t)`, `rand(seed)`.
- `types.ts`: `Cam { pos, look, fov, roll?, up? }`; `S { t, k, T, dur, beat, said(word, n?), line(id), on(word, len?, ease?) }` (seconds since the word began, negative before; `on` = 0→1); `Look { mat?, color?, opacity?, glow?, rough? }`; `Frame { at?, turn?: [axis, deg][], size? }`; `Draw` (Task 2's list plus `label`, `dim`, `trace`); `Shot { cam(s), draw(g, s), blur? }`; `Scene = Record<string, Shot>`; `Resolved`.
- `cam.ts`: `orbit({ look, size, az, el, fov?, roll?, ease? })` with each number or `[from, to]`, `size` = world units the picture area (y 470–1430) is tall; `rail({ from, to, ease? })`; `top({ look, size, spin? })`; `drift(cam, T)` (small constant hand movement, added to every shot); `project(p, cam) → [x, y, depth]` in 1080×1920 px; `sweep(camAt, T) → px per frame`.
- `clock.ts`: `shotAt(R, T)`, `moment(R, T): S`.
- `flat.ts`: `labelsAt(scene, R, T) → Mark[]` runs `draw` with a stand-in that ignores solids and projects `label`, `dim`, `trace`, honouring `group`.

- [ ] Tests first: `orbit` with `size: 5` puts a point 5 units above another 960 px apart; `project` of the look point is `[540, 950]`; `moment().said('twist')` is 0 at the word's start and negative before; `labelsAt` finds a label inside two nested groups at the right pixel; `sweep` is 0 for a still camera and > 0 for `drift`.
- [ ] Implement until `node --test tools/test_scene.mjs` passes. Commit.

### Task 2: Scene kit — drawing, materials, places

**Files:** Create `src/scene/{gl.ts,materials.ts,places.ts,sky.ts,Picture.tsx,index.ts}`, `public/places/*`, `public/mat/*`, `public/planets/*`, `public/places/CREDITS.md`, `tools/draw.mjs`, `tools/make_places.py` (how the files were made; run here, not nightly)

**Interfaces (produces):**
- `Draw`: `ball rod box ring disc cone tube arrow slab sheet turned solid dots beam glow card planet group mood`; signatures in `types.ts`, meshes pooled per shape and material, nothing kept between frames.
- Materials: `matte plastic metal steel chrome brass gold wood paper stone glass rubber water ice glow`; every one takes `color`.
- Places: `desk lab studio bay field stadium rooftop night stage space`; each `{ light, sky, ground, key, haze, grade }`, y = 0 is the ground or table top, the picture's subject stands at the origin and is about 6 units tall.
- `draw.mjs <slug> <out> look|shots|slides [ids]`: `look` = 3 stills a shot at 270 px wide plus a 10-a-second strip at 96 px for `measure.py`; `shots` = one clip a shot (`seg/<shot>-<hash of its inputs>.mp4`, kept if the hash matches); `slides` = 1080×1350 stills at 4 samples.

- [ ] Prepare the places (scratch), each looked at with the same test object; keep the set under 30 MB.
- [ ] A smoke scene that uses every shape, material and place renders without errors; look at the sheet and fix what looks wrong.
- [ ] Measure seconds per frame per place; motion blur samples follow `sweep` (1 below 14 px a frame, up to 3), a shot may raise it to 5. Commit.

### Task 3: Sound

**Files:** Create `public/tracks/{*.mp3,tracks.json}`, `public/sfx/*.wav`, `reels/remotion/tools/{sound.py,test_sound.py}`, `tools/make_sfx.py`

**Interfaces:** consumes `resolved.json` (`lines[].at/dur/file`, `track`, `end_card`, `dur`, `sounds[]`) and the voice files; produces `sound.wav`, 48 kHz stereo, −15 ± 1 LUFS, true peak ≤ −1.5 dB.
- `tracks.json`: per track `bpm, first (s of beat 1), loop: [bar, bar], out: s` (start of the closing hit).
- `music(track, end_card, dur) → array`: whole track up to the last bar line that fits, loop bars repeated or cut on bar lines, closing hit exactly at `end_card`.

- [ ] Tests: for every track and `end_card` from 32 to 37.5 s the loudest onset after `end_card − 0.1` is within 30 ms of `end_card`; no jump at a joint (sample step below the track's own 99.9th percentile); voice at least 9 dB above the bed at 300–3400 Hz while speaking; length equals `dur` ± 1 ms.
- [ ] Implement in numpy. Commit.

### Task 4: Timing

**Files:** Create `reels/remotion/tools/{resolve_reel.py,test_resolve_reel.py}`; Modify `tools/register_reels.py`; Delete `tools/{resolve_plan.py,test_resolve_teach.py,place_vo.py}`

**Interfaces:** `resolve_reel.py <plan_dir> <voice_dir> [<capture_dir>]` → `src/reels/<slug>/{resolved.json,Scene.ts}`, `public/reels/<slug>/{vo/,clip.mp4}`. `plan.json` shots: `{ "id", "on": "<line>", "word"?: "<word>", "place" }`; sounds `{ "play", "on", "word"?, "gain"?, "pitch"? }`.
- Line 1 starts at 0.15 s; every other line on the first half-beat at least 0.12 s after the line before it; a shot cuts on the half-beat nearest its line's or word's start, never after it; the end card arrives on a beat, 0–0.3 s before the last line; the reel ends 1.1 s after the last word.
- App reels: the window opens on the `app` line and stays for its line plus the next ones named in `plan.app.lines`, 5–8 s; `clipIn`/`clipOut` from `plan.app.from/to` anchors; faster playback at most 2×.
- Length outside 35–40 s: exit 1 with the number of words to add or cut.

- [ ] Tests with a made-up take: starts on half-beats, cuts never after the word, a 43 s take refused with "cut about N words", a shot on an unknown word refused by name, the app window's clip slice. Implement, pass, commit.

### Task 5: Words layer

**Files:** Create `src/scene/{Reel.tsx,Slides.tsx,brand.tsx}`, `tools/words.mjs`; Modify `src/Root.tsx`, `src/kit/AppWindow.tsx` (kept, with `director.ts`); Delete the old `Reel.tsx`, `src/teach/`, the unused rest of `src/kit/`, `events.json`, `vo.json`, `src/footage/`, `public/ground.jpg`, `public/music/`

**Interfaces:** composition `reel:<slug>` over `seg/graded.mp4`; `cover:<slug>` (1080×1920 still), `slide:<slug>` (1080×1350, input `n`).
- Hook: serif, three rows at most, y 196–520, words light up as they are said. Captions: Geist 800, at most 5 words at a time, y 268–430. Key words (marked `*so*` in the script) amber.
- `line` kind: during its line the caption gets the Memora logo and the small line `If you used Memora, you'd know` over the fact.
- App part: the picture blurs 7 px and dims 25 % over 0.3 s, the window (w 960, centre y 920) rises in; captions stay.
- Mark: two lines, 34 px and 28 px, centred at y 1520, on a soft dark patch; the same in every shot; gone on the end card, which shows the name, `To learn more, sign up today` and `the-memora.com`.

- [ ] Look at stills of each state over a bright and a dark place; text never under y 1590 or above y 180. Commit.

### Task 6: Script rules

**Files:** Create `reels/plan/script_rules.py`; Modify `plan/{validate_plan.py,voice_lint.py,tone.py}`; Delete `plan/teach_rules.py`; Test `plan/tests/test_script_rules.py` (replaces `test_teach_plan.py`), `test_tone.py`, `test_voice_roster.py`

**Rules:** 9–15 lines, 78–100 words; no sentence over 20 words, average 7–14; at most one sentence under 4 words; no echo (`same X, same Y`, `no X, no Y`, three short sentences in a row with the same start); line 1 a claim of at most 13 words, no question; every word of four or more syllables or eleven or more letters listed in `plan.terms` with the line that explains it, at or right after its first use; `payoff` line shares a key word with line 1; Memora named only in the `app` or `line` line; `line` kind starts exactly `If you used Memora, you'd know`; last line exactly `To learn more, sign up today.`; numbers said are in `data.json`; tones `conversational` (default), `curious`, `warm`.

- [ ] One failing test per rule, then the code. The test reel's own old script must fail on "echo". Commit.

### Task 7: Pipeline

**Files:** Modify `reels/plan.sh`, `reels/config.json`, `tools/lint_reel.py`; Create `tools/measure.py`, `reels/grade.sh`, `reels/examples/`; Delete `run.sh`, `voice/vo-*.json`, `capture/reels/` unused, old `examples/`; Test `plan/tests/test_example.py`, `tools/test_measure.py`

- Phases: `validate <slug>`, `prepare` (app build and recordings for `app` reels, voice for all; a day with no `app` reel skips the build), `record <slug>`, `voice <slug>`, `check <slug>` (resolve, types, look sheet, measure), `draw [slug…]` (shots, resumable, in the background), `finish` (grade, words, sound, cover, slides, verify, deliver).
- `measure.py` refuses: a shot with less than 1.5 % of the picture changing per half second, mean brightness under 14 or over 215 of 255, projected drawing time over 45 minutes a reel; warns under 4 %.
- Outputs per reel `<date>-reel <n>.mp4`, `-cover.jpg`, `-carousel.zip`, `-carousel.jpg`; `summary.json`.

- [ ] Tests for `measure.py` on made-up strips and for a dropped reel leaving the others; then a full run of an example. Commit.

### Task 8: Carousels

**Files:** Modify `plan/validate_plan.py`, `tools/words.mjs`; Test in `plan/tests/test_script_rules.py`

- `plan.carousel`: 4–7 of `{ "shot", "at": 0–1 or "word", "title" (≤ 42 characters), "text" (≤ 150), "alt" }`; the cover (from `plan.hook` and `plan.cover`) and the closer are added; the last planned slide has `"recap": true` with 3 short lines instead of `text`.

- [ ] Tests for counts, lengths, alt text on all; look at a real set. Commit.

### Task 9: One topic list, one history

**Files:** Modify `topics.json`, `reels/plan/history.py`, `reels/plan/reel_sql.py`, `pipeline/assign.py`; Create `tools/merge_topics.py` (run once); Test `reels/plan/tests/test_assign.py` (replaces `test_assign_teach.py`), `pipeline/tests/`

- Merged reel topics keep `slug, subject, topic, level, claim?, notes?, famous?, research?, series?, prefer: "app"|"line", twins: [slugs]`.
- `history.py assign --reels --teaching --drafts --topics --date`: 4 entries, kinds `line, app, line, app`; topics from popular videos first (newest batch), then unused, then longest ago; twins count as the same topic; no two of one subject in a row; story shapes, tracks and the app part's feature by "most overdue × weight" (`steering.json`: `kind, shape, track`).
- `assign.py --format single_image`: the five features with their own layout only, never the one before.
- `reel_sql.py sent`: `reel_type` = kind, `timeline` gains `track, kind, shots`; `verdict`: `platforms.instagram.carousel = { caption, hashtags, alt_text }`.

- [ ] Tests for each rule with made-up history, then code. Commit.

### Task 10: Instagram SQL and posting order

**Files:** Modify `reels/supabase/instagram_publish.sql`, `reels/plan/ig_post.py`; Create `reels/supabase/2026-12-one-bot.sql` (what Armaan runs: the changed functions and the `reel_type` check, in one file); Test `reels/supabase/tests/test_instagram_publish_sql.py`

- `instagram_reserve`: outreach `kind = 'carousel'` allowed when the reel is approved and `platforms#>'{instagram,carousel}'` holds a caption; `image` stays refused (drafts).
- `private.ig_photo_containers`: alt text of an outreach carousel from `outreach_reels.platforms#>'{instagram,carousel,alt_text}'`.
- `outreach_reels_reel_type_check` gains `app`, `line`.

- [ ] Failing tests against a local Postgres first. Commit.

### Task 11: Runbooks

**Files:** Rewrite `reels/REELS-RUNBOOK.md`, `reels/KIT.md`; Modify `RUNBOOK.md`, `README.md`, `reels/APP-MAP.md`, `.claude/skills/publish-shorts/SKILL.md` where they name the old run; Test `plan/tests/test_publish_skill.py` and a new `test_runbook.py`

- [ ] `test_runbook.py`: every command in the runbook names a script and flags that exist; the order images → carousels → reels; 2 images; no mention of Clyde, slideshow stage or the learning bot's run. Commit.

### Task 12: Improvement bot and the learning bot's retirement

**Files (improvement repo, branch):** `improve.py`, `research.py`, `config.json`, `RUNBOOK.md`, `README.md`, tests. **(teaching repo, at the switch):** `README.md` note.

- One bot; dimensions `kind, shape, track`; `format_since` set at the switch; hooks compared by claim type; research adds up to five topics to the one list.

- [ ] Tests first, on a branch. Commit.

### Task 13: Samples

- [ ] One `line` reel and one `app` reel, planned and checked with the kit exactly as a run would (the app footage: an earlier recording), voice about 500 credits, a carousel, an image from the template. Look at every shot; send to Armaan; ask for approval.

### Task 14: The switch (after approval)

- [ ] Merge main in, run every test, push `main`; give him the SQL and the two prompts; check both tasks; switch the learning bot's task off; retired note in its README.
