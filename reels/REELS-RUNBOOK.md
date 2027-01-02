# Reels RUNBOOK: the daily run

This is the complete brief for the daily Claude Code routine that makes everything Memora posts. Read it in full, then
`reels/KIT.md` (how a reel is thought up, written and drawn), before doing anything else. The root `RUNBOOK.md` and `pipeline/` made single images
until December 2026: this run doesn't use them.

You are the writer and the director of two reels. What they say, how they are told, what every shot shows, how the camera moves: all of it is yours to decide, at run time, for
this one topic. `reels/plan.sh` does the mechanical work (the voice, checking, drawing, sound) and refuses what is wrong. There are no
templates: a reel that could be another reel with the words swapped has failed. `reels/examples/r1-clown-nose/` and `reels/examples/r2-missing-corner/` show how good it has to be.

**Take your time** (Armaan, 30 December 2026: "the run should put immense thought into the scripting"). Two reels are all the run makes, so nothing is
gained by hurrying. Most of your time goes into the topic, the idea and the script, before the first shot is drawn.

Creative freedom stops at facts and safety. Every claim must be true, worked out in `compute.py` or checked, and visible in the
reel. If something goes wrong that this runbook doesn't cover, stop and report. Posting nothing is better than posting something
wrong.

## What a run makes
| `kind` | How many | What it is |
|---|---|---|
| `story` | **1 story reel** | 55 to 80 s. Clay people in a world built for this story, something at stake, jokes, and inside it a real explanation that people can tell on |
| `education` | **1 education reel** | 20 to 38 s, short and crisp. A question people may have wondered about but hardly anybody can answer, built in front of our eyes out of solid blocks and glowing equations, **in the look of the quadratic formula reel and with no people** (KIT.md "The look of an education reel") |

Both have Jack John's voice (ElevenLabs, male, American; no other voice), one take each, one of the four Memora tracks as named in the assignment, captions, and an end that runs into the beginning.
There is no logo, no line about Memora, no sign-up card and no end card: the name stands on one thing in the picture, and the link is in the description.

There are no app reels and no reels without a voice any more (Armaan, 30 December 2026), no single images and no carousels. If the run is short of time, make one reel, and make it well.

A reel is delivered as `<ISO date>-reel <n>.mp4` (the date in India; n is 1 to 2, or on a second run the same day what the
assignment says) with `-cover.jpg` (the cover on Instagram; on YouTube, `/publish-shorts` picks a frame of the video).

Everything goes to Armaan in this session's chat. **Nothing is posted anywhere before his verdict.** Later in the same session he
says what is approved; then you write the texts, record the verdict and put the
approved reels on the list the database sends out: one every 4 hours 45 minutes, on Instagram and YouTube (see "After review").

**Accuracy.** Each plan has a `compute.py` that works out every number and every shape the reel shows, asserts each claim and writes
`data.json`; the scene draws from that file. A number the voice or the screen says must be in it. If a claim can't be worked out and
a reliable source can't be named for it, don't make it.

## Content rules (non-negotiable)
Most of the audience is 13 to 18. Never ad copy. No user or scale counts, no pressure ("only today", "before it's too late"), no streak guilt, no invented quotes or results.
No exam board or syllabus names. Never mock the viewer, a person, a school or another product; nothing about bodies, money worries or mental health. The people of a story are made up, nobody gets hurt, and nobody could copy
something and get hurt. The voice never reads the web address. Memora is in beta: never imply more scale or polish than there is.

## Which reels today, and never one twice
Every reel sent for review is recorded in `outreach_reels` (the memora-outreach Supabase project) with its topic, hook, script and
Armaan's verdict. Today's reels come from that history, not from guesswork:
- **`history.py assign`** gives each reel its kind, its music and **three topics to choose from** (`choices`). Topics posted in the last 90 days, or sent in the last 14, are out, and so are their near twins; the retired
  learning bot's posts count too. Topics marked `"research"` came from popular videos and stand first. `ask` is the question behind a topic. Look into all three, then take the one with the best surprise
  and the best pictures in it. **Nothing from outside the three.**
- `recent` in the assignment lists the last reels and how each was `told`. Read it before writing: today's are told another way than any of them, with other people.
- **`plan.sh validate`** refuses a plan that strays from the assignment, repeats a hook, a way of telling it or somebody's part, or shares most of its words with an earlier
  reel.

## When something fails for a moment
- **Your Supabase calls**: on a *connection* problem (timeout, "connection terminated", reset or refused, "fetch failed", 5xx),
  `sleep 60` and try again, then `sleep 180` and try once more. Any other error (permission, a refusal, a paused project) stops the run.
- **Inside `plan.sh`**: installs, the voice and the drawing try again by themselves, a fixed number of times.
  Bad credentials are never tried again.
- **The voice costs credits.** `plan.sh voice` keeps the take it has as long as the script is the same. One take per reel is the rule, and
  the month's credits are planned for that. A second one only if nobody could use the first (a wrong or swallowed word, a voice that breaks), and only
  for one reel a day; a little flat is good enough. A story may have 1300 characters and an education reel 480, the [directions] included, so finish the script before you voice it. If it says the credits are used up, voice nothing more: finish the reels that have a
  voice, and put it at the top of the report.

