# One bot, new-style reels

Approved by Armaan in conversation, Dec 27 2026. Replaces `2026-12-21-outreach-one-run-design.md` for what a run makes and
the order it posts in; the rules there about approval, the limit of 12 and dropped posts stay.

## Intent

The reels were hard to tell apart from any explainer: a drawing on a plain ground, slow music, a voice reading clipped
lines. A test reel in a new style (real places, one shot per line, cuts on the beat) is the look Armaan wants everywhere.
The learning bot and the outreach bot had also grown into two versions of the same thing. So: one bot, one style.

## What a day looks like

One scheduled run (the outreach bot's) makes, in this order:

1. **2 single images** from the existing template (`post-templates/single-image-card`). Not app screenshots. Only the five
   designs about Memora doing something: course outline, chat, flashcard, study plan, deck rebuild. The four general ones
   (big number, quote, comparison, checklist) stop.
2. **4 reels** in the new style: 2 of kind **app**, 2 of kind **line**.
3. **4 carousels**, one from each reel, made of the reel's own pictures.

After Armaan's one reply, approved posts go to Instagram in this order: **images, carousels, reels**. That is 10 posts,
plus the 2 old Shorts from the backlog: the limit of 12. YouTube stays as it is (private upload, `/publish-shorts`).

The learning bot is retired. Its topics and history move here, so nothing repeats. The old slideshow stage (carousels from
the image templates) stops too.

## The reels

Every reel:

- **35–40 s**, 1080×1920, 30 fps, a new shot for almost every line, the camera moving from the first frame, cuts on the
  beat of its track, at least two different places.
- **Places** are real panoramas and materials (Poly Haven, CC0), never a plain background.
- **Voice**: Jack John, one take. **Music**: Orbit, Eclipse, Monolith, Rockets, Daybreak in rotation (105–120 BPM). *Changed 28 December 2026: all five at 120 BPM, and the music about 4 dB louder. Changed 2 January 2027: Rockets is out.*
- **"Made with Memora"** and **the-memora.com** at the bottom centre for the whole reel, above Instagram's own buttons.
- **Ends with** "To learn more, sign up today", said and on the end card.

Kind **app**: partway through, the scene blurs slightly and a window over it shows Memora working on the same topic (a
course, a quiz or flashcards being made and opened) for about 6 s, while the voice says what it is doing. It is a real
recording, as now.

Kind **line**: partway through, one line starts "If you used Memora, you'd know" and carries a real piece of the reel's
answer ("…you'd know this shape is called a hyperboloid"). It is said and shown, with the Memora mark beside it.

**Scripts** get simpler. Full sentences a person would say, everyday words, every new term explained when it first comes
up, one idea per sentence. The rule that half the sentences be five words or fewer goes, and so do echo phrases
("same curve, same waist") and fragments. The claim that sounds wrong at the start stays, and so does the call-back to it.
The subagent that checks the facts also checks that a 13-year-old could follow, line by line.

**Accuracy** stays as it is: `compute.py` asserts every number and shape in the reel, and a fresh subagent checks the claims.

## Carousels

6–9 slides at 1080×1350, drawn again from the reel's shots at full quality: a cover (the hook), one idea per slide with one
or two plain sentences, a recap worth saving, a closer with the sign-up line and the address. Alt text on every slide.
Posted by the bot itself through the `ig-staging` bucket, as the learning bot's were.

## Approaches considered

- **Extend the current kit** (drawings over a plain ground, the app part in the middle). Cheapest, but it is the look being
  replaced; its 3D layer can't do real light, places or motion blur.
- **A video-generation service.** Real-looking, but it can't be trusted with a proof, and costs per reel.
- **Chosen: a new scene kit** on the tools the bots already have (Remotion, three.js, ffmpeg), taken from the test reel and
  made general: ready-made places and materials, simple shapes, camera moves, and a shot list that times itself to the voice
  and the music. A run writes the shots; the kit does light, blur, grading, words and sound.

## How it works (decided)

- **Drawing is a function of time.** A shot is a camera and a `draw(g, s)` that places shapes for that moment. No state, so
  any frame can be drawn alone: previews, stills for carousels, motion blur, a shot redone by itself.
- **Three passes.** The 3D shots at two thirds size (the slow part, drawn on the CPU), joined and graded; then words, labels,
  app window, mark and end card at full size; then sound. Words or sound can change without drawing again.
- **The plan names the timing in words, not seconds.** Shots and sounds hang on lines and words of the script. After the
  voice is recorded, every line starts on a half-beat and every cut lands on a beat.
- **Music** is cut on bar lines so that its last hit lands on the end card, whatever the reel's length.
- **Checks before drawing**: types, movement in every shot, brightness, text inside the safe area and not overlapping, and
  the time the drawing will take. A sheet of stills per shot is looked at before anything is rendered.
- **Topics**: one list. App reels prefer the school topics, line reels the learning bot's. Topics from popular videos still
  come first. A topic already posted by either bot isn't used again while there are unused ones.
- **Database**: the new kinds in `outreach_reels`, and the outreach bot allowed to post its own carousels. One script for
  Armaan to run.
- **The improvement bot** follows one bot: it compares the two kinds, the story shapes, the tracks and the hooks, measured
  from the day of the switch, and adds its topics to the one list.

## Non-goals

- A new channel or account. More than 12 Instagram posts a day.
- Changing the image templates, the approval in chat, YouTube, or the backlog.
- Deleting the learning bot's repository or history: it gets a note that it is retired.

## Anti-goals

- A shot that only decorates. Every picture shows the thing the line says.
- Memora described with claims ("learn faster"). The app is shown doing one thing, or the line gives one real fact.
- Anything the renderer can't finish in a night. The whole run should take about three hours.

## Order of work

Built on a branch; the current runs carry on from `main` until Armaan has approved the samples: one reel of each kind, one
carousel and one image. Then the switch: he runs one SQL script and pastes two prompts, the branch goes to `main`, and the
learning bot's scheduled task is switched off.

## Left to the builder

Names and shapes of the kit's functions, the choice of places and materials (small files: the repository is cloned every
run), how much motion blur a shot gets, how many words fit the length, and the wording of checks.
