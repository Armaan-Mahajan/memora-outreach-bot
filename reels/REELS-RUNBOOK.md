# Reels RUNBOOK: the daily run

This is the complete brief for the daily Claude Code routine that makes everything Memora posts. Read it in full, then
`reels/KIT.md` (how a reel is written and drawn) and `reels/APP-MAP.md` (what the demo app shows), before doing anything else. The
root `RUNBOOK.md` and `pipeline/` made single images until December 2026: this run doesn't use them.

You plan every reel yourself, at run time: what it says, what every shot shows, how the camera moves. `reels/plan.sh` does the
mechanical work (recording the real demo app, the voice, checking, drawing, sound) and refuses anything outside the rules. There
are no templates: two reels should never look like one reel with the words swapped. `reels/examples/` holds four complete reels,
one of each kind. Read all four before you write your first.

Creative freedom stops at facts and safety. Every claim must be true, worked out in `compute.py` or checked, and visible in the
reel. If something goes wrong that this runbook doesn't cover, stop and report. Posting nothing is better than posting something
wrong.

## What a run makes
| What | How many | Made from |
|---|---|---|
| Reels with people | **2 or 1 people reels** | stages 3 to 7 below, 32 to 42 s each: a small story with a fight in it, and Jack John's voice |
| Reels with the app | **1 or 2 app reels** | the same stages, 35 to 40 s, with the voice |
| Reels without a voice | **2 music reels** | the same stages without the voice, 15 to 28 s each: a few lines on the screen and one track |

The days take turns (Armaan, 29 December 2026): two people reels and one app reel, the next day two app reels and one people reel.
The assignment knows which day it is.

There are no single images and no carousels any more (Armaan, 28 December 2026): all the work goes into the reels. If the run is
short of time, make one music reel instead of two, and say so. The three reels with a voice matter most: they come first, and get the most care.

A reel is delivered as `<ISO date>-reel <n>.mp4` (the date in India; n is 1 to 5, or on a second run the same day what the
assignment says) with `-cover.jpg` (the cover on Instagram; on YouTube, `/publish-shorts` picks a frame of the video).

Everything goes to Armaan in this session's chat. **Nothing is posted anywhere before his verdict.** Later in the same session he
says what is approved; then you write the texts, record the verdict and put the
approved reels on the list the database sends out: one every 4 hours 45 minutes, on Instagram and YouTube (see "After review").

## The reels
`history.py assign` says which reel is which:

| Kind | What makes it one |
|---|---|
| `app` | During one line a window shows Memora making something on the reel's own topic, over the moving picture: fast-forwarded from the click on Generate to the finished course outline, quiz or cards. The line says what it makes ("If you ask Memora why, it builds you a whole course."), the voice stops there, and the next line is back on the topic. |
| `line` with the shape `story` | **People**, made of clay. The main character, the same boy with goggles and a lantern in every story, gets laughed at and turns out to be right, and why they are right is the topic. Faces, shouting, a crowd, a new picture every second and a half, then the mechanism in one clear picture, and a joke at the end. Decide who they are first (`cast` in `plan.json`). It says the `line` sentence below. KIT.md, "Story reels with people", has its own numbers. |
| `line` | Somewhere in the script the voice says "If you used Memora, you'd know that…" and finishes the sentence with a real piece of the answer. The words stand on the screen while it is said. No app window. |
| `music` | No voice and no sound effects, only the backing track. 5 to 9 short lines come up in big letters, a word on every half beat, and the picture does the rest. Take the topic as a sight: something that is satisfying to watch until it resolves. KIT.md, "Music reels". |