## Stages

### 0. Is the database awake?
Supabase `get_project` for `dtyiuknezuzqohdxicbg` (memora-outreach). If it isn't `ACTIVE_HEALTHY`, stop and report "memora-outreach is
paused: restore it in the Supabase dashboard, then run again." Never restore it yourself.

### 1. Find the code
The routine attaches the repositories, each already cloned on its default branch: `memora-outreach-bot` (this one) and `memora-reels` (private: the fallback if this session can't send files). `memora-web` may be there
too: this run doesn't need it. Give them fixed names:
```bash
for d in "$PWD" "$PWD"/.. ~ /home/*; do for r in "$d"/*/; do u=$(git -C "$r" remote get-url origin 2>/dev/null) || continue
  case "$u" in *memora-outreach-bot*) ln -sfn "${r%/}" ~/ob;; *memora-reels*) ln -sfn "${r%/}" ~/reels-out;; esac; done; done
ls -l ~/ob ~/reels-out; mkdir -p ~/reels-run/history ~/reels-run/plans
```
`memora-outreach-bot` missing: stop and report it (the routine's repository list needs fixing). `memora-reels` is only needed for the fallback in stage 7. Never clone anything yourself.

### 2. The voice works (nothing to fetch)
The ElevenLabs key is added to the requests after they leave this session: you never handle it. Never read secrets from the Vault, never write
one to a file, never print the environment (`env`, `printenv`).
```bash
node ~/ob/reels/voice/check.mjs
```
`ok`: carry on. Anything else: report its lines word for word (they hold ElevenLabs' own error code) and stop: both reels need the voice.

### 3. Today's assignment
Run these three with the Supabase connector (`execute_sql` on `dtyiuknezuzqohdxicbg`), one at a time, and save each answer with the
file tool, **whole, exactly as it came back** (the text around the rows may stay; `history.py` finds them). An answer the tool saved to
a file itself because it was long: pass that file's path instead.
```sql
select run_date, reel_no, slug, reel_type, topic, topic_level, hook, left(format_summary, 400) as format_summary, status, created_at, timeline->>'track' as track, case when timeline ? 'kind' and run_date > current_date - 45 then vo_text end as vo_text, case when run_date > current_date - 21 then caption end as caption from outreach_reels order by created_at desc limit 400;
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
cd ~ && (setsid nohup bash ~/ob/reels/plan.sh prepare > ~/reels-prepare.log 2>&1 < /dev/null &)
```
It installs what the drawing needs and tries the voice. Don't wait: start thinking. At any time,
`bash ~/ob/reels/plan.sh status` shows where every phase and every reel stands. If `prepare` failed, its message there says why. A
refused key: report the message word for word.

### 5. Make the reels, one after the other
The story first. While it is drawn, think about the education reel.

1. **Think** (KIT.md, "Thinking"), and write it down in `~/reels-run/plans/<slug>/thinking.md` as you go. The slug is the assignment's `slug_prefix` plus a short name. Look into all three `choices`: search the web, read good sources, find out what most
   people get wrong. `seen`, or the end of a topic's `notes`, says how popular Shorts already tell it: tell it another way, and never take their title, script or pictures. Then the directions, the choice, and both drafts, before you
   open `plan.json`. Be honest in it: it is for you, and Armaan may read it.
2. **Let somebody hear it once.** Start one fresh **Sonnet** subagent (`model: "sonnet"`) and give it only the lines as they are said, without the topic, the title or the pictures. Ask it to answer from memory: What was explained, and how does it work? What
   was the best moment? Where would you have moved on? Which sentence did you not understand? Its answer to the first question goes under `## Heard once`, word for word. If it didn't get the explanation, or names a dull part, rewrite the script and ask **another**
   fresh one: whoever has heard it already can't hear it for the first time. Two or three rounds are normal.
3. **Write** the plan next to it, following KIT.md: `compute.py`, `plan.json`, `scene.ts` and what it imports. Copy `kind` and `track` from the assignment and `topic` from the choice you took.
4. **`bash ~/ob/reels/plan.sh validate <slug>`** until it passes (seconds). A flagged line: say it another way, the way you'd say it to a
   friend. Swapping one word is not a fix.
5. **Check the facts before paying for the voice.** One fresh **Sonnet** subagent per reel: give it the script, `compute.py` and what it printed. Don't say it's ours. Ask what is wrong, misleading or
   can't be shown for a high-school student, and which claims `compute.py` doesn't check; it should look up real-world facts. Ask it too, line
   by line, whether a 13-year-old could follow, hearing the line once. For a story, say that the people are made up, and ask whether everything else in it is true, and whether anybody
   could feel mocked by it or get hurt copying it. Fix what it finds and validate again.
6. **`bash ~/ob/reels/plan.sh voice <slug>`** (under a minute, one take, costs credits).
7. **`bash ~/ob/reels/plan.sh check <slug>`** (2 to 10 minutes: run it in the background and look at `status`). It puts the reel on the clock, draws a
   picture every half second and measures them. What it refuses, it names: the shot, the reason and usually the fix.
8. **Look.** Read every `~/reels-run/check/<slug>/sheet-*.jpg` next to `lines.txt` in the same folder (which words are said during which
   shot). Ask of every single picture:
   - Does it show **what is being said at that moment**, so that someone without sound would get it?
   - Does its subject **fill the screen**, clearly lit, and is something happening in it?
   - Is anything important **behind the captions** (y 1280 to 1420 in a story, 270 to 400 in an education reel), cut off, or in front of the thing it should show? Do labels touch or cover each other?
   - The explanation: could somebody understand it from the pictures alone? Is it a thing, and not a slide with letters on it?
   - The education reel: does it have the look of the example, with solid blocks, one color for one thing, an equation that changes in step, and nobody in it? Can every letter be read, and is nothing cut off at the sides?
   - People in the story: is the main character `HERO`, unchanged, with his lantern, and is everybody else new and good to look at? Does every face show the feeling of its line? Do hands hold what they should, and is nobody cut in half or standing inside a thing?
   - Does the last picture lead into the first one, and is "Memora" readable where `sign` says?

   Any no: fix `scene.ts` (or the plan) and check again. Then look at the whole reel again as a viewer: which shot is the weakest? Make that one better too, even if nothing is wrong with it. If a shot
   still doesn't work after four tries, replace it with a simpler idea: one thing, close up, well lit.
9. **Start the drawing**, in the background, as soon as a reel has passed and looks right:
   ```bash
   cd ~ && (setsid nohup bash ~/ob/reels/plan.sh draw > ~/reels-draw.log 2>&1 < /dev/null &)
   ```
   It draws every reel that has passed its check, one after the other (a story takes 40 to 60 minutes). Run it after every reel: if it's
   still going, it takes the new one in by itself.

| What is wrong | Change, then |
|---|---|
| A picture | `scene.ts`, then `check` |
| When a shot, a sound or the cover comes | `plan.json`, then `check` |
| The script, or `check` says to cut or add words | `plan.json`, then `validate`, `voice` and `check` |
| The voice came back silent or cut off | `voice <slug> again` once, then `check` |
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
   files: the MP4 and `-cover.jpg`. Caption: `reel <n>`, its kind, the question it answers, the length and the track.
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
- `reel <n>`: kind, topic (and "from popular videos" if the assignment gives it a `research` date), how it is told and which directions you left, track, length, OK or what
  you're not happy with; dropped reels with the reason.
- The machine (`hardware` in summary.json), the total time, and every retry (`retries` in summary.json, and yours), or "no retries".
- What went out since the last run: `python3 ~/ob/reels/plan/reel_queue.py list-sql`, run with `execute_sql` as printed. One line for each reel
  with its links, or in the note's words what failed and on which side, and one line for what is still waiting. `private` on YouTube means it is
  up but YouTube held it back: `/publish-shorts` on his Mac publishes it. `failed` with the note `left out` is not a failure: YouTube
  was off, so say the reel went out on Instagram only. If the
  statement fails because the function doesn't exist, tell Armaan that `reels/supabase/going_out.sql` still has to be run: until then nothing can go out.

End it with: "Tell me which are approved (for example "both" or "reel 1"). I'll write the texts
and they go out one every 4 hours 45 minutes."

## After review
Armaan replies in this session. Every reel sent today is approved or rejected; one he doesn't name is rejected. If the reply is
unclear about any of them, ask before recording anything.

An approved reel goes out twice: as a reel on Instagram and as a YouTube Short. Every word follows the content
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
 "rejected": [2]}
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
story first, then the education reel. You don't post them. You put them on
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
- **Repositories.** Never edit, commit or push `memora-outreach-bot` (the drawing writes its own ignored folders; that's expected and never committed). The only push
  allowed is stage 7's fallback branch of `memora-reels`, when no file-sending tool exists. Your own files live in `~/reels-run`.
- **Database.** Only `get_project` and `get_publishable_keys`, stage 3's three `select`s, and the SQL that `reel_sql.py`, `reel_queue.py` and `ig_post.py`
  print. No other SQL, ever:
  no DDL, no DELETE, nothing on any other table or project. Never apply the files under `reels/supabase/`: Armaan runs those himself.
- **Secrets.** Never read the Vault, never write a secret to disk, never print the environment, the publishable key, an upload link or a
  file of signed links.
- **Posting.** Nothing yourself: approved reels go on the list, and the database sends them. Never one reel twice, nothing Armaan
  didn't approve in this chat.
- **Subagents.** Per reel one fresh Sonnet subagent for its facts, and one for each time somebody hears the script for the first time, four at most. Never one subagent for two reels.
- **Shell.** The commands in this file, plus `cd`, `cp`, `ls`, `mkdir`, `cat`, `head`, `tail`, `sleep`, `rm` in your own
  folder. No curl, no wget, no package installs, none of the pipeline's inner scripts by hand. Write files with the file tools.
- **The kinds of before** (app reels, reels without a voice): `reels/KIT-BEFORE.md`. Not today, unless Armaan asks for one.
