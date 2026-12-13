# Outreach reels, reworked on the learning-bot format

Date: 2026-12-13. Asked by Armaan (via his Duet chat and directly in the Outreach Bot 3 session).

## Why
Outreach reels are app tours with a title card. Next to the learning bot's reels they look flat: boring thumbnails, no
picture in the hook, nothing to learn. The learning bot's format (a claim hook over a striking 3D picture, then a clear
visual explanation) is what holds viewers. Outreach reels should teach like the learning bot, with Memora as the bridge:
the viewer sees the real app produce the material, and the explanation that follows is what the app gave.

## Decided (Armaan)
- Topics: basic high school concepts in **Math, Physics and Chemistry** (not the learning bot's famous objects).
- Bridge: the real app **generating** a course, a quiz or a flashcard deck on the topic, whichever fits; shown briefly,
  never walked through. The autopilot, overview and adaptive reel types are retired.
- Flow: hook + 3D graphic → "Using Memora…" + the app generating → "Now that I've learnt this from Memora, let me take you
  through it…" → the learning bot's visual explanation. Thumbnails redone.

## The reel (45–75 s)
| segment | kind | length | what |
|---|---|---|---|
| `hook` | scene | 3–4 s | cold open on the payoff picture (3D), claim title in the learning bot's look; line 1 = the claim |
| `ask` | scene → footage | 6–10 s | "So I asked Memora." The real app: the prompt typed, the course / quiz / deck appearing (sped up, `max` 8 s) |
| `turn` | footage | 2–3 s | the generated material on screen (a lesson, a question, a card) under "Now that I've learnt it from Memora, let me take you through it." |
| `teach` | scenes | 25–45 s | the learning bot's style: one visual change per line, worked numbers, the twist, the payoff line calling back to the hook |
| `outro` | scene | 3 s | the-memora.com, "Sign up free." |

- **Look:** the learning bot's (navy textured ground, Newsreader serif title block, kicker, italic subtitle, glow) for the
  scenes; the app footage sits in its existing AppWindow frame on the same ground.
- **Accuracy:** each reel gets a `compute.py` like the learning bot's: every number and claim in the teach segment is
  computed and asserted, and must also appear in the content the reel installs in the app (`content/`), so the
  explanation is honestly "what Memora gave".
- **Thumbnail:** a scene frame, not footage: the claim title block over the 3D payoff picture (the learning bot's
  cover), with a small "Made with Memora" chip. The 3:4 grid-crop check stays.
- **Voice:** the narrator speaks as the one who asked Memora (first person); one take, one tone (as now).

## How it's built
- **Approach (chosen):** copy the learning bot's drawing kit (3D layer, math and simulation primitives, beats, the title
  block and cold open) into the outreach Remotion project as `src/teach/`, so one composition holds scenes and footage.
  A check flags when the copy drifts from memora-teaching-bot's kit. Rejected: rendering the teach part in the learning
  bot's repo and splicing MP4s (two pipelines must agree on timing; fragile); merging the repos (too large a move).
- **Plan schema:** `plan.json` keeps its timeline; new required segment ids `hook`, `ask`, `turn`, `teach*`, `outro`;
  `feature` ∈ course | quiz | flashcards; `COLD_OPEN` and the claim/callback rules as in the learning bot.
- **Topics:** `topics.json` math/physics/chemistry topics marked `"reel": true` (basic, high school), plus new ones to
  reach ~90; the assignment rotates subject and feature, never repeats a posted topic, and skips topics the learning bot
  has posted.
- **Checks carried over:** claim hook (no question title), callback, cold open on frame 0, fill check, caption check,
  voice lint; plus the existing capture, content and grid-crop checks.
- **Runbook:** REELS-RUNBOOK.md and KIT.md rewritten for the new reel; one reference reel built and rendered as the
  example (silent, estimated timings, until a voice take is approved).

## Not in scope
Biology/economics visuals; changes to the learning bot; posting.

## Left to the builder
Exact segment lengths inside the ranges, which feature fits a topic, scene design per reel.