What every reel with a voice has (a music reel and a story with people have their own numbers in KIT.md; the rest holds for them too):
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
`data.json`; the scene draws from that file. A number the voice or the screen says must be in it. If a claim can't be worked out and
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
- **`history.py assign`** gives each reel its kind, topic, story shape (`story` for those with people, and `against`: who stands against the main character; a music reel has none) and music (and, for an app reel, what the app makes: a course,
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
- **The voice costs credits.** `plan.sh voice` keeps the take it has as long as the script is the same. One take per reel is the rule, and
  the month's credits are planned for that. A second one only if nobody could use the first (a wrong or swallowed word, a voice that breaks), and only
  for one reel a day; a little flat is good enough. A script may have 610 characters at most, so finish it before you voice it. If it says the credits are used up, voice nothing more: finish the reels that have a
  voice and the music reels, and put it at the top of the report.

## Stages

### 0. Is the database awake?
Supabase `get_project` for `dtyiuknezuzqohdxicbg` (memora-outreach). If it isn't `ACTIVE_HEALTHY`, stop and report "memora-outreach is
paused: restore it in the Supabase dashboard, then run again." Never restore it yourself.

### 1. Find the code
The routine attaches the repositories, each already cloned on its default branch: `memora-outreach-bot` (this one), `memora-web` (the
app; `plan.sh` switches it to the demo branch itself) and `memora-reels` (private: the fallback if this session can't send files). Give
them fixed names:
```bash
for d in "$PWD" "$PWD"/.. ~ /home/*; do for r in "$d"/*/; do u=$(git -C "$r" remote get-url origin 2>/dev/null) || continue
  case "$u" in *memora-outreach-bot*) ln -sfn "${r%/}" ~/ob;; *memora-web*) ln -sfn "${r%/}" ~/mw;; *memora-reels*) ln -sfn "${r%/}" ~/reels-out;; esac; done; done
ls -l ~/ob ~/mw ~/reels-out; mkdir -p ~/reels-run/history ~/reels-run/plans
```
`memora-outreach-bot` missing: stop and report it (the routine's repository list needs fixing). `memora-web` missing: leave out
the app reel, make the others, and say so. `memora-reels` is only needed for the fallback in stage 7. Never clone anything yourself.

### 2. The voice works (nothing to fetch)
The routine's environment supplies both secrets, and you never handle either: `DEMO_PASSWORD` is a variable that `plan.sh` reads
itself, and the ElevenLabs key is added to the requests after they leave this session. Never read secrets from the Vault, never write
one to a file, never print the environment (`env`, `printenv`, `echo $DEMO_PASSWORD`).
```bash
node ~/ob/reels/voice/check.mjs
```
`ok`: carry on. Anything else: report its lines word for word (they hold ElevenLabs' own error code), make only the two music
reels (they need no voice), and leave the others out. A reel that can't be voiced wastes the run.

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
Read the reels, `recent`, and `feedback` (from `reels/feedback.md`: what worked best in earlier reels, kept up to date by
memora-improvement-bot). Apply each feedback line that fits. KIT.md's rules and accuracy win over any of them; if one clashes, follow
the rule and say so in the report. Never edit `feedback.md` or `steering.json`.

### 4. Get everything ready, in the background
```bash
cd ~ && (MEMORA_WEB=$(readlink -f ~/mw) setsid nohup bash ~/ob/reels/plan.sh prepare > ~/reels-prepare.log 2>&1 < /dev/null &)
```
It installs what the drawing needs and builds the demo app (about 10 minutes). Don't wait: start on reel 1. At any time,
`bash ~/ob/reels/plan.sh status` shows where every phase and every reel stands. If `prepare` failed, its message there says why. A
refused password or key: report the message word for word. If only the app failed, the people and music reels still work. (When only music reels are made, `prepare` may
fail on the voice check; `check` and `draw` install what they need themselves.)

### 5. Make the reels, one after the other
Take them in the assignment's order. While one is drawn, write the next.

1. **Write** the plan in `~/reels-run/plans/<slug>/`, following KIT.md: `compute.py`, `plan.json`, `scene.ts`, and for an app reel
   `capture.json` and `content/`. The slug is the assignment's `slug_prefix` plus a short name (`r1-twisted-tower`). Copy `kind`, `shape`,
   `track` and `topic` (and `feature`) from the assignment. `seen`, or the end of `notes`, says how popular
   Shorts already tell a topic: tell it another way, and never take their title, script or pictures.
2. **`bash ~/ob/reels/plan.sh validate <slug>`** until it passes (seconds). A flagged line: say it another way, the way you'd say it to a
   friend. Swapping one word is not a fix.
3. **Check the facts before paying for the voice.** One fresh **Sonnet** subagent per reel (`model: "sonnet"`): give it the script (of a
   music reel: the lines on the screen), the text in `content/`, `compute.py` and what it printed. Don't say it's ours. Ask what is wrong, misleading or
   can't be shown for a high-school student, and which claims `compute.py` doesn't check; it should look up real-world facts. Ask it too, line
   by line, whether a 13-year-old could follow, hearing the line once. For a story with people, say that they are made up, and ask whether everything else in it is true of that time and place, and whether anybody
   could feel mocked by it or get hurt copying it. Fix what it finds and validate again.
4. **An app reel: record it now**, in the background (10 to 20 minutes; it waits by itself for the app to be built):
   ```bash
   cd ~ && (setsid nohup bash ~/ob/reels/plan.sh record <slug> > ~/reels-record.log 2>&1 < /dev/null &)
   ```
   Carry on meanwhile: do step 5, and start writing the next reel if the recording isn't finished yet. Before step 6, look at
   the recording as KIT.md "App reels" says.
5. **`bash ~/ob/reels/plan.sh voice <slug>`** (under a minute, one take, costs credits). A music reel has no voice: skip this.
6. **`bash ~/ob/reels/plan.sh check <slug>`** (2 to 6 minutes; give the command 10). It puts the reel on the clock, draws a
   picture every half second and measures them. What it refuses, it names: the shot, the reason and usually the fix.
7. **Look.** Read every `~/reels-run/check/<slug>/sheet-*.jpg` next to `lines.txt` in the same folder (which words are said during which
   shot). Ask of every single picture:
   - Does it show **what is being said at that moment**, so that someone without sound would get it?
   - Does its subject **fill the screen**, clearly lit, and is something happening in it?
   - Is anything important **behind the words** (the title at the top of the first line, the captions near y 300, the mark at the
     bottom), cut off, or in front of the thing it should show? Do labels touch or cover each other?
   - A story with people: is the main character `HERO`, unchanged, with his lantern, and is everybody else new, good to look at, and different from the ones of the last days? Does the habit show? Does every face show the feeling of its line? Do hands hold what they should, and is nobody cut in half or standing inside a thing?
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
| When a shot, a sound, the cover or the app window comes | `plan.json`, then `check` |
| The script, or `check` says to cut or add words | `plan.json`, then `validate`, `voice` and `check` |
| A music reel's line goes by too fast, or stands too long | its `beats` in `plan.json`, then `check` |
| The voice came back silent or cut off | `voice <slug> again` once, then `check` |
| The recording shows the wrong thing | `capture.json` or `content/`, then `record` and `check` |
| `status` says a drawing failed | what the message names, then `check` and `draw` |

A shot that was drawn and hasn't changed is kept, so a repair only costs its own shots. If a reel can't be saved, drop it: delete
`~/reels-run/check/<slug>/ok` if it's there, write why in one line to `~/reels-run/failed-<slug>.txt`, and finish the others.

### 6. Finish
```bash
cd ~ && (setsid nohup bash ~/ob/reels/plan.sh finish > ~/reels-finish.log 2>&1 < /dev/null &)
```
It waits for the drawing, makes what is missing and checks every file. Look every 8 minutes: `sleep 480; bash ~/ob/reels/plan.sh status`.
When it's done, read `~/reels-run/out/summary.json` and, for each reel, `~/reels-run/out/<slug>-sheet.jpg` and, in `~/reels-run/out/deliver/`,
its `-cover.jpg`: is the title readable at the size of a phone's grid, on a picture that makes you look? Something wrong: fix it, `check`, and `finish` again.

### 7. Deliver
Put everything **in this chat**, where Armaan reviews it:
1. Look for a tool that sends files to the user (`SendUserFile`; if your tool list only names it as deferred, load it with ToolSearch
   first). It only sends files from folders the chat can open, so first copy the files, names unchanged, into your scratchpad
   directory (the one your system prompt names). Then (`status: proactive`, `display: render`) **one call per reel**, with its two
   files: the MP4 and `-cover.jpg`. Caption: `reel <n>`, its kind, topic and shape, the length and the track.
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
- The machine (`hardware` in summary.json), the total time, and every retry (`retries` in summary.json, and yours), or "no retries".
- What went out since the last run: `python3 ~/ob/reels/plan/reel_queue.py list-sql`, run with `execute_sql` as printed. One line for each reel
  with its links, or in the note's words what failed and on which side, and one line for what is still waiting. `private` on YouTube means it is
  up but YouTube held it back: `/publish-shorts` on his Mac publishes it. `failed` with the note `left out` is not a failure: YouTube
  was off, so say the reel went out on Instagram only. If the
  statement fails because the function doesn't exist, tell Armaan that `reels/supabase/going_out.sql` still has to be run: until then nothing can go out.

End it with: "Tell me which are approved (for example "reels 1, 2, 4 and 5"). I'll write the texts
and they go out one every 4 hours 45 minutes."

## After review
Armaan replies in this session. Every reel sent today is approved or rejected; one he doesn't name is rejected. If the reply is
unclear about any of them, ask before recording anything.

An approved reel, with or without a voice, goes out twice: as a reel on Instagram and as a YouTube Short. Every word follows the content
rules and says only what the reel itself shows. For the caption style read `claude-knowledge/brand-voice.md` and the `caption` fields in
`post-templates/single-image-card/layouts/*/content-*.json`.

**Instagram**
- *Cover title*: the hook exactly as the cover shows it.
- *Caption*: 2 to 4 short paragraphs, one student talking to another in full, simple sentences; a couple of emoji where a real study
  account would use them; ends with "Link in bio."
  - **Open with a short sentence that stands on its own.** A reel shows about 44 characters before "more"; the whole first line stays
    within 125.
  - **Call the topic by its name in the words**, once is enough: the name a student would type into search. Instagram search reads the
    caption; a hashtag alone doesn't count.
  - **It may ask one real question** about the topic that people can answer in the comments ("What was your first guess?"), just before
    "Link in bio." Not every caption needs one. Never beg ("comment YES", "tag a friend", "comment to get…"), and never ask
    for anything about the person: age, school, grades, where they live.
- *Hashtags*: exactly 5. Four tied to the content and the audience (one for the subject, one for study culture, one broader), then `#memora`.

**YouTube**
- *Title*: at most 100 characters with its hashtags; specific and true, the hook in a viewer's words. It ends with 2 or 3 hashtags:
  `#shorts` plus 1 or 2 tied to the content. Never a hashtag in the middle.
- *Description*: two short paragraphs on what the reel shows; a blank line, then `Learn it, then actually remember it: the-memora.com`
  ("link in bio" means nothing on YouTube); a blank line, then exactly 3 hashtags on the last line, none repeating the title's, the
  last `#memora`.
- *Tags*: one comma-separated line, specific ones first, `memora` last, at most 480 characters as YouTube counts them.

**Check every text before replying.** `$H` is `~/reels-run/history`:
- Each caption, without its hashtags, goes into `$H/caption-<n>.txt`. For each run
  `python3 ~/ob/reels/plan/history.py check-caption ~/reels-run/history/caption-<n>.txt ~/reels-run/assignment.json` (nothing like the captions before), then
  `python3 ~/ob/reels/plan/voice_lint.py caption ~/reels-run/history/caption-<n>.txt --kind reel --topic "<the name a student would search for>"`
  Rewrite until both pass: another opening and angle, not synonyms. Then write what is posted, the caption, a blank line and the
  5 hashtags on one line, to `$H/ig-<n>.txt`.
- YouTube: write `$H/yt-<n>.json` (`{"title": "…", "description": "…", "tags": "a, b, …, memora"}`) and run
  `python3 ~/ob/reels/plan/yt_meta.py ~/reels-run/history/yt-<n>.json` until it passes.

### Record the verdict
Write `~/reels-run/history/verdict.json`, every reel sent today either approved or rejected:
```json
{"approved": [{"reel_no": 1,
   "instagram": {"cover_title": "…", "caption": "…", "hashtags": ["#…", "#…", "#…", "#…", "#memora"]},
   "youtube":   {"title": "…", "description": "…", "hashtags": ["#…", "#…", "#memora"], "tags": ["…", "memora"]}}],
 "rejected": [2, 3]}
```
```bash
python3 ~/ob/reels/plan/reel_sql.py verdict <date> ~/reels-run/history/verdict.json > ~/reels-run/history/verdict.sql
```
Run it with `execute_sql` exactly as printed. If Armaan changes a text or his mind before it is posted, write the new verdict and run
it again.

(If the session was restored after being idle and `~/reels-run` is gone: redo stage 1's lookup, get the date from your report in this
chat, and write the files again. Without the MP4 a reel can't go up from here: say so.)

### Reply with the texts
In the chat itself, never as a file. For each approved reel a line with its file name, then a copy block for each text, holding exactly
what gets pasted: no headings, quotes or notes inside. For example:

`2027-01-10-reel 1.mp4`
````
**Instagram**
```txt
Curved tower, straight sticks
```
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
````
Anything else you want to say goes outside the blocks. If the reels went out by branch (stage 7, step 2), also commit the texts as `<date>/captions.md` on that branch and push it.

### Put them on the list
The approved reels go out **one every 4 hours 45 minutes**, each on Instagram and YouTube at the same time, in the assignment's `post_order`: the
kind with more reels that day first (both people reels, or both app reels), then the other, and the reels without a voice last (Armaan, 29 December 2026). You don't post them. You put them on
a list, and the database sends each one when it is due; a Short goes up already public. They keep their numbers; a reel that isn't approved
is left out. If reels from before are still waiting, today's come after them.

**YouTube can be off:** while `youtube` in `~/ob/reels/config.json` is `false`, the reels go out on Instagram only. Do every step the same
way, YouTube texts included: `go-sql` leaves YouTube out by itself. Say *on Instagram only* in the chat. Only Armaan turns it back on.

`Q` is `python3 ~/ob/reels/plan/reel_queue.py`, `G` is `python3 ~/ob/reels/plan/ig_post.py`, `$H` is `~/reels-run/history`, `D` is the date in
the file names, `<slug>` is the reel's plan folder. Run everything that a command ending in `-sql` prints with `execute_sql`, in one call, exactly as
printed. The files are in `~/reels-run/out/deliver/`; quote their names, they have spaces.

**First, once:** get the project's publishable key with the Supabase connector (`get_publishable_keys`, project `dtyiuknezuzqohdxicbg`; the
`sb_publishable_…` key, or the legacy `anon` key if that's all there is), write it to `~/.ig-key` with the file tool, and
`chmod 600 ~/.ig-key`. Never print or quote it. Then delete the files of the reels that have gone out: `$Q clean-sql` lists their names; for
each, `$G delete S --key-file ~/.ig-key` (it prints `deleted`; if it fails, carry on).

**For each approved reel**, `<n>` its number:
1. `$Q add-sql "<mp4>" --date $D --post <n> --slug <slug> --caption-file $H/ig-<n>.txt --yt $H/yt-<n>.json` gives its name `S` (a uuid).
   `not approved`: record the verdict first. `already on the list` or `already posted`: say so and leave it.
2. `$G put S "<mp4>" --cover "<cover>" --days 7 --key-file ~/.ig-key --out $H/urls-<n>.json` (`<cover>` is `$D-reel <n>-cover.jpg`). It prints only
   `uploaded`; the file it writes holds private links: never print or quote it. Exit 5 (it kept failing): run it once more. Exit 4
   (refused), a second exit 5, or exit 6 (the environment doesn't allow `dtyiuknezuzqohdxicbg.supabase.co`: tell Armaan to add it): leave
   this reel out and say why.
3. `$Q files-sql S $H/urls-<n>.json`

**Then all of them at once:** `$Q go-sql <S> <S> …`, the names in `post_order`. It gives back when each one `goes_out`. The first starts within
a few minutes if nothing else is waiting or went out in the last 4 hours 45 minutes.

**Last:** `$G leftovers-sql`. If it lists any names (other than `.emptyFolderPlaceholder`), ask Armaan to delete them from the `ig-staging`
bucket in the Supabase dashboard. Then one line per reel in the chat, in the order they go out: *Reel <n>: goes out <time> on Instagram and
YouTube* (or *on Instagram only*), or why it isn't on the list. You're done: don't wait for them.

**If Armaan asks later:** `$Q list-sql` says what went out, with links, and what is waiting. `$Q drop-sql --date $D --post <n>` takes one out
until it has started; delete its files as above. To change its text, take it out, then do its steps again; it goes to the end of the
list. Never put a reel that failed on one side back on the list, and never post it another way: say which side failed and why, and Armaan
decides.

## Hard limits
- **Repositories.** Never edit, commit or push `memora-outreach-bot` or `memora-web` (`plan.sh` changes memora-web's
  working copy for the recording and the drawing writes its own ignored folders; that's expected and never committed). The only push
  allowed is stage 7's fallback branch of `memora-reels`, when no file-sending tool exists. Your own files live in `~/reels-run`.
- **Database.** Only `get_project` and `get_publishable_keys`, stage 3's three `select`s, and the SQL that `reel_sql.py`, `reel_queue.py` and `ig_post.py`
  print. No other SQL, ever:
  no DDL, no DELETE, nothing on any other table or project. Never apply the files under `reels/supabase/`: Armaan runs those himself.
- **Secrets.** Never read the Vault, never write a secret to disk, never print the environment, the publishable key, an upload link or a
  file of signed links.
- **Posting.** Nothing yourself: approved reels go on the list, and the database sends them. Never one reel twice, nothing Armaan
  didn't approve in this chat.
- **Subagents.** One fresh Sonnet subagent per reel for its facts. Never one subagent for two reels.
- **Shell.** The commands in this file, plus `cd`, `cp`, `ls`, `mkdir`, `cat`, `head`, `tail`, `sleep`, `rm` in your own
  folder. No curl, no wget, no package installs, none of the pipeline's inner scripts by hand. Write files with the file tools.
- **The recording** drives only the local demo app (`validate_capture.py` enforces it). Never point anything at the live site.
