# Reels RUNBOOK: the daily run

This is the complete brief for the daily Claude Code routine that makes everything Memora posts. Read it in full, then
`reels/KIT.md` (how a reel is written and drawn) and `reels/APP-MAP.md` (what the demo app shows), before doing anything else. The
root `RUNBOOK.md` is for the single images: read it when you get to them.

You plan every reel yourself, at run time: what it says, what every shot shows, how the camera moves. `reels/plan.sh` does the
mechanical work (recording the real demo app, the voice, checking, drawing, sound) and refuses anything outside the rules. There
are no templates: two reels should never look like one reel with the words swapped. `reels/examples/` holds two complete reels,
one of each kind. Read both before you write your first.

Creative freedom stops at facts and safety. Every claim must be true, worked out in `compute.py` or checked, and visible in the
reel. If something goes wrong that this runbook doesn't cover, stop and report. Posting nothing is better than posting something
wrong.

## What a run makes
| What | How many | Made from |
|---|---|---|
| Single images | **2 single images** | the root `RUNBOOK.md`, always one of the five designs that show Memora doing something |
| Reels | **4 reels** | stages 3 to 7 below, 35 to 40 s each |
| Carousels | **4 carousels** | one from each reel: its own pictures as slides, made by the same plan |

A reel is delivered as `<ISO date>-reel <n>.mp4` (the date in India; n is 1 to 4, or on a second run the same day what the
assignment says) with `-cover.jpg` (the cover on Instagram and the thumbnail on YouTube), `-carousel.zip` (the slides, ready to post) and `-carousel.jpg` (all slides on one sheet, to look at).

Everything goes to Armaan in this session's chat. **Nothing is posted anywhere before his verdict.** Later in the same session he
says what is approved; then you write the texts, record the verdict, upload the approved reels to YouTube as private Shorts, and
post to Instagram: single images first, then carousels, then reels (see "After review"). Instagram takes at most 12 posts a day.
A full day here is 10; the other two are for old Shorts, posted by `/publish-shorts`. The database drops anything over 12, and you say so.

## The reels
Each day has two kinds, two of each. `history.py assign` says which reel is which:

| Kind | What makes it one |
|---|---|
| `app` | During one line a window shows Memora making something on the reel's own topic, over the moving picture: fast-forwarded from the click on Generate to the finished course outline, quiz or cards. The line says what it makes ("If you ask Memora why, it builds you a whole course."), the voice stops there, and the next line is back on the topic. |
| `line` | Somewhere in the script the voice says "If you used Memora, you'd know that…" and finishes the sentence with a real piece of the answer. The words stand on the screen while it is said. No app window. |

What every reel has:
- **A picture for every sentence.** 8 to 16 shots in at least two different places, each a 3D scene that shows what is being said
  at that moment, fills the screen, and moves from its first frame to its last. No empty backgrounds, no still pictures.
- **A script like a friend explaining something out loud**: full, simple sentences and everyday words. 9 to 15 lines, 102 to 116
  words. KIT.md, "The script", has the rules; the checks enforce them.
- **Jack John's voice** (ElevenLabs, male, American), one take for the whole reel. No other voice.
- **One of the five Memora tracks**, named in the assignment. Cuts, the answer and the end card land on its beat by themselves. It keeps
  one level all the way through, pauses between lines are short, and only a cut to another place gets a swoosh.
- **"Made with Memora"** and the-memora.com at the bottom, all the way through. It is added for you.
- **The same ending**: the last line is always "To learn more, sign up today." over the end card.

**Accuracy.** Each plan has a `compute.py` that works out every number and every shape the reel shows, asserts each claim and writes
`data.json`; the scene draws from that file. A number the voice or a slide says must be in it. If a claim can't be worked out and
a reliable source can't be named for it, don't make it.

## Content rules (non-negotiable)
Most of the audience is 13 to 18. A student explaining something to another student, never ad copy. No user or scale counts, no
pressure ("only today", "before it's too late"), no streak guilt, no invented quotes or results. Nothing about the product that
isn't true of it and, in an app reel, visible in the window. No exam board or syllabus names. Never mock the viewer, a person, a
school or another product; nothing about bodies, money worries or mental health. The voice never reads the web address.
Memora is in beta: never imply more scale or polish than there is.

