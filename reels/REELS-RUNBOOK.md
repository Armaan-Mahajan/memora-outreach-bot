# Reels RUNBOOK — the daily reels routine

This is the complete brief for the daily Claude Code routine (claude.ai/code/routines) that produces Memora's short videos
and its image posts: each reel is posted as an Instagram Reel **and** a YouTube Short (the same 1080×1920 MP4, with a
thumbnail for both), and each image post as an Instagram image or carousel. Read it in full, then read
`reels/APP-MAP.md` and `reels/KIT.md`, before doing anything (the root `RUNBOOK.md`, for the image posts, when you get to them).

**You are the planner.** Each reel is planned by you, at run time: what to show, in what order, what the voice says, how the edit
looks. `reels/plan.sh` does the mechanical work (recording the real demo app, voice, checking, rendering) and refuses anything
outside the rules. There are no templates: two reels of the same feature should not look like the same reel with the words swapped.

Every reel is a **teach reel** (2026-12-13 rework): it teaches one basic high-school idea the way the learning bot
(memora-teaching-bot) does, with the same hook and the same 3D look, and Memora is the bridge in the middle. The voice asks
Memora about the topic, the real app generates something for it, then "Now that I've learnt it from Memora, let me take you
through it…" and the rest is the lesson. `reels/examples/r1-orbit-falling/` is a complete worked example; read it.

Creative freedom stops at facts and safety. Every claim must be true of the product and visible in the reel. If something goes
wrong that this runbook doesn't cover, stop and report. Posting nothing is better than posting something wrong.

## What a run produces
**2 reels** a run, one run a day (unless the routine's prompt says otherwise; `history.py assign` gives 2, and the features
course, quiz and flashcards rotate across runs, least recently sent first), delivered as
`<ISO date>-reel 1.mp4` … `<ISO date>-reel 2.mp4` (date in IST), each with its thumbnail `<ISO date>-reel <n>-thumbnail.jpg` (and `-thumbnail-alt.jpg`
if the plan has one), in this session's chat for Armaan to review (stage 9). Then **5 image posts**: 3 single images and 2
carousels (slideshows), made with the root `RUNBOOK.md`'s stages and delivered to the same chat ("Image posts"). Nothing is
posted anywhere before Armaan's verdict. Later in the same session he says which reels and images are approved; you write the
reels' Instagram and YouTube text, record both verdicts, upload the approved Shorts to YouTube as private, and post the
approved reels and images to Instagram (see "After review"). Instagram takes at most 12 posts a day across both Memora bots;
the database drops anything over that, and you say so.

