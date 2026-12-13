# Outreach Teach Reels Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Outreach reels become: claim hook over a 3D payoff picture → the real Memora app generating the topic → "now that I've learnt it from Memora…" → the learning bot's visual explanation → outro.

**Architecture:** The learning bot's kit is copied byte-for-byte into the outreach Remotion project as `src/teach/` (drift checked by a test). `resolve_plan.py` learns line ids, `"at": "next"` and `"dur": "fit"` scenes so teach scenes follow the real voice; a kit layer gives teach scenes the reel clock and the hook a frozen payoff frame. Validation, lint, assignment and docs move to the new format.

**Tech Stack:** Remotion 4.0.529, React 19, three 0.171 + @remotion/three 4.0.529 + @react-three/fiber 9.8.2 (same pins as memora-teaching-bot), Python 3 (pytest), node:test.

**Spec:** `docs/superpowers/specs/2026-12-13-outreach-teach-reels-design.md`

## Global Constraints
- Work on `claude/keen-hypatia-jaf0ze`; push there per task. **main only after Task 9** (the routine reads main; runs on Dec 14/16 must keep working).
- Features: `course` | `quiz` | `flashcards` (start URLs `/agent`, `/quizzes`, `/flashcards`). Retired: autopilot, overview, adaptive, agent.
- Subjects: Math, Physics, Chemistry; topics flagged `"reel": true` in `topics.json`.
- Reel 40–80 s (`seconds` within that); segments in order `hook` (scene) · `ask` (footage, may be preceded by an `ask_*` scene) · `turn` (footage) · `teach*` (scenes) · `outro` (scene).
- Title and line 1 are a claim, never a question; the payoff line shares a content word with line 1 or the title; the narrator is first person ("I asked Memora").
- Every number spoken in a teach line appears in `data.json` (compute.py claims) and in the reel's `content/*.json`.
- Content rules unchanged: no urgency, no user counts, never read the address; outro shows the-memora.com; "Sign up free." style close.
- Voice: one take, one tone, roster voices only. Never spend ElevenLabs credits without Armaan's OK.

## Review Focus
1. A plan with no `id` on a teach line used by `beats()` → resolve must fail with the line's index, not render a scene that throws mid-render (test in Task 2).
2. `"dur": "fit"` scene with no lines of its own → falls back to its `min` (default 2 s), never 0 (Task 2).
3. Old-format plans (feature `agent`, no `teach` segment) → validate refuses with a message naming the new format (Task 4).
4. A spoken number written as words ("ninety percent") vs `0.9`/`90%` in content → the number check normalises spelled numbers (Task 4).
5. The learning bot's topics never assigned: a topic whose slug the learning bot posted is skipped (Task 6).

---