## Which reels today, and never one twice
Every reel sent for review is recorded in `outreach_reels` (the memora-outreach Supabase project) with its topic, hook, script and
Armaan's verdict. Today's reels come from that history, not from guesswork:
- **`history.py assign`** gives each reel its kind, topic, story shape and music (and, for an app reel, what the app makes: a course,
  a quiz or flashcards). Topics posted in the last 90 days, or sent in the last 14, are out, and so are their near twins; the retired
  learning bot's posts count too. Topics marked `"research"` came from popular videos and always go first. **Use the assignment as
  given**: it's the cheapest protection against repeats. Use `shape_alt` only if the reel truly can't take its shape, and say why in
  the report.
- `recent` in the assignment lists the last reels. Read it before writing: today's take a different angle from any of them.
- **`plan.sh validate`** refuses a plan that strays from the assignment, repeats a hook, or shares most of its words with an earlier
  reel.

## When something fails for a moment
- **Your Supabase calls**: on a *connection* problem (timeout, "connection terminated", reset or refused, "fetch failed", 5xx),
  `sleep 60` and try again, then `sleep 180` and try once more. Any other error (permission, a refusal, a paused project) stops the run.
- **Inside `plan.sh`**: installs, the app, recordings, the voice and the drawing try again by themselves, a fixed number of times.
  Bad credentials are never tried again.
- **The voice costs credits.** `plan.sh voice` keeps the take it has as long as the script is the same. Two takes for one reel are
  the most, a third only if ElevenLabs returned nothing.

## Stages

### 0. Is the database awake?
Supabase `get_project` for `dtyiuknezuzqohdxicbg` (memora-outreach). If it isn't `ACTIVE_HEALTHY`, stop and report "memora-outreach is
paused: restore it in the Supabase dashboard, then run again." Never restore it yourself.