## Which reels today — and never repeating a posted one
Every reel sent for review is recorded in the `outreach_reels` table (memora-outreach Supabase) with its type, topic, hook and
voiceover, and Armaan's verdict (approved = posted, or rejected). Today's reels come from that history, not from guesswork:
- **`reels/plan/history.py assign`** picks today's features (`course`, `quiz`, `flashcards`: one of each on a 3-reel day, in the order
  sent least recently) and each reel's topic and shape. Topics are the `topics.json` entries marked `"reel": true` (Math, Physics,
  Chemistry; basic high-school ideas): never one posted in the last 90 days (as a reel or as a single-image or slideshow post),
  never one the learning bot has posted (`--skip-topics`, stage 3), never one sent for review in the last 14 days, least
  recently used first, levels alternating, no two reels on the same subject. Topics from popular videos (`"research"` in
  `topics.json`; memora-improvement-bot's weekly run adds them) come before all others until each has been used once, even
  two of one subject. **Use its assignment as given**: it's the cheapest, most reliable layer against repeats.
- Its `recent_by_type` lists the last reels of each of today's features (hook, format, topic, verdict). Read them before
  planning: today's reel must take a **different angle**, not reword an old one.
- **`plan.sh validate`** then refuses a plan whose hook matches an earlier reel's, or whose voiceover shares most of its words
  with an earlier reel of the same type (posted reels count for a year, unposted ones for 30 days), or that doesn't match the
  assignment (type, topic slug, reel number).
- **Slugs** start with the assigned reel number: `r1-…`, `r2-…` (that's also the delivered file's number).

## The reel
Every reel has the same five parts, in this order (`plan.json` `timeline`; `teach_rules.py` enforces it):

| Part | Segment(s) | What happens |
|---|---|---|
| Hook | `hook` (scene, `"dur": "fit"`) | The 3D teach scene **frozen on its payoff picture**, the title block (kicker, a claim title, an italic subtitle), and line 1: the claim, said flat, not a question. This frame is also the cover. |
| Ask | optional `ask_…` scenes, then `ask` (footage) | The voice asks Memora in the first person ("So I asked Memora to…") over the real app generating something for the topic. The app is a bridge, not a tour: no walkthrough, no clicking through every screen. |
| Turn | `turn` (footage) | One line that names Memora and hands over: "Now that I've learnt it from Memora, let me take you through it." (your own words, same idea). |
| Teach | `teach` (+ optional `teach_…`), scenes, `"dur": "fit"` | The lesson, in the learning bot's kit (`../../teach`: `<Stage3D>`, solids, tubes, balls, the title, captions). It builds to the payoff line (id `"payoff"`), which calls back to line 1 or the title. |
| Outro | `outro` (scene, 3 s) | The end card: Memora, a sign-up line, `the-memora.com`. `<TeachReel>` draws it. |

What the app generates (`feature`, rotated by `assign`):

| `feature` | The app part shows | Start URL | Content |
|---|---|---|---|
| `course` | Memora Agent turning the prompt into a course: the outline building (sped up), then one thing from inside it (a flashcard, a lesson heading). | `/agent` | `content/course.json` |
| `quiz` | A quiz generated from the prompt, and one question answered. | `/quizzes` | `content/quiz.json` |
| `flashcards` | A deck generated from the prompt, and one card flipped. | `/flashcards` | `content/flashcards.json` |

The old `agent` type is now `course`; `autopilot`, `overview` and `adaptive` are retired.

**Shapes.** `assign` gives each reel a shape from the learning bot's set (KIT.md "Shapes"): `puzzle`, `build-up`,
`wrong-guess`, `picture-first`, `backwards`. The shape decides how the teach part is told; the five parts stay the same.

**Numbers and pictures are computed.** Every plan folder has a `compute.py` that works out every number and every path or
shape the teach part shows, asserts each claim, and writes `data.json` (`plan.sh validate` runs it first). The scene reads
`./data.json`; it never hard-codes a number. A number the voice says outside the ask and turn lines must be in `data.json`
and in the generated content (spelled-out numbers count). This is the accuracy layer: if a claim can't be computed and
asserted, don't make it.

**Length.** 35–45 s (`seconds`; short-first since 2026-12-19: on YouTube the shorter reels perform best), 5–20 voice lines, at most 1000 characters, every line with an `id`.

## Voices
ElevenLabs, model `eleven_v4`, from the roster in `reels/config.json`: one voice, **Clyde** (male, British, deep,
deadpan), the same voice as the learning bot, so every Memora reel sounds like one channel (Armaan, 2026-12-21). Every
reel uses it (`"voice": "Clyde"`); no rotation. Male voices only. Clyde is dry by nature, which suits the attitude
(KIT.md "Attitude"): let the words carry the joke and keep the delivery matter-of-fact.
The voiceover is spoken as **one take** of all the lines in order, then cut into lines (`voice/take.mjs`), so the voice
keeps one pitch and pace from start to finish. Write the lines so they read as one performance in that order.

## Content rules (non-negotiable)
Audience is 13–18. Deadpan, knowledgeable peer talking to another student (KIT.md "Attitude"), not SaaS copy. No user or scale counts, no manufactured urgency or
streak guilt, no claims that aren't visible in the reel or true of the product, no curriculum names inside generated content.
Memora is in beta: confident, never implying more scale or polish than exists.
**Ending:** the voiceover ends on the payoff line, which calls back to the hook. It never reads out the web address
("the-memora.com", "memora dot com"). The end card carries the sign-up line (default "Sign up free. Learn anything this
way."; `<TeachReel endLine>` for your own, never pressure) and the address, on screen.

## Retrying temporary failures
- **Your Supabase calls** (stage 0 `get_project`, stage 3's history `select`s, stage 9's SQL, the image posts' SQL): on a *connection* problem (timeout, "connection
  terminated", reset/refused, "fetch failed", 5xx), `sleep 60` and retry, then `sleep 180` and retry once more. Any other error
  stops the run: permission errors, refusals, a paused project.
- **Inside `plan.sh`**: clone, installs, demo reset, recordings, TTS and renders retry themselves a bounded number of times;
  `prepare` restarts itself once after 15 minutes if it fails before recording. Bad credentials are never retried.
- **Your repairs** (stage 7) are bounded: at most **3** fix attempts per reel. Then drop it.

## Stages

### 0. Check the Supabase project is awake
Supabase MCP `get_project` for `dtyiuknezuzqohdxicbg` (memora-outreach). If not `ACTIVE_HEALTHY`, stop and report
"memora-outreach is paused — restore it in the Supabase dashboard, then re-run." Never restore it yourself.

### 1. Find the code
The routine attaches three repositories, each already cloned on its default branch: `memora-outreach-bot` (this pipeline),
`memora-web` (the app; `plan.sh` switches it to the `demo-recording-mode-v2` branch itself) and `memora-reels` (private, the
fallback delivery place if this session can't send files into the chat). Find their folders and give them fixed names:
```bash
for d in "$PWD" "$PWD"/.. ~ /home/*; do for r in "$d"/*/; do u=$(git -C "$r" remote get-url origin 2>/dev/null) || continue
  case "$u" in *memora-outreach-bot*) ln -sfn "${r%/}" ~/ob;; *memora-web*) ln -sfn "${r%/}" ~/mw;; *memora-reels*) ln -sfn "${r%/}" ~/reels-out;;
    *memora-outreach-render-previews*) ln -sfn "${r%/}" ~/previews;; esac; done; done
ls -l ~/ob ~/mw ~/reels-out ~/previews
```
If `memora-outreach-bot` or `memora-web` is missing, stop and report which (the routine's repository list needs fixing);
`memora-reels` is only needed for stage 9's fallback. `memora-outreach-render-previews` (private: the render worker pushes a
copy of every image post's render there) is needed for the image posts: if it's missing, make the reels, skip the image
posts and say so in the report. Never clone anything yourself.

### 2. Secrets (nothing to fetch)
The routine's cloud environment supplies both, and you never handle either value:
- `DEMO_PASSWORD` is an environment variable on the environment; `plan.sh` reads it itself.
- The ElevenLabs key is a **network secret** on the environment: the proxy adds it to requests for `api.elevenlabs.io` after
  they leave this session, so it isn't in your environment or on disk, and `plan.sh` doesn't need it.

Never read secrets from Vault, never write a secret to a file, and never print the environment (`env`, `printenv`,
`echo $DEMO_PASSWORD`). If `plan.sh` stops with "DEMO_PASSWORD not set" or "ElevenLabs refused the voiceover request", the
environment needs fixing: stop and report that line **and both `elevenlabs check` lines from `run.log`** word for word (they
hold ElevenLabs' own error code, e.g. `needs_authorization` = no key reached it, `invalid_api_key` = a wrong key,
`missing_permissions` = the key can't do text to speech). Don't go looking for the values anywhere else.
(memora-web needs no token: the routine's GitHub access covers the attached repository.)

Before planning anything, check the voiceover will work (one tiny real request, a few characters of credit):
```bash
node ~/ob/reels/voice/check.mjs
```
`ok` → carry on. Anything else → stop and report its two lines word for word; planning reels that can't be voiced wastes the run.

### 3. Plan the reels
1. Get today's assignment (`mkdir -p ~/reels-run/history` first). Run these three queries with the Supabase connector (`execute_sql` on `dtyiuknezuzqohdxicbg`) and save
   each result, as the plain JSON array of rows, with the file-writing tool:
   ```sql
   select run_date, reel_no, slug, reel_type, topic, topic_subject, topic_level, hook, format_summary, vo_text, status, caption, created_at
   from outreach_reels order by created_at desc limit 400;
   ```
   → `~/reels-run/history/reels.json`
   ```sql
   select topic, headline, caption, created_at from outreach_drafts where created_at > now() - interval '120 days' order by created_at desc;
   ```
   → `~/reels-run/history/drafts.json`
   ```sql
   select distinct topic_slug as slug from teaching_posts where status = 'approved';
   ```
   → `~/reels-run/history/teaching.json` (the learning bot's posted topics: an outreach reel never teaches one again). Then:
   ```bash
   python3 ~/ob/reels/plan/history.py assign --reels ~/reels-run/history/reels.json --drafts ~/reels-run/history/drafts.json \
     --skip-topics ~/reels-run/history/teaching.json --topics ~/ob/topics.json --date $(TZ=Asia/Kolkata date +%F) > ~/reels-run/assignment.json
   ```
   It prints today's reels, each with a shape. If it reports a PROBLEM (no eligible topic left), stop and report it.
2. Read `recent_by_type` in `assignment.json`. Within the assigned type, topic and **shape** (KIT.md "Shapes"), the angle and
   look are yours: plan it fresh, different from those reels and from any example. Set `plan.topic.slug` to the assigned
   topic's slug and `plan.shape` to the assigned shape (`shape_alt` only if the reel truly can't take it; say why in the report).
   A topic with `research` is popular in other people's Shorts; its `notes` say how they tell it. Take a different angle,
   with a title, a script and pictures of your own.
   Before writing any voice line, read KIT.md "Narrate the screen" and "How it should sound", then the `feedback` lines in
   `assignment.json` (from `reels/feedback.md`): adjustments measured on how earlier reels actually did, kept current weekly
   by memora-improvement-bot. Apply each one that fits today's reels. KIT.md's content rules and the accuracy checks still
   win over any of them; if a line clashes with one, follow the rule and say so in the report. Never edit `feedback.md` or
   `steering.json` (the weights behind the type and shape picks) yourself.
3. Write each plan in `~/reels-run/plans/<slug>/` following KIT.md: `plan.json`, `compute.py`, `content/`, `capture.json`,
   `Reel.tsx`. Read `reels/examples/r1-orbit-falling/` first. Read the working scripts in `reels/capture/reels/*.json` and
   APP-MAP.md before writing any `capture.json`; use only selectors APP-MAP.md lists or a working script uses.
4. For content you wrote (`content/*.json`, `compute.py`, voice lines, on-screen copy), get a fact-check: spawn one subagent per
   run with the plans' text and compute.py, and ask it to flag anything factually wrong for the stated level, and any claim the
   scene shows that compute.py doesn't assert. Fix what it flags.
5. `bash ~/ob/reels/plan.sh validate <slug>` for each (it includes the shape, the voice lint and the no-repeat check against
   `assignment.json`). Fix until every plan passes; a repeat means a new angle, not a light rewording, and a voice-lint flag
   means rewriting the line the way you'd say it, not a synonym.

### 4. Record (background)
```bash
cd ~ && (MEMORA_WEB=$(readlink -f ~/mw) WORK=~/reels-run setsid nohup bash ~/ob/reels/plan.sh prepare > ~/reels-console.log 2>&1 < /dev/null &)
```
Then every 8 minutes: `sleep 480; cat ~/reels-run/status.json` (only `prepare` / `record` / `finish` write it; a `"failed"` there is real). It builds the app (≈10 min), then per reel: content → reset →
record → voice. Recording runs roughly 10–13× slower than the clip. `"state": "done"` → stage 5. `"failed"` → stage 8.
No change for 40 minutes → treat as failed ("stalled at <stage>").

### 5. Check each reel
For each slug that wasn't dropped (`ls ~/reels-run/dropped-*.txt` lists dropped ones with reasons):
`bash ~/ob/reels/plan.sh check <slug>`. It fits the voice to the real recording, type-checks, and renders stills to
`~/reels-run/check/<slug>/`, including `thumbnail.jpg` (KIT.md "Thumbnail"), which it checks against Instagram's 3:4 grid
crop (`thumbnail.txt`; `thumbnail-grid.jpg` is the crop as the grid shows it). On failure read `error.txt`.

### 6. Look
Read `check/<slug>/sheet.jpg` (and individual `seg-*.jpg` where needed). Then `lines.jpg` against `lines.txt`: every line's
frame must show what the line and its `shows` say (KIT.md "Narrate the screen"). If it doesn't, retime the line (`at`) or
rewrite it to what is on screen → `check` (a new script means `plan.sh voice <slug>` first). Flag: an error page, login screen, blank or white window,
404, a stuck spinner, wrong content, text outside the safe area or overlapping, captions missing where the voice speaks, a scene
that says something the footage doesn't show.
Then `thumbnail.jpg` and `thumbnail-grid.jpg` (and the alt): **the payoff picture** (the 3D scene as it stands at the
payoff, with the claim title and the "Made with Memora" chip; KIT.md "Thumbnail"), the title readable at phone-grid size, the
picture saying something on its own (not an empty stage or a half-built shape), nothing half-animated. If not, change
`show` in `Reel.tsx`, the scene, or `"thumbnail"` in `plan.json` → `check`.

### 7. Repair (≤ 3 attempts per reel)
| Problem | Fix, then |
|---|---|
| Reel code / scene design / timeline / voice timing | edit `Reel.tsx` / `plan.json` → `check` |
| Voice script or voice changed | edit `plan.json` → `plan.sh voice <slug>` → `check` |
| Dropped with "the take is silent from line N" (ElevenLabs returned a take with the voice missing; the voice step refuses it so the reel can't go out quiet) | delete `~/reels-run/dropped-<slug>.txt` → `plan.sh voice <slug>` **once** → `check`. Silent again: drop it and quote both messages in the report |
| The recording is wrong (wrong page, missed step), or `check` says RECORDING UNREADABLE | edit `capture.json` (+ `content/`) → `plan.sh record <slug>` (run it in the background like stage 4) → `check` |
After 3 failed attempts, drop the reel: write the reason to `~/reels-run/dropped-<slug>.txt`.

### 8. Finish
`bash ~/ob/reels/plan.sh finish` (renders every checked reel, loudness, verify; ≈5 min per reel — run it in the background like
stage 4 if more than 3 reels). Then read each `~/reels-run/out/<slug>-sheet.jpg` once more and `out/summary.json`.

### 9. Deliver
`finish` copies every passing reel to `~/reels-run/out/deliver/` as `<ISO date>-reel <n>.mp4`, with
`<ISO date>-reel <n>-thumbnail.jpg` (and `-thumbnail-alt.jpg`) beside it.
Put them **in this chat**, where Armaan reviews them:
1. Look for a tool that sends files to the user (`SendUserFile`; if your tool list only names it as deferred, load it with
   ToolSearch first). It only sends files from folders the chat can open (`~` is `/root`, which it can't): first copy every
   file in `deliver/` (reels and thumbnails), names unchanged, into your scratchpad directory (the one your system prompt names), then send those copies in **one**
   call (`status: proactive`, `display: render`). They appear in this session's chat and on Armaan's phone. That's the delivery;
   skip step 2.
2. Only if no such tool exists in this session: push them to the private `memora-reels` repository instead and put the branch link
   (`https://github.com/Armaan-Mahajan/memora-reels/tree/claude/reels-<date>/<date>`) at the top of your report:
   ```bash
   D=$(TZ=Asia/Kolkata date +%F); cd ~/reels-out && git checkout -b "claude/reels-$D" && mkdir -p "$D" && cp ~/reels-run/out/deliver/*.mp4 ~/reels-run/out/deliver/*.jpg "$D"/ \
     && git add "$D" && git commit -m "Reels for $D" && git push -u origin "claude/reels-$D"
   ```
Then record what you sent (this is what keeps tomorrow from repeating today):
```bash
python3 ~/ob/reels/plan/reel_sql.py sent ~/reels-run/plans ~/reels-run/out/summary.json > ~/reels-run/history/sent.sql
```
Run that SQL exactly as printed with `execute_sql` (never hand-write it). It returns one row per reel with status `sent`.
Report: one line per reel — `reel <n>`: type, topic (and "from popular videos" if the assignment gives it a `research`
date), voice, length, OK or FLAGGED (what you saw), and its thumbnail's grid-crop line from `check/<slug>/thumbnail.txt`
(e.g. "thumbnail: hook inside the 3:4 crop, y 727–920"); dropped reels with reasons;
total run time; the `hardware` line from summary.json; every retry (yours + summary.json `retries`, with `run_attempt` if 2), or
"no retries". Then go straight on to the image posts (next section); the request for a verdict comes at their end.

**No fallback reels.** If `prepare` fails outright, report the failure, then still make the image posts. (`run.sh`, the old
fixed pipeline, would only re-send the same four reels every day, so it is not a daily fallback.)

## Image posts
Once the reels are delivered, make today's image posts with the root `RUNBOOK.md` (read it in full first): its **Stages 0–8**
for each post, one post at a time, **3 single images** (posts 1–3, `--format single_image`), then **2 carousels** (posts 4–5,
`--format slideshow`; a slideshow is posted as a carousel). Run its commands from `~/ob` and keep its files under `~/work`, as
it says. Its own rules hold inside its stages: a fresh **Sonnet** subagent per post for the Stage 3 fact-check and another for
the Stage 8 upload check, every caption through `voice_lint.py caption` in Stage 2 before the draft is queued (the draft's
caption is exactly what Instagram gets, and it can't be changed later), and one failing post doesn't stop the others. Each
post ends at Stage 8 with its draft queued as `pending` and its id in `~/work/post-<n>/draft_id.txt`. That file is how the
verdict and the posting find the draft: never write anything else to it. (The old Stage 9 report and review dashboard are gone:
Armaan reviews image posts here.)

**Deliver** each queued image post to this chat, **one file message per image post**: copy its JPEGs from
`~/previews/preview/<render_requests id>/` (`1.jpg` for a single image, `1.jpg` … `<n>.jpg` for a carousel, in order) into your
scratchpad directory as `<ISO date>-image <n>-<k>.jpg`, then one `SendUserFile` call per post with all of its files
(`status: proactive`, `display: render`) and a `caption` holding: `image <n>`, single image or carousel, the layout or topic,
any Stage 3 / Stage 7 flags, then the caption and its 5 hashtags exactly as queued. (If no file-sending tool exists, put the
same text in the report and say the images are in `memora-outreach-render-previews` under `preview/<render_requests id>/`.)

Report: one line per image post: `image <n>`: single image or carousel, layout or topic, headline, its draft id, and
**queued**, **queued with flags** (what was flagged) or **failed** (the stage and the reason). End the report with: "Tell me
which reels and images are approved (e.g. "reels 1, 2; images 1, 3, 4"), and I'll write the reels' Instagram and YouTube text
and post the approved ones."

## After review: Instagram and YouTube text
Armaan replies in this session with the approved reels and images (e.g. "reels 1, 2; images 1, 3, 4"); every reel and image
post sent today is approved or rejected, and one he doesn't name is rejected. If the reply is unclear about any post, ask
before recording anything. The image posts' text was written before review (see "The image posts' verdict" below); the rest of
this part is about the reels. Every approved reel goes out twice: as an Instagram
Reel and as a YouTube Short. Every word on both follows the content rules: only what the reel itself shows (its plan.json,
voiceover and on-screen copy), never a feature, number or claim it doesn't support; no user counts, no urgency, minor-safe.
Read the caption rules in the repo's root `RUNBOOK.md` (the hashtag rule under "Hard rules" and the caption paragraph under the
content stage), `claude-knowledge/brand-voice.md`, and the real examples' `caption` / `hashtags` in
`post-templates/single-image-card/layouts/*/content-*.json`.

**Instagram**
- *Cover title:* the hook exactly as the thumbnail shows it. The cover image is `-thumbnail.jpg` (or the alt, if Armaan prefers).
- *Caption:* the **same style as the single-image posts**, with the reel's dry edge (KIT.md "Attitude"): 2-4 short
  paragraphs; a deadpan, knowledgeable peer talking to another student, not marketing copy; a couple of emoji where a real study account would use them; end with "Link in bio."
  - **Open with a short sentence that stands on its own.** A reel shows about 44 characters before "more". The whole first
    line stays within 125 (reels are shown in the feed too).
  - **Call the topic by its name in the words**, once is enough: the name a student would type into search
    ("Newton's third law", "collision theory", "permutations"). Instagram search reads the caption; a hashtag alone doesn't count.
  - **Never ask for an answer** ("tell us…", "comment…", "what do you think?"): comments are off on every Instagram post.
    A question to think about is fine.
- *Hashtags:* exactly 5. Four are tied to the reel's content and audience (a mix: one subject-specific, one study-culture,
  one broader), plus `#memora` last.

**YouTube Shorts**
- *Title:* ≤ 100 characters including hashtags; specific and true, the reel's hook in a viewer's words. It ends with 2-3
  hashtags: `#shorts` plus 1-2 tied to the content (e.g. `#studytok`, `#biology`). Hashtags go after the text, never in the middle.
- *Description:*
  - two short paragraphs on what the reel shows;
  - a blank line, then `Learn it, then actually remember it: the-memora.com` ("link in bio" means nothing on YouTube);
  - a blank line, then exactly 3 hashtags on the last line, none repeating the title's, the last `#memora`.

  YouTube shows the title's hashtags above the title instead of the description's, so the two sets must differ.
- *Tags:* one comma-separated line, specific tags first, broader ones after, `memora` last. At most 480 as YouTube counts them
  (YouTube's limit is 500).

Before replying, check every reel's text:
- Instagram: write the caption to `~/reels-run/history/caption-<n>.txt` and run
  `python3 ~/ob/reels/plan/history.py check-caption ~/reels-run/history/caption-<n>.txt ~/reels-run/assignment.json`. If it's
  flagged, rewrite it until it isn't (a different opening line and angle, not synonyms). Then
  `python3 ~/ob/reels/plan/voice_lint.py caption ~/reels-run/history/caption-<n>.txt --kind reel --topic "<the topic's name, as a student would search for it>"`:
  the three rules above and the same written-not-said habits as the scripts (KIT.md "How it should sound"). Rewrite until it
  passes; pick the name from the assignment's topic, not from what the caption already says. Then write `~/reels-run/history/ig-<n>.txt`: the
  caption, a blank line, then the 5 hashtags on one line (exactly what gets posted to Instagram).
- YouTube: write `~/reels-run/history/yt-<n>.json` (`{"title": "…", "description": "…", "tags": "a, b, …, memora"}`, exactly
  what will be pasted) and run `python3 ~/ob/reels/plan/yt_meta.py ~/reels-run/history/yt-<n>.json`. Fix whatever it flags and
  run it again until it passes.

**Upload to YouTube, private.** For each approved reel, once its `yt-<n>.json` passes, upload it and put it on the waiting
list; Armaan's `/publish-shorts` (on his Mac) waits for Studio's checks, sets the related video and makes it public. `D` is the
IST date in the file names, `<mp4>` is `~/reels-run/out/deliver/$D-reel <n>.mp4` (quote it: it has a space), `H` is
`~/reels-run/history`, and `U` is `python3 ~/ob/reels/plan/yt_upload.py`:
1. If `$H/video-<n>.json` already exists, this reel is uploaded: go to step 5.
2. `$U start-sql $H/yt-<n>.json "<mp4>" --bot outreach --date $D --post <n>`, run the printed SQL with `execute_sql`
   exactly as printed, and save the whole result to `$H/start-<n>.txt`. If it fails with `already uploaded: <id>`, the reel
   is on the list already: say so in the reply and move on. Any other error: don't upload this reel; say why in the reply
   (Armaan uploads it by hand).
3. `$U save-url $H/start-<n>.txt $H/url-<n>` (it prints only `saved`). The URL file is a one-time upload link: never print,
   `cat` or quote it.
4. `$U put $H/url-<n> "<mp4>" --out $H/video-<n>.json`. Exit 3 (the link expired): back to step 2. Exit 5 (the connection
   kept dropping): run the same `put` once more; it picks up where it stopped. If that fails too, stop and say so. Exit 4:
   YouTube refused the file; stop and put its message in the reply. Exit 6: this environment doesn't allow
   `www.googleapis.com`; stop uploading and tell Armaan to add it to the environment's allowed hosts. If `video-<n>.json` says `"privacy"` is anything but `"private"`, stop and tell Armaan.
5. `$U queue-sql $H/video-<n>.json $H/yt-<n>.json --bot outreach --date $D --post <n> --slug <slug>` and run the printed
   SQL with `execute_sql` exactly as printed.
Never start a second upload for a reel: a `put` that exited 0 is done, even if a later step failed.

Reply in the chat itself, never as an attached file (no `SendUserFile`, no `.txt` attachments). For each approved reel, a
one-line heading with its file name, then:

**Instagram**
- the cover title, in its own fenced `txt` block;
- the caption, a blank line, then the 5 hashtags on one line, all in one fenced `txt` block (the text of `ig-<n>.txt`);
- *Posting to Instagram by itself after the verdict* (Post to Instagram below; it sets the AI label).

**YouTube Shorts**
- the title, in a fenced `txt` block, with its character count after the block;
- the description, in a fenced `txt` block;
- the tags, in a fenced `txt` block, with yt_meta's count after the block;
- *Uploaded as private: `<video id>`. Run `/publish-shorts` on your Mac to publish it.* (Or why it wasn't uploaded.)

The upload sets the YouTube audience itself: not made for kids, no age restriction, "altered or synthetic content" = yes.

Each block holds exactly what gets pasted (the chat shows a copy button on each): no headings, quotes or notes inside it. For
example:

`2026-10-14-reel 1.mp4`
````
**Instagram**
```txt
One prompt. A whole course.
```
```txt
<caption paragraphs>

#tag1 #tag2 #tag3 #tag4 #memora
```
*Posting to Instagram by itself after the verdict.*

**YouTube Shorts**
```txt
<title> #shorts #studytok
```
(54/100 characters)
```txt
<paragraph 1>

<paragraph 2>

Learn it, then actually remember it: the-memora.com

#studytips #revision #memora
```
```txt
ai study tool, ai course generator, revision, memora
```
(52/500 as YouTube counts)
*Uploaded as private: `AbCdEfGhIjK`. Run `/publish-shorts` on your Mac to publish it.*
````
Then, for each approved image post, one line: `image <n>` (single image or carousel): *Posting to Instagram by itself after
the verdict* (its caption is in its delivery message).
Anything else you want to say (what you changed after a check-caption flag, say) goes outside the blocks.

Then record the verdict: write `~/reels-run/history/verdict.json` (every reel sent today is either approved or rejected):
```json
{"approved": [{"reel_no": 1,
   "instagram": {"cover_title": "…", "caption": "…", "hashtags": ["#…", "#…", "#…", "#…", "#memora"]},
   "youtube":   {"title": "…", "description": "…", "hashtags": ["#…", "#…", "#memora"], "tags": ["…", "memora"]}}],
 "rejected": [2, 3]}
```
Run `python3 ~/ob/reels/plan/reel_sql.py verdict <date> ~/reels-run/history/verdict.json` and run its SQL with `execute_sql`
exactly as printed. It stores the Instagram caption and hashtags in their usual columns, and the whole set in `platforms` once
that column exists (`platforms_column` in its result says whether it does; either way is fine). If Armaan later changes the text
or his mind, write the new verdict and run it again.
(If the session was restored after being idle and `~/reels-run` is gone, redo stage 1's lookup, re-run stage 3's three queries and
`assign` with today's date to rebuild `assignment.json`, and write the files again.)
If the reels went out by branch (stage 9 step 2), also commit the same text as `<date>/captions.md` on that branch and push
it (if the session was restored after being idle and `~/reels-out` is gone, redo stage 1's lookup and
`git checkout claude/reels-<date>` first).
Instagram: you post each approved reel and image post yourself, right after the verdicts (Post to Instagram below). YouTube: the Short is
uploaded as private and waits on the list until Armaan runs `/publish-shorts`; nothing is ever made public from here.
If he asks for changes, revise and reply again (a reel already on Instagram keeps its caption: Armaan edits it there).

### The image posts' verdict
Write `~/work/images-verdict.json` with the file tool: `{"approved": ["<draft id>", …], "rejected": ["<draft id>", …]}`,
every image post queued today in exactly one list, each by the id in its `~/work/post-<n>/draft_id.txt` (a failed post has no
draft and is in neither). Then:
```bash
cd ~/ob && python3 pipeline/publish.py verdict-sql --verdict ~/work/images-verdict.json > ~/work/verdict.sql
```
(Exit 2 means the file is wrong: it says why; fix the file.) `Read` `verdict.sql` and run it with `execute_sql` **exactly as
written**. It sets each draft to `approved` or `rejected` and returns **one row per draft** it changed. Count them: fewer rows
than ids means some drafts weren't `pending` any more (a verdict was already recorded for them); name those in the reply, and
post only drafts whose returned status is `approved`. This is the only way a draft's status changes in this run, and it's
final: if Armaan changes his mind afterwards, tell him it can't be changed from here. An image post's caption can't be
changed either: he can reject it, or approve it and edit the caption on Instagram once it's posted.
(If the session was restored after being idle and `~/work` is gone, the draft ids are in the image posts' report lines: write
each `draft_id.txt` again from there.)

### Post to Instagram
Each approved reel and image post is posted by you, now, once its verdict is recorded (the database refuses one that isn't
approved). Post in this order: **reels, then carousels, then single images**. Instagram takes at most **12 posts a day** (the
IST calendar day) across both Memora bots and the old-Shorts backlog, counted as each post is reserved, so on a full day the
order decides what goes up. The database holds the Instagram key and makes every Instagram call; for a reel you only stage the
files, for an image post not even that. A reel goes up on the grid with the AI label ("AI info") on and comments off; an image
post without the AI label, comments off. That's fixed in the database, not up to you.

`G` is `python3 ~/ob/reels/plan/ig_post.py`, `H` is `~/reels-run/history`, `D` is the IST date in the file names,
`<mp4>` is `~/reels-run/out/deliver/$D-reel <n>.mp4` and `<cover>` is `~/reels-run/out/deliver/$D-reel <n>-thumbnail.jpg`
(the alt, if Armaan preferred it); quote both, they have spaces. `<slug>` is the reel's plan folder name.

0. Once per run: get the project's publishable key with the Supabase connector (`get_publishable_keys`, project
   `dtyiuknezuzqohdxicbg`; the `sb_publishable_…` key, or the legacy `anon` key if that's all there is) and write it to
   `~/.ig-key` with the file tool, then `chmod 600 ~/.ig-key`. It is a public key that can only touch the files of an open
   reservation, but don't print or quote it anyway.
1. `$G reserve-sql --bot outreach --date $D --post <n> --slug <slug> --caption-file ~/reels-run/history/ig-<n>.txt`, run
   the printed SQL with `execute_sql` exactly as printed. It returns the staging name `S` (a uuid), or `dropped`.
   - `dropped`: today's 12 Instagram posts are used up. The database has recorded this reel as dropped and it is never
     posted: skip the rest of the steps for it (nothing to put, fail or delete) and don't try it again. Its line says
     *Dropped: over today's limit of 12*. Its YouTube Short is unaffected. (The error `dropped: over today's limit` means
     the same: it was dropped earlier.)
   - `already posted: <link>`: it's on Instagram already; say so and move on.
   - `…still processing; check the profile…`: an earlier try may have gone live. Don't post; tell Armaan to check
     the profile (instagram.com/get_memora).
   - `not approved`: the verdict wasn't recorded; record it first. Any other error: don't post this reel; say why.
2. `$G put S "<mp4>" --cover "<cover>" --key-file ~/.ig-key --out $H/ig-urls-<n>.json` (prints only `uploaded`; the
   URLs file is private: never print or quote it). Exit 5 (it kept failing): run it once more. Exit 4 (Storage
   refused), a second exit 5, or exit 6 (this environment doesn't allow `dtyiuknezuzqohdxicbg.supabase.co`: tell Armaan
   to add it to the allowed hosts): `delete` (step 4), then `fail-sql` with the reason (step 6), and stop for this reel.
3. `$G start-sql S $H/ig-urls-<n>.json`, run it with `execute_sql` (it checks the daily quota, then hands Instagram the
   file). It returns the container id. An error: `delete`, then `fail-sql` (in that order: once the reel is marked
   failed, its staged files can't be deleted from here), stop for this reel.
   Then `$G status-sql S` with `execute_sql`, about once a minute (`sleep 60` between), at most 5 times, until
   `status_code` is `FINISHED` or `ERROR`.
4. **Always** `$G delete S --key-file ~/.ig-key` now, whatever happened (Instagram has the file once it's `FINISHED`). It
   prints `deleted`. If it fails, carry on, and say in the reply that a staged file is left over.
5. `FINISHED`: `$G publish-sql S` with `execute_sql` → `{media_id, permalink, comments_off}`. The database turns the post's comments off right after publishing
   (comments stay off on every Instagram post; YouTube keeps them). `comments_off` false: it's live, but say *comments
   still on* in its line below (the database keeps the reason in the row's note). If publishing errors, it may be live, so
   **don't** run `fail-sql`: `sleep 60`, then `$G status-sql S`. `PUBLISHED` or `FINISHED`: run `$G publish-sql S` once more
   (if the first try went live, the database records that post instead of posting again). Anything else, or a second
   error: stop for this reel and tell Armaan to check the profile.
6. `ERROR`, or still not finished after 5 checks: `$G fail-sql S --note "<status, or 'still processing after 5 minutes'>"`
   with `execute_sql`. Nothing was posted. Never reserve this reel again in this run.

After the last reel: `$G leftovers-sql` with `execute_sql`. If it lists any names (other than `.emptyFolderPlaceholder`, which the dashboard leaves; ignore it), tell Armaan to delete them from the
`ig-staging` bucket in the Supabase dashboard.

#### Image posts on Instagram
Then each approved image post: the carousels (posts 4–5) first, then the single images (posts 1–3). The database takes the
caption and the images from the approved draft itself (the render worker's public JPEGs), so there's nothing to upload and
nothing to delete. `<draft>` is the uuid in `~/work/post-<n>/draft_id.txt`.
1. `$G reserve-draft-sql --draft <draft> --date $D --post <n>`, run the printed SQL with `execute_sql` exactly as printed.
   It returns the staging name `S`, or `dropped` (handled as for a reel: *Dropped: over today's limit of 12*, nothing else
   to do). `already posted`, `still processing`, `not approved` and any other error: as for a reel.
2. `$G start-draft-sql S` with `execute_sql` (it checks the daily quota, then hands Instagram the images: one container for a
   single image, one per slide and then the carousel). It returns the container id. An error: `fail-sql` (step 4), stop for
   this post.
   Then `$G status-sql S` with `execute_sql`, about once a minute (`sleep 60` between), at most 5 times, until
   `status_code` is `FINISHED` or `ERROR`.
3. `FINISHED`: `$G publish-sql S` with `execute_sql` → `{media_id, permalink, comments_off}`, and the database marks the draft
   `posted`. `comments_off` false: say *comments still on* in its line. If publishing errors, it may be live, so
   **don't** run `fail-sql`: `sleep 60`, then `$G status-sql S`. `PUBLISHED` or `FINISHED`: run `$G publish-sql S` once more
   (if the first try went live, the database records that post instead of posting again). Anything else, or a second
   error: stop for this post and tell Armaan to check the profile.
4. `ERROR`, or still not finished after 5 checks: `$G fail-sql S --note "<status, or 'still processing after 5 minutes'>"`
   with `execute_sql`. Nothing was posted. Never reserve this post again in this run.

Then add a line per reel and per image post to the chat: *Posted to Instagram: <permalink>*, *Dropped: over today's limit of
12*, or *Instagram failed: <reason>; nothing was posted* (or *posted, but a staged file was left over*, or *posted, but
comments still on: turn them off in the app*). Instagram can't be told it's AI after posting, so a failed reel is posted by
hand with "AI info" on and comments off; a failed image post by hand with comments off. A dropped post is not posted by hand
unless Armaan decides to.

## Hard limits
- Never edit, commit or push `memora-outreach-bot`, `memora-web` or `memora-outreach-render-previews` (`plan.sh` changes
  memora-web's working copy for recording; that's expected and never committed; the image posts' Stage 5 only fetches and
  checks out `origin main` in `~/previews`). The only push allowed is stage 9's fallback `claude/reels-<date>` branch of `memora-reels`
  (and its `captions.md`), and only when no file-sending tool exists. Your own files live in `~/reels-run/`.
- Database: only stage 0's `get_project`, stage 3's three history `select`s, and the SQL that
  `reel_sql.py` prints (stage 9's insert, the verdict's updates), the SQL `yt_upload.py` prints (After review's
  upload and waiting list), the SQL `ig_post.py` prints and `get_publishable_keys` (Post to Instagram), and for the image posts
  exactly the SQL the root `RUNBOOK.md` names (its Stage 0 `select`s on `outreach_drafts`, the `render_requests` insert from
  `pipeline/publish.py` and its status poll, the `storage.objects` size check, the draft insert from `pipeline/publish.py` and
  its read-back) plus the image verdict from `publish.py verdict-sql`.
  `outreach_drafts` gets new rows only from that insert, and a draft's status changes only through `verdict-sql`.
  No other SQL, ever: no DDL, no DELETE, nothing on any other table.
  Never apply `reels/supabase/*.sql`: Armaan runs schema changes himself. (Until `outreach_reels_course_type.sql` is applied,
  `reel_sql.py` records course reels as `agent`; it detects the change itself.) The stage 3 `teaching_posts` select is
  read-only and allowed.
- Secrets: never read the Vault (not even for the image posts' previews), never write a secret to disk, never print the environment (stage 2). (The publishable key
  in `~/.ig-key` is not a secret, but it is never printed either.)
- No posting anywhere, except After review's: it uploads approved Shorts as private with `yt_upload.py` and posts approved
  reels to Instagram with `ig_post.py` (Post to Instagram; its staged files in Supabase storage are deleted each time), and
  the approved image posts from their drafts. Never a public or unlisted YouTube video, never a post on Instagram twice,
  nothing Armaan didn't approve in this chat, nothing the database dropped, nothing else on Instagram.
- Subagents: stage 3's one fact-check for the reels, and for each image post a fresh **Sonnet** subagent for its Stage 3
  fact-check and another for its Stage 8 upload check (never one subagent for two posts).
- Shell: stage 1's lookup and links; `bash ~/ob/reels/plan.sh <phase> …`; `python3 ~/ob/reels/plan/history.py …` and
  `python3 ~/ob/reels/plan/reel_sql.py …`, `python3 ~/ob/reels/plan/yt_meta.py …`, `python3 ~/ob/reels/plan/yt_upload.py …`, `python3 ~/ob/reels/plan/ig_post.py …` and `python3 ~/ob/reels/plan/voice_lint.py …`; `node ~/ob/reels/voice/check.mjs`; stage 9's git commands in `~/reels-out`; `chmod 600 ~/.ig-key`;
  for the image posts, from `~/ob`, `python3 pipeline/history.py|assign.py|checks.py|publish.py` as the root `RUNBOOK.md`
  shows them and its Stage 5 `git -C ~/previews fetch`/`checkout`; `cp` of files to deliver into your scratchpad; `cd`, `sleep`,
  `cat`, `tail`, `ls`, `mkdir`, `readlink`. No curl, wget, package installs, or
  running the pipeline's inner scripts directly. Write plan files with the file tools.
- The recording drives only the local demo app (`validate_capture.py` enforces it). Never point anything at the live site.
