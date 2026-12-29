# memora-outreach-bot

> **TODO:** add the Instagram profile URL here once the bot is live.

Social media automation for [Memora](https://the-memora.com), the AI study tool I'm building for 13-18 year-olds. One daily run makes everything we post: **five reels** that explain something from school in 3D: small stories with people and reels that show the app, two of one and one of the other in turn, and two with only music. It stops at a human: I approve or reject every post in the run's chat, and only then do the approved ones go out, on Instagram and YouTube. The database holds Instagram to **12 posts a day**; anything over is dropped, never queued, and the run tells me.

This repository is public so that Claude can read it from scheduled cloud runs. Commit history starts fresh as of 2026-09-11: older commits had exposed a Supabase anon/publishable key (since rotated) in a planning doc that never should have been committed. Squashing was simpler than rewriting 14 commits to scrub it out.

## reels (`reels/`)

A reel explains one surprising thing: why a tower of straight sticks looks curved, why astronauts float, why the ugliest golf ball flies furthest. With a voice it lasts 32 to 42 seconds. Every sentence has a picture of its own, a 3D scene built in code for that sentence, and nothing on screen comes from a video generator. The whole run is unattended, so it's built to fail loudly instead of guessing.

One or two reels a day are stories with people, made of clay: a boy with goggles and a lantern, the same in every story, gets laughed at by somebody who is far too sure, and turns out to be right. The reason is the topic. The people are made up; the science and the history are checked. They mention the app in one line: "If you used Memora, you'd know that a smooth ball drags a huge pocket of messy air behind it." The others show the app: for a few seconds a window with a real recording of Memora building a course, a quiz or flashcards on that very topic. The two music reels are shorter, 15 to 28 seconds: a few lines on the screen, on the beat, over one thing that is satisfying to watch.

### how a reel gets made

1. **The topic.** `topics.json` holds the topics. `plan/history.py` picks today's five from what was posted before, with a story shape and a music track for each, so the feed doesn't fall into one pattern. The session doesn't choose.
2. **The plan.** The session writes a script, a short program that works out and asserts every number in it (`compute.py`), and a scene in TypeScript with a camera and a drawing for every shot. `KIT.md` is its guide, `examples/` has four complete reels. `plan.sh validate` refuses clipped phrases, hard words that aren't explained, numbers that weren't checked, and the habits that make a script sound LLM-written. A fresh subagent then checks the facts.
3. **The voice** (`voice/`). One take from ElevenLabs for the whole reel, with the time of every word. The captions and the pictures hang on those times.
4. **The recording** (`capture/`), for reels with the app. It runs against a demo build of the app, a branch of the private `memora-web` repo that never merges back: every AI route there plays back pre-written content, so a recording is identical every time and can't produce a wrong answer on camera. Playwright drives headless Chromium in stepped time: the page's clock is frozen between frames, so animations stay smooth however slow a screenshot is.
5. **On the beat** (`remotion/tools/resolve_reel.py`). Lines start on the half-beat, cuts land just before the word they belong to, and the end card arrives with the last bar of the music. The voice is never cut or squeezed by more than a few percent.
6. **A look before the slow part.** `plan.sh check` draws a picture for every half second in about two minutes, measures them (does something move, is it bright enough, is the subject hidden behind the words) and puts them on a sheet the session has to look at.
7. **Drawing** (`remotion/`). three.js on the CPU, frame by frame, inside Remotion: 13 places with real light, a small set of materials and ready-made things, and clay people, sculpted in code, whose faces can laugh, shout and despair. Shots that didn't change are kept. Then the grade, the captions, the app window and the sound: the voice, one of five tracks, and effects made for what is on screen (`sound/`).
8. **The cover** is a moment of the reel with its hook in big letters.

### running unattended

Most runs happen while I'm asleep, so:

- **Temporary failures retry, permanent ones don't.** Network errors, timeouts and rate limits are retried a small, fixed number of times. A bad token or a wrong password stops at once. Every retry is written into the run's summary. One bad reel never takes the others down.
- **Secrets never touch disk in a repo.** The ElevenLabs key is a network secret the proxy attaches to requests, so the session never sees it, and the demo password is an environment variable on the routine's environment.

## images (`pipeline/`, `post-templates/`)

Until 28 December 2026 the run also made two single images a day and a carousel from each reel. Now everything goes into reels. What made the images is still here, for one I ask for myself (`RUNBOOK.md`):

- **Turns.** `pipeline/assign.py` picks the design from what was queued before, the one unused for longest first. The content step can't override it.
- **Design as code.** Templates, layouts and design rules live in `post-templates/`, and the content step reads them before writing copy. Slideshows carry no diagrams on purpose: a wrong diagram looks right and slips past review.
- **Fact-checking.** A fresh subagent with no memory of how the copy was written checks every factual claim and has to say what it actually checked, not just return a verdict.
- **Verify-and-queue.** After rendering, another fresh subagent compares the size of the file actually stored against what the Worker reported, which catches the one failure that can look like a successful upload, and only then inserts the draft. Every post gets its own subagents and posts run one at a time, so a mistake in one can't leak into another, and each post can see the ones queued before it.
- **Rendering.** Rendering runs in a separate Cloudflare Worker, `memora-render-worker`, which renders and uploads to Supabase Storage itself. Earlier attempts pushed image bytes through an LLM's tool calls, through this repo, and through Make.com; each was slow, fragile or blocked by the sandbox's network limits. This repo just queues a `render_requests` row; a database trigger hands it to the Worker. A small private repo, `memora-outreach-render-previews`, mirrors every render so the run's vision check can see it, since the container can't reach Storage directly.
- **Review.** Finished images are queued in `outreach_drafts` as `pending` until I approve or reject them.

## status

Under active, one-feature-at-a-time construction. Reels go out only after I approve them in the run's chat: one every 4 hours 45 minutes, on Instagram and YouTube (`reels/supabase/going_out.sql`).