### Task 1: Vendor the learning bot's kit
**Files:** Create `reels/remotion/src/teach/*` (copy of memora-teaching-bot `reels/remotion/src/kit/*`), `reels/remotion/public/{ground.jpg,newsreader.woff2,newsreader-italic.woff2,newsreader-OFL.txt}`, `reels/remotion/tools/sync_teach.sh`, `reels/remotion/tools/test_teach_sync.py`. Modify `reels/remotion/package.json` (+ lock): add `three@0.171.0`, `@types/three@0.171.0`, `@remotion/three@4.0.529`, `@react-three/fiber@9.8.2`.
**Interfaces:** Produces `../../teach` (everything the learning bot's `../../kit` exports).
- [ ] Test `test_teach_sync.py::test_copy_matches_learning_bot` (skips when `../memora-teaching-bot` isn't beside this repo; else every file in both dirs byte-identical) and `test_copy_is_complete` (the copy has `three.tsx`, `beats.ts`, `chrome.tsx`, `math.tsx`). Run → FAIL.
- [ ] `sync_teach.sh` copies the dir + public assets; run it; npm install pins; `npx tsc --noEmit` clean. Tests PASS. Commit.

### Task 2: Resolver: line ids, `"at": "next"`, `"dur": "fit"`
**Files:** Modify `reels/remotion/tools/resolve_plan.py`, `reels/remotion/src/kit/types.ts` (`VoLine.id?: string`). Test `reels/remotion/tools/test_resolve_teach.py` (fake capture dir: events.json + 10 s silent clip.mp4 via ffmpeg; fake tts dir: manifest + line-n.json + silent mp3s).
**Interfaces:** resolved `vo.lines[i].id` (from plan `vo.lines[i].id`, optional, `[a-z][a-z0-9_-]*`, unique); `"at": "next"` = previous line's end + GAP; scene `"dur": "fit"` (+ optional `"min"`, default 2) = last line placed in it ends + 0.6 s.
- [ ] Tests: `test_next_follows_previous_line`, `test_fit_scene_covers_its_lines`, `test_fit_scene_without_lines_uses_min`, `test_line_ids_carried`, `test_duplicate_line_id_refused`. Run → FAIL.
- [ ] Implement (fit: iterate segment layout ↔ line placement until durations stop changing, max 5 passes). PASS; existing reels still resolve. Commit.

### Task 3: Kit glue for teach reels
**Files:** Create `reels/remotion/src/kit/teachGlue.tsx`; modify `kit/index.ts`, `kit/Shell.tsx` (`look?: 'app' | 'teach'`: teach = ground.jpg + Newsreader face), `kit/types.ts` (`Resolved.meta?: {kicker,title,subtitle,reveal}`; `thumbs[].chip?: boolean`).
**Interfaces:** `teachVo(R): Vo` (teach-kit Vo from resolved lines with ids, `end` = last line end); `<ReelClock R>` children see the reel clock inside any `<Seg>`; `<FrozenAt R t>` children frozen at reel time `t` (the cold open); `<TitleBlock R reveal?>` the learning bot's title block from `R.meta`; cover chip "Made with Memora" when a thumb has `chip`.
- [ ] tsc clean; a scratch reel renders stills where the hook shows the frozen payoff (verified in Task 9's check). Commit.

### Task 4: Plan validation for the new format
**Files:** Modify `reels/plan/validate_plan.py`, `reels/remotion/tools/resolve_plan.py` (meta + scene thumbnails for teach plans); create `reels/plan/teach_rules.py` (claim/callback/number checks), `reels/plan/tests/test_teach_plan.py`.
**Interfaces:** `teach_problems(plan: dict, content_text: str, data: dict|None) -> list[str]`.
- [ ] Tests: old feature refused ("course | quiz | flashcards"); segment order; question title/line 1 refused; no callback refused; number in a teach line missing from content refused; spelled numbers normalised ("ninety" ↔ 90, "nought point nine" ↔ 0.9); seconds outside 40–80 refused; scene thumbnail allowed (`hook`); kicker/title/subtitle required. Run → FAIL.
- [ ] Implement; `plan.sh validate` also runs `compute.py` (must write `data.json`). PASS. Commit.

### Task 5: Lint for teach reels
**Files:** Modify `reels/remotion/tools/lint_reel.py`; create `reels/remotion/tools/test_lint_teach.py`.
- [ ] Tests: `../../teach` and `./data.json` imports allowed; teach plan without `<Stage3D` refused; without `<FrozenAt` in the code refused; without `<TitleBlock` refused; `look="teach"` required on ReelShell. → FAIL, implement, PASS. Commit.

### Task 6: Topics and assignment
**Files:** Modify `topics.json` (`"reel": true` on basic HS Math/Physics/Chemistry topics; add new ones to ~90), `reels/plan/history.py` (FEATURES rotation, reel topics, `--skip-topics <json>` of learning-bot slugs, shapes = learning bot's), tests `reels/plan/tests/test_assign_teach.py`.
- [ ] Tests: 2 reels get different features and different subjects; never a posted topic; never a skipped (learning-bot) slug; only `reel: true` topics; steering keys for retired types ignored. → FAIL, implement, PASS. Commit.

### Task 7: Docs
**Files:** Rewrite `reels/REELS-RUNBOOK.md` (types table → features; stage 3 adds the teaching_posts query for `--skip-topics`; compute.py; the reel shape; thumbnails) and `reels/KIT.md` (plan.json for teach reels, Reel.tsx skeleton with ReelClock/FrozenAt/TitleBlock/teach kit, beats, accuracy). Commit.

### Task 8: Example reel
**Files:** `reels/examples/orbit-falling/` (plan.json, compute.py, Reel.tsx, content/course.json, footage cut from Armaan's 2026-12-13 reel 1 recording with a hand-made events.json).
- [ ] validate → check stills (hook frame 0 = frozen payoff; caption-safe) → render silent → send MP4 + thumbnail + sheet.

### Task 9: Merge
- [ ] Full tests (pytest + node --test + tsc), push branch, fast-forward main. Report to Armaan and the Duet session.