### 1. Find the code
The routine attaches the repositories, each already cloned on its default branch: `memora-outreach-bot` (this one), `memora-web` (the
app; `plan.sh` switches it to the demo branch itself), `memora-outreach-render-previews` (private: the render worker puts a copy of
every single image there) and `memora-reels` (private: the fallback if this session can't send files). Give them fixed names:
```bash
for d in "$PWD" "$PWD"/.. ~ /home/*; do for r in "$d"/*/; do u=$(git -C "$r" remote get-url origin 2>/dev/null) || continue
  case "$u" in *memora-outreach-bot*) ln -sfn "${r%/}" ~/ob;; *memora-web*) ln -sfn "${r%/}" ~/mw;; *memora-reels*) ln -sfn "${r%/}" ~/reels-out;;
    *memora-outreach-render-previews*) ln -sfn "${r%/}" ~/previews;; esac; done; done
ls -l ~/ob ~/mw ~/reels-out ~/previews; mkdir -p ~/reels-run/history ~/reels-run/plans
```
`memora-outreach-bot` missing: stop and report it (the routine's repository list needs fixing). `memora-web` missing: make the two
line reels and the rest, and say so. `memora-outreach-render-previews` missing: skip the single images and say so. `memora-reels` is
only needed for the fallback in stage 8. Never clone anything yourself.

### 2. The voice works (nothing to fetch)
The routine's environment supplies both secrets, and you never handle either: `DEMO_PASSWORD` is a variable that `plan.sh` reads
itself, and the ElevenLabs key is added to the requests after they leave this session. Never read secrets from the Vault, never write
one to a file, never print the environment (`env`, `printenv`, `echo $DEMO_PASSWORD`).
```bash
node ~/ob/reels/voice/check.mjs
```
`ok`: carry on. Anything else: report its lines word for word (they hold ElevenLabs' own error code), make the two single images, and
stop there. Reels that can't be voiced waste the run.

### 3. Today's assignment
Run these three with the Supabase connector (`execute_sql` on `dtyiuknezuzqohdxicbg`), one at a time, and save each answer with the
file tool, **whole, exactly as it came back** (the text around the rows may stay; `history.py` finds them). An answer the tool saved to
a file itself because it was long: pass that file's path instead.
```sql
select run_date, reel_no, slug, reel_type, topic, topic_level, hook, left(format_summary, 60) as format_summary, status, created_at, timeline->>'track' as track, case when timeline ? 'kind' and run_date > current_date - 45 then vo_text end as vo_text, case when run_date > current_date - 21 then caption end as caption from outreach_reels order by created_at desc limit 400;
```
as `~/reels-run/history/reels.json`,
```sql
select run_date, topic_slug as topic, level as topic_level, shape, title as hook, status, created_at from teaching_posts order by created_at desc limit 400;
```
as `~/reels-run/history/teaching.json`, and
```sql
select topic, caption, created_at from outreach_drafts where created_at > now() - interval '120 days' order by created_at desc;
```
as `~/reels-run/history/drafts.json`. Then:
```bash
H=~/reels-run/history; python3 ~/ob/reels/plan/history.py assign --reels $H/reels.json --teaching $H/teaching.json --drafts $H/drafts.json --topics ~/ob/topics.json --date $(TZ=Asia/Kolkata date +%F) > ~/reels-run/assignment.json; echo "exit $?"; python3 -c "import json, sys; print(json.dumps({k: v for k, v in json.load(open(sys.argv[1])).items() if k[0] != '_'}, indent=1))" ~/reels-run/assignment.json
```
Exit 1 with a problem (no topic left, a file it can't read): fix what it names if it's the saved file, otherwise stop and report it.
Read the four reels, `recent`, and `feedback` (from `reels/feedback.md`: what worked best in earlier reels, kept up to date by
memora-improvement-bot). Apply each feedback line that fits. KIT.md's rules and accuracy win over any of them; if one clashes, follow
the rule and say so in the report. Never edit `feedback.md` or `steering.json`.

### 4. Get everything ready, in the background
```bash
cd ~ && (MEMORA_WEB=$(readlink -f ~/mw) setsid nohup bash ~/ob/reels/plan.sh prepare > ~/reels-prepare.log 2>&1 < /dev/null &)
```
It installs what the drawing needs and builds the demo app (about 10 minutes). Don't wait: start on reel 1. At any time,
`bash ~/ob/reels/plan.sh status` shows where every phase and every reel stands. If `prepare` failed, its message there says why. A
refused password or key: report the message word for word. If only the app failed, the two line reels still work.

### 5. Make the reels, one after the other
Take them in the assignment's order. While one is drawn, write the next.

1. **Write** the plan in `~/reels-run/plans/<slug>/`, following KIT.md: `compute.py`, `plan.json`, `scene.ts`, and for an app reel
   `capture.json` and `content/`. The slug is the assignment's `slug_prefix` plus a short name (`r1-twisted-tower`). Copy `kind`, `shape`,
   `track` and `topic` (and `feature`) from the assignment. `seen`, or the end of `notes`, says how popular
   Shorts already tell a topic: tell it another way, and never take their title, script or pictures.
2. **`bash ~/ob/reels/plan.sh validate <slug>`** until it passes (seconds). A flagged line: say it another way, the way you'd say it to a
   friend. Swapping one word is not a fix.
3. **Check the facts before paying for the voice.** One fresh **Sonnet** subagent per reel (`model: "sonnet"`): give it the script, the
   carousel's text, the text in `content/`, `compute.py` and what it printed. Don't say it's ours. Ask what is wrong, misleading or
   can't be shown for a high-school student, and which claims `compute.py` doesn't check; it should look up real-world facts. Ask it too, line
   by line, whether a 13-year-old could follow, hearing the line once. Fix what it finds and validate again.
4. **An app reel: record it now**, in the background (10 to 20 minutes; it waits by itself for the app to be built):
   ```bash
   cd ~ && (setsid nohup bash ~/ob/reels/plan.sh record <slug> > ~/reels-record.log 2>&1 < /dev/null &)
   ```
   Carry on meanwhile: do step 5, and start writing the next reel if the recording isn't finished yet. Before step 6, look at
   the recording as KIT.md "App reels" says.
5. **`bash ~/ob/reels/plan.sh voice <slug>`** (under a minute, one take, costs credits).
6. **`bash ~/ob/reels/plan.sh check <slug>`** (2 to 6 minutes; give the command 10). It puts the reel on the clock, draws a
   picture every half second and measures them. What it refuses, it names: the shot, the reason and usually the fix.
7. **Look.** Read every `~/reels-run/check/<slug>/sheet-*.jpg` next to `lines.txt` in the same folder (which words are said during which
   shot). Ask of every single picture:
   - Does it show **what is being said at that moment**, so that someone without sound would get it?
   - Does its subject **fill the screen**, clearly lit, and is something happening in it?
   - Is anything important **behind the words** (the title at the top of the first line, the captions near y 300, the mark at the
     bottom), cut off, or in front of the thing it should show? Do labels touch or cover each other?
   - The app window: is it the right page, loaded, readable, and doing what the voice says? Does it end on the
     finished outline or list? Never a login page, an error or a spinner.

   Any no: fix `scene.ts` (or the plan) and check again. This is the step that decides whether the reel is good. If a shot
   still doesn't work after four tries, replace it with a simpler idea: one thing, close up, well lit.
8. **Start the drawing**, in the background, as soon as a reel has passed and looks right:
   ```bash
   cd ~ && (setsid nohup bash ~/ob/reels/plan.sh draw > ~/reels-draw.log 2>&1 < /dev/null &)
   ```
   It draws every reel that has passed its check, one after the other (15 to 25 minutes each). Run it after every reel: if it's
   still going, it takes the new one in by itself.

| What is wrong | Change, then |
|---|---|
| A picture | `scene.ts`, then `check` |
| When a shot, a sound, the cover, a slide or the app window comes | `plan.json`, then `check` |
| The script, or `check` says to cut or add words | `plan.json`, then `validate`, `voice` and `check` |
| The voice came back silent or cut off | `voice <slug> again` once, then `check` |
| The recording shows the wrong thing | `capture.json` or `content/`, then `record` and `check` |
| `status` says a drawing failed | what the message names, then `check` and `draw` |

A shot that was drawn and hasn't changed is kept, so a repair only costs its own shots. If a reel can't be saved, drop it: delete
`~/reels-run/check/<slug>/ok` if it's there, write why in one line to `~/reels-run/failed-<slug>.txt`, and finish the others.

### 6. The single images, while the last reels are drawn
Once the last reel is being drawn, make the two single images with the root `RUNBOOK.md` (read it in full first): its Stages 0 to 8, posts 1
and 2, one after the other. Run its commands from `~/ob` and keep its files under `~/work`, as it says. Its rules hold there: a fresh
**Sonnet** subagent per post for the fact-check and another for the upload check, and `voice_lint.py caption` on the caption before the
draft is queued (the draft's caption is exactly what Instagram gets, and it can't be changed later). Their numbers are the assignment's
`images`: 1 and 2, or higher on a second run the same day. Use those for `~/work/post-<n>` and everywhere else a number is asked for. One failing post doesn't stop the other. Each
ends with its draft queued as `pending` and its id in `~/work/post-<n>/draft_id.txt`; the verdict and the posting find the draft by that
file, so never write anything else to it.

### 7. Finish
```bash
cd ~ && (setsid nohup bash ~/ob/reels/plan.sh finish > ~/reels-finish.log 2>&1 < /dev/null &)
```
It waits for the drawing, makes what is missing and checks every file. Look every 8 minutes: `sleep 480; bash ~/ob/reels/plan.sh status`.
When it's done, read `~/reels-run/out/summary.json` and, for each reel, `~/reels-run/out/<slug>-sheet.jpg` and, in `~/reels-run/out/deliver/`,
its `-cover.jpg` and `-carousel.jpg`: is the title readable at the size of a phone's grid, does the second slide work for someone
who never saw the first, does every slide's picture show what its text says? Something wrong: fix it, `check`, and `finish` again.

### 8. Deliver
Put everything **in this chat**, where Armaan reviews it:
1. Look for a tool that sends files to the user (`SendUserFile`; if your tool list only names it as deferred, load it with ToolSearch
   first). It only sends files from folders the chat can open, so first copy the files, names unchanged, into your scratchpad
   directory (the one your system prompt names). Then (`status: proactive`, `display: render`):
   - **one call per single image**: `1.jpg` from `~/previews/preview/<render_requests id>/`, copied as `<ISO date>-image <n>.jpg`. Caption: `image <n>`, the layout,
     any flags from its stages, then the caption and its 5 hashtags exactly as queued.
   - **one call per reel**, with its four files: the MP4, `-cover.jpg`, `-carousel.jpg` and `-carousel.zip`. Caption: `reel <n>`, its kind, topic and
     shape, the length and the track.
2. Only if there is no such tool: push the files to the private `memora-reels` repository and put the branch link
   (`https://github.com/Armaan-Mahajan/memora-reels/tree/claude/reels-<date>/<date>`) at the top of your report:
   ```bash
   D=$(TZ=Asia/Kolkata date +%F); cd ~/reels-out && git checkout -b "claude/reels-$D" && mkdir -p "$D" && cp ~/reels-run/out/deliver/* "$D"/ && git add "$D" && git commit -m "Reels for $D" && git push -u origin "claude/reels-$D"
   ```
Then record what you sent; this is what keeps tomorrow from repeating today:
```bash
python3 ~/ob/reels/plan/reel_sql.py sent ~/reels-run/out/summary.json > ~/reels-run/history/sent.sql
```
Read that file and run it with `execute_sql` exactly as printed (never write such SQL by hand). It returns one row per reel, status `sent`.

**Report**, one line each:
- `reel <n>`: kind, topic (and "from popular videos" if the assignment gives it a `research` date), shape, track, length, OK or what
  you're not happy with; dropped reels with the reason.
- `image <n>`: layout, headline, its draft id, and queued, queued with flags (which) or failed (where and why).
- The machine (`hardware` in summary.json), the total time, and every retry (`retries` in summary.json, and yours), or "no retries".

End it with: "Tell me which are approved (for example "reels 1, 2 and 4; images 1 and 2"). A reel's carousel goes with it unless you say
otherwise. I'll write the texts and post them."

## After review
Armaan replies in this session. Every reel and image sent today is approved or rejected; one he doesn't name is rejected.
**Approving a reel approves its carousel too**, unless he says otherwise. If the reply is unclear about any of them, ask before
recording anything.

An approved reel goes out three times: as a carousel and a reel on Instagram, and as a YouTube Short. Every word follows the content
rules and says only what the reel itself shows. For the caption style read `claude-knowledge/brand-voice.md` and the `caption` fields in
`post-templates/single-image-card/layouts/*/content-*.json`.

**Instagram, the reel**
- *Cover title*: the hook exactly as the cover shows it.
- *Caption*: 2 to 4 short paragraphs, one student talking to another in full, simple sentences; a couple of emoji where a real study
  account would use them; ends with "Link in bio."
  - **Open with a short sentence that stands on its own.** A reel shows about 44 characters before "more"; the whole first line stays
    within 125.
  - **Call the topic by its name in the words**, once is enough: the name a student would type into search. Instagram search reads the
    caption; a hashtag alone doesn't count.
  - **Never ask for an answer** ("tell us…", "comment…", "what do you think?"): comments are off on every Instagram post. A question
    to think about is fine.
- *Hashtags*: exactly 5. Four tied to the content and the audience (one for the subject, one for study culture, one broader), then `#memora`.

**Instagram, the carousel**
- *Caption*: its own, 2 to 3 short paragraphs under the same rules. It goes up on the same day as the reel, so it opens with a different
  first line and says what the slides explain; it may ask people to save it.
- *Hashtags*: exactly 5, `#memora` last, not all the same as the reel's.

**YouTube**
- *Title*: at most 100 characters with its hashtags; specific and true, the hook in a viewer's words. It ends with 2 or 3 hashtags:
  `#shorts` plus 1 or 2 tied to the content. Never a hashtag in the middle.
- *Description*: two short paragraphs on what the reel shows; a blank line, then `Learn it, then actually remember it: the-memora.com`
  ("link in bio" means nothing on YouTube); a blank line, then exactly 3 hashtags on the last line, none repeating the title's, the
  last `#memora`.
- *Tags*: one comma-separated line, specific ones first, `memora` last, at most 480 characters as YouTube counts them.

**Check every text before replying.** `$H` is `~/reels-run/history`:
- Each caption, without its hashtags, goes into `$H/caption-<n>.txt` (reel) and `$H/caption-<n>-carousel.txt`. For each run
  `python3 ~/ob/reels/plan/history.py check-caption ~/reels-run/history/caption-<n>.txt ~/reels-run/assignment.json` (nothing like the captions before), then
  `python3 ~/ob/reels/plan/voice_lint.py caption ~/reels-run/history/caption-<n>.txt --kind reel --topic "<the name a student would search for>"`
  (`--kind carousel` for the carousel's). Rewrite until both pass: another opening and angle, not synonyms. Then write what is
  posted, the caption, a blank line and the 5 hashtags on one line, to `$H/ig-<n>.txt` and `$H/ig-<n>-carousel.txt`.
- YouTube: write `$H/yt-<n>.json` (`{"title": "…", "description": "…", "tags": "a, b, …, memora"}`) and run
  `python3 ~/ob/reels/plan/yt_meta.py ~/reels-run/history/yt-<n>.json` until it passes.

### Record the verdict
1. **Reels.** Write `~/reels-run/history/verdict.json`, every reel sent today either approved or rejected (`"carousel": null` only if
   Armaan approved the reel without it):
   ```json
   {"approved": [{"reel_no": 1,
      "instagram": {"cover_title": "…", "caption": "…", "hashtags": ["#…", "#…", "#…", "#…", "#memora"]},
      "carousel":  {"caption": "…", "hashtags": ["#…", "#…", "#…", "#…", "#memora"]},
      "youtube":   {"title": "…", "description": "…", "hashtags": ["#…", "#…", "#memora"], "tags": ["…", "memora"]}}],
    "rejected": [2, 3]}
   ```
   ```bash
   python3 ~/ob/reels/plan/reel_sql.py verdict <date> ~/reels-run/history/verdict.json ~/reels-run/out/summary.json > ~/reels-run/history/verdict.sql
   ```
   Run it with `execute_sql` exactly as printed. If Armaan changes a text or his mind before it is posted, write the new verdict and
   run it again.
2. **Single images.** Write `~/work/images-verdict.json`: `{"approved": ["<draft id>", …], "rejected": ["<draft id>", …]}`, every image queued
   today in exactly one list, each by the id in its `~/work/post-<n>/draft_id.txt` (a failed post has no draft and is in neither). Then:
   ```bash
   cd ~/ob && python3 pipeline/publish.py verdict-sql --verdict ~/work/images-verdict.json > ~/work/verdict.sql
   ```
   Run it exactly as written. It returns one row per draft it changed; fewer rows than ids means a verdict was already recorded for some.
   Post only drafts that come back `approved`. This is final: neither the verdict nor an image's caption can be changed from here.

(If the session was restored after being idle and `~/reels-run` or `~/work` is gone: redo stage 1's lookup, get the date and the
draft ids from your report in this chat, and write the files again. Without `summary.json` a carousel goes up without alt texts;
without the MP4 or the zip that post can't go up from here: say so.)

### Upload to YouTube, private
For each approved reel, once its `yt-<n>.json` passes, upload it and put it on the waiting list; Armaan's `/publish-shorts` (on his Mac)
makes it public. `D` is the date in the file names, `<mp4>` is `~/reels-run/out/deliver/$D-reel <n>.mp4` (quote it: it has a space),
and `U` is `python3 ~/ob/reels/plan/yt_upload.py`:
1. If `$H/video-<n>.json` already exists, this reel is uploaded: go to step 5.
2. `$U start-sql $H/yt-<n>.json "<mp4>" --bot outreach --date $D --post <n>`, run the printed SQL with `execute_sql` exactly as printed, and
   save the whole result to `$H/start-<n>.txt`. If it fails with `already uploaded: <id>`, the reel is on the list already: say so and
   move on. Any other error: don't upload this reel; say why (Armaan uploads it by hand).
3. `$U save-url $H/start-<n>.txt $H/url-<n>` (it prints only `saved`). That file is a one-time upload link: never print, `cat` or quote it.
4. `$U put $H/url-<n> "<mp4>" --out $H/video-<n>.json`. Exit 3 (the link expired): back to step 2. Exit 5 (the connection kept
   dropping): run the same `put` once more; it picks up where it stopped. If that fails too, stop and say so. Exit 4: YouTube refused the
   file; stop and give its message. Exit 6: this environment doesn't allow `www.googleapis.com`; stop uploading and tell Armaan to add
   it to the allowed hosts. If `video-<n>.json` says `"privacy"` is anything but `"private"`, stop and tell Armaan.
5. `$U queue-sql $H/video-<n>.json $H/yt-<n>.json --bot outreach --date $D --post <n> --slug <slug>` and run the printed SQL with
   `execute_sql` exactly as printed.

Never start a second upload for a reel: a `put` that exited 0 is done, even if a later step failed. The upload sets the audience itself:
not made for kids, no age restriction, "altered or synthetic content" = yes.

### Reply with the texts
In the chat itself, never as a file. For each approved reel a line with its file name, then a copy block for each text, holding exactly
what gets pasted: no headings, quotes or notes inside. For example:

`2027-01-10-reel 1.mp4`
````
**Instagram reel**
```txt
Curved tower, straight sticks
```
```txt
<caption paragraphs>

#tag1 #tag2 #tag3 #tag4 #memora
```
**Instagram carousel**
```txt
<caption paragraphs>

#tag1 #tag2 #tag3 #tag4 #memora
```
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
hyperboloid, curved surface, math, memora
```
(41/500 as YouTube counts)
*Uploaded as private: `AbCdEfGhIjK`. Run `/publish-shorts` on your Mac to publish it.*
````
An approved single image needs only its line: its caption is in its delivery message. Anything else you want to say goes outside the
blocks. If the reels went out by branch (stage 8, step 2), also commit the texts as `<date>/captions.md` on that branch and push it.

### Post to Instagram
You post what is approved now, once the verdict is recorded (the database refuses anything that isn't approved), one post at a time,
in this order: **single images, then carousels, then reels**. Instagram takes 12 posts a day (the calendar day in India), counted
as each is reserved, so on a full day the order decides what goes up. The database holds the Instagram key and makes every call to
Instagram. It also turns comments off on each post and puts the AI label on reels; that's fixed there, not up to you.

`G` is `python3 ~/ob/reels/plan/ig_post.py`, `$H` is `~/reels-run/history`, `D` is the date in the file names, `<slug>` is the reel's plan
folder. Every command that ends in `-sql` prints one statement: run it with `execute_sql` exactly as printed. The files are in
`~/reels-run/out/deliver/`; quote their names, they have spaces.

**First, once:** get the project's publishable key with the Supabase connector (`get_publishable_keys`, project `dtyiuknezuzqohdxicbg`; the
`sb_publishable_…` key, or the legacy `anon` key if that's all there is), write it to `~/.ig-key` with the file tool, and
`chmod 600 ~/.ig-key`. It can only touch the files of an open reservation, but never print or quote it anyway.

**The same for every post.**
- *Reserving* gives the staging name `S` (a uuid), or:
  - `dropped`: today's 12 are used up. It is recorded as dropped and never posted. Do nothing more for it and never try it again or any
    other way. (The error `dropped: over today's limit` means the same, from earlier.)
  - `already posted: <link>`: it's on Instagram; say so and move on.
  - `…still processing; check the profile…`: an earlier try may have gone live. Don't post it; ask Armaan to look at
    instagram.com/get_memora.
  - `not approved`: record the verdict first. Any other error: don't post it; say why.
- *Waiting*: after starting, `$G status-sql S` about once a minute (`sleep 60` between), at most 5 times, until `status_code` is `FINISHED` or `ERROR`.
- *Publishing*, when `FINISHED`: `$G publish-sql S` returns `{media_id, permalink, comments_off}`. `comments_off` false: it's live, but say
  *comments still on* in its line. If publishing errors, it may be live, so **don't** run `fail-sql`: `sleep 60`, then `$G status-sql S`. `PUBLISHED`
  or `FINISHED`: run `$G publish-sql S` once more (if the first try went live, the database records that post instead of posting again).
  Anything else, or a second error: stop for this post and ask Armaan to check the profile.
- *Failed* (`ERROR`, not finished after 5 looks, or a start that errors): delete its staged files first (below), then
  `$G fail-sql S --note "<why>"`. Nothing was posted. Never reserve it again in this run.
- *Staged files* (carousels and reels): `$G delete S --key-file ~/.ig-key`, **always**, whatever happened, once Instagram has said `FINISHED`
  or the post has failed. It prints `deleted`. If that fails, carry on and say that a file is left over.
- *Uploading them* (`put`, `put-photos`) prints only `uploaded`; the file it writes holds private links: never print or quote it. Exit 5
  (it kept failing): run it once more. Exit 4 (refused), a second exit 5, or exit 6 (the environment doesn't allow
  `dtyiuknezuzqohdxicbg.supabase.co`: tell Armaan to add it): the post has failed.

#### 1. The single images
The database takes the caption and the picture from the approved draft, so there is nothing to upload or delete. `<draft>` is the uuid in
`~/work/post-<n>/draft_id.txt`, `<n>` its number from the assignment's `images`.
1. `$G reserve-draft-sql --draft <draft> --date $D --post <n>` gives `S`.
2. `$G start-draft-sql S`, wait, publish.

#### 2. The carousels
One per approved reel, unless Armaan said no to it. `<zip>` is `$D-reel <n>-carousel.zip`.
1. `$G reserve-sql --bot outreach --kind carousel --date $D --post <n> --slug <slug> --caption-file $H/ig-<n>-carousel.txt` gives `S`.
   **If it says that the bot posts reels only**, the database doesn't know carousels yet: try no other carousel, go on with the reels, and
   tell Armaan: "The carousels are ready, but the database can't post them until you run `reels/supabase/2026-12-one-bot.sql` in the
   Supabase SQL editor. Tell me when you have, and I'll post them, or post the .zip files by hand." If he runs it, post them then.
2. `$G put-photos S --zip "<zip>" --key-file ~/.ig-key --out $H/ig-photos-<n>.json`
3. `$G start-photos-sql S $H/ig-photos-<n>.json`, wait, delete the staged files, publish. (The alt texts come from the verdict.)

#### 3. The reels
1. `$G reserve-sql --bot outreach --date $D --post <n> --slug <slug> --caption-file $H/ig-<n>.txt` gives `S`.
2. `$G put S "<mp4>" --cover "<cover>" --key-file ~/.ig-key --out $H/ig-urls-<n>.json` (`<cover>` is `$D-reel <n>-cover.jpg`)
3. `$G start-sql S $H/ig-urls-<n>.json`, wait, delete the staged files, publish.

**Last:** `$G leftovers-sql`. If it lists any names (other than `.emptyFolderPlaceholder`), ask Armaan to delete them from the `ig-staging` bucket in the
Supabase dashboard. Then one line per post in the chat, in the order posted: *Posted to Instagram: <permalink>*, *Dropped: over today's
limit of 12*, or *Instagram failed: <reason>; nothing was posted* (add *comments still on: turn them off in the app* or *a staged file
was left over* where it's true). A failed reel can be posted by hand with "AI info" on and comments off, a failed image or carousel with
comments off. A dropped post isn't posted by hand unless Armaan decides to.

## Hard limits
- **Repositories.** Never edit, commit or push `memora-outreach-bot`, `memora-web` or `memora-outreach-render-previews` (`plan.sh` changes memora-web's
  working copy for the recording and the drawing writes its own ignored folders; that's expected and never committed). The only push
  allowed is stage 8's fallback branch of `memora-reels`, when no file-sending tool exists. Your own files live in `~/reels-run` and `~/work`.
- **Database.** Only `get_project` and `get_publishable_keys`, stage 3's three `select`s, the SQL that `reel_sql.py`, `yt_upload.py`, `ig_post.py` and
  `publish.py` print, and exactly the SQL the root `RUNBOOK.md` names. A draft's status changes only through `verdict-sql`. No other SQL, ever:
  no DDL, no DELETE, nothing on any other table or project. Never apply the files under `reels/supabase/`: Armaan runs those himself.
- **Secrets.** Never read the Vault, never write a secret to disk, never print the environment, the publishable key, an upload link or a
  file of signed links.
- **Posting.** Nothing except: approved Shorts uploaded as private, and approved single images, carousels and reels on Instagram. Never a
  public or unlisted YouTube video, never one post twice, nothing Armaan didn't approve in this chat, nothing the database dropped.
- **Subagents.** One fresh Sonnet subagent per reel for its facts; for each single image one for its facts and one for its upload check. Never one
  subagent for two posts.
- **Shell.** The commands in this file and in the root `RUNBOOK.md`, plus `cd`, `cp`, `ls`, `mkdir`, `cat`, `head`, `tail`, `sleep`, `rm` in your own two
  folders. No curl, no wget, no package installs, none of the pipeline's inner scripts by hand. Write files with the file tools.
- **The recording** drives only the local demo app (`validate_capture.py` enforces it). Never point anything at the live site.
