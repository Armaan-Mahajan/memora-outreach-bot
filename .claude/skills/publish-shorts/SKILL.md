---
name: publish-shorts
description: Publish the Memora Shorts waiting on the YouTube list - run by Armaan on his Mac, in a local session with the built-in browser. Waits for Studio's checks, sets the related video, checks the audience and makes each Short public; then posts the next 2 old Shorts from the Instagram backlog and turns comments off on every Instagram post.
---

# /publish-shorts

The daily bot uploads each approved Short to YouTube as **private** and puts it on a waiting list
(`public.youtube_publish_queue` in the memora-outreach Supabase project, `dtyiuknezuzqohdxicbg`). This skill takes each
waiting Short the rest of the way in YouTube Studio: checks done and clean, audience right, related video set, public.
Design: `docs/superpowers/specs/2026-12-19-youtube-publish-helper-design.md`.

Studio changes its layout often, so nothing here says where to click. Each step is a **goal** and a **read-back**: get the
page into the described state however Studio currently does it, then read the page again and confirm it. A step isn't done
until the read-back says so.

## Before anything
1. `git pull --ff-only` in this repo, so you run the latest version of this file. If it fails, stop and say why.
2. Supabase `get_project` for `dtyiuknezuzqohdxicbg` must be `ACTIVE_HEALTHY`; otherwise stop: "memora-outreach is paused:
   restore it in the Supabase dashboard, then run again." Never restore it yourself.
3. You need the desktop app's built-in browser. If its tools aren't here, stop: "Run /publish-shorts in a session on this
   computer (the built-in browser isn't available in cloud sessions)."

## Read the list
```sql
select video_id, bot, run_date, post_no, title, related_video_id, queued_at
from public.youtube_publish_queue where status = 'waiting' order by queued_at, post_no;
```
Nothing waiting: say so and go to **Instagram backlog** below. Otherwise take them **oldest first**, one at a time, to the end of the steps below before
the next (so a later Short can link to the one published just before it). Then get YouTube's own view of all of them:
`select public.youtube_video_state(array['<id>', …]);`

## For each Short
1. **Its Studio page is open, and it's the right video.** Open the video's details in Studio (`studio.youtube.com/video/<id>/edit`
   usually works). Read back: the page is for this video id and shows the title on the list. Any other video: stop the run.
2. **YouTube's checks are done and clean.**
   - In Studio: the checks (copyright; ad suitability, if shown) have finished and report no issues.
   - In `youtube_video_state` for this id: `upload_status` is `processed`, `processing_status` is `succeeded`,
     `rejection_reason` is null, `licensed` is false, and `privacy` is `private`.
   - Still processing or still checking: look again every minute for up to about 5 minutes, then leave it `waiting` (don't
     mark it) and go to the next Short. It goes out on a later run.
   - Any issue (a claim, a restriction, a rejection, a failed upload): leave it private, mark it `stuck` with Studio's words,
     and go to the next Short.
   - Already public (someone published it by hand): change nothing on it; mark it `public` with the note "already public".
3. **The audience is right:** "No, it's not made for kids", and **no age restriction** (viewers under 18 can watch). If Studio
   shows anything else, set it, save, and read it back.
4. **The related video is set.** Which one:
   - the list's `related_video_id`, if it has one (a series part links to the part before it);
   - otherwise the channel's newest public Short at this moment: `select public.youtube_latest_public_short('<this id>');`.
   Know its title before you start (from that result, or from `youtube_video_state` for the related id), pick exactly that
   video in Studio, save, and read back that the related video shown has that title. If there is no candidate, or you can't
   tell which video Studio is offering, leave this Short private, mark it `stuck` ("related video: …"), and stop the run.
5. **It's public.** Set the visibility to Public and save. Read back: Studio's content list shows it Public, and
   `youtube_video_state` says `privacy` is `public`.
6. **Mark it:** `select public.youtube_queue_mark('<id>', 'public', $n$<related video title>$n$);`

Notes go in dollar quotes (`$n$…$n$`), so apostrophes in Studio's words are safe.

When every Short on the list has been handled (or left waiting), go to **Instagram backlog**.

## Instagram backlog
The Shorts that went public before Instagram posting was automated are posted to Instagram (@get_memora), oldest first,
**2 per run**, so a new account doesn't get them all in one afternoon. New reels don't come through here: the bot posts them
at approval. The backlog shares Instagram's **12 posts a day** (the IST calendar day) with the bot, which makes 10 at most; on a full
day it waits for a later run. Design: `docs/superpowers/specs/2026-12-21-instagram-autopost-design.md`. No browser needed: the database
makes every Instagram call; you only stage each video in the private `ig-staging` bucket for a few minutes.

`G` is `python3 reels/plan/ig_post.py` (in this repo), `F` is `~/Documents/Projects/Memora/instagram-backlog` (Armaan's unzipped Google
Takeout export: YouTube → videos). Run every printed SQL with `execute_sql` exactly as printed.
1. If `F` doesn't exist or holds no videos: say "Instagram backlog: unzip the Takeout export into ~/Documents/Projects/Memora/instagram-backlog
   first" and skip this part.
2. `$G backlog-fill-sql`: it adds every public Short not yet on Instagram to the list (a reel the bot already posted is
   never added). If it errors because `instagram_backlog_fill` doesn't exist: say "instagram_publish.sql isn't applied
   yet" and skip this part.
3. `$G backlog-next-sql 10`: the next ten, oldest first, each with `youtube_video_id`, `title`, `caption`. None: say the
   backlog is done. You post the first **2** of them that match a file (step 1 below); an unmatched one is reported and
   passed over, so it can't hold up the rest.
4. Get the project's publishable key with the Supabase connector (`get_publishable_keys`, `dtyiuknezuzqohdxicbg`; the
   `sb_publishable_…` key, or the legacy `anon` key) and write it to `~/.ig-key` with the file tool; `chmod 600 ~/.ig-key`.
   Never print or quote it.

Go down that list in order until 2 are posted (or the list ends):
1. **Its video in F.** Reduce the title and the name of every video file anywhere under `F`, subfolders included (Takeout nests them, e.g. `Takeout/YouTube and YouTube Music/videos/`), without its extension, to lowercase letters and digits
   only, and compare. Exactly one file matches: that's the video. None, or more than one: report "not matched: <title>"
   and skip it. **Never guess**: no closest match, no picking by date or size.
2. **Caption.** The list's `caption`; if it's null, the title without its hashtags, then a blank line, `Link in bio.`, a
   blank line and `#memora`. Write it to `F/.caption.txt` with the file tool.
3. `$G reserve-sql --backlog <youtube_video_id> --caption-file F/.caption.txt` → the staging name `S`, or `no room today`.
   `no room today`: today's 12 Instagram posts are used up. The video stays on the list (it isn't dropped); stop posting
   the backlog for this run (no more videos, nothing to fail or delete), report "Instagram backlog: no room today (12 posts
   a day); it goes on a later run", and go on to the comments sweep below. `already posted`:
   it's live already, skip it. `…check the profile…`: an earlier try may have gone live: tell Armaan to check the profile
   and skip it. Any other error: report it and skip.
4. `$G put S "<file>" --key-file ~/.ig-key --out F/.urls.json` (no cover: Instagram uses a frame of the video). Exit 5:
   run it once more. Exit 4, a second 5, or 6: `delete` (step 6), then `fail-sql` (step 8), skip it.
5. `$G start-sql S F/.urls.json` → the container id (an error: `delete`, then `fail-sql`, skip). Then `$G status-sql S` about
   once a minute, at most 5 times, until `status_code` is `FINISHED` or `ERROR`.
6. **Always** `$G delete S --key-file ~/.ig-key` now, whatever happened. If it fails, carry on and report it.
7. `FINISHED`: `$G publish-sql S` → `{media_id, permalink, comments_off}` (the database turns comments off right after
   publishing; `comments_off` false: report *comments still on*). Only after publish-sql succeeds, delete the local file:
   `rm "<file>"`. If publishing errors, it may be live, so
   **don't** run `fail-sql`: `sleep 60`, then `$G status-sql S`. `PUBLISHED` or `FINISHED`: run `$G publish-sql S` once more
   (if the first try went live, the database records that post instead of posting again). Anything else, or a second
   error: stop for this video and tell Armaan to check the profile, and keep the file.
8. `ERROR`, or not finished after 5 checks: `$G fail-sql S --note "<why>"`. Nothing was posted; keep the file. A failed
   video is not tried again by later runs: Armaan decides.

Then `$G comments-off-sql`, once: it turns comments off on every post on the account, hand-made ones included
(Instagram comments stay off; YouTube keeps them). Report `turned_off` and `failed`. If `failed` isn't 0 and `error`
mentions a permission, tell Armaan the Instagram token needs `instagram_manage_comments` (and `pages_read_engagement`).

Finally `$G leftovers-sql`: any names it lists (other than `.emptyFolderPlaceholder`, which the dashboard leaves; ignore it) are staged files left behind; tell Armaan to delete them from the
`ig-staging` bucket in the Supabase dashboard.

## Stop rules
Do nothing more, mark nothing further, and report, when:
- a Google **sign-in** or verification page appears: "Sign in to Studio in this app's browser, then run /publish-shorts
  again." Never sign in, type a password or pick an account yourself.
- a page you **can't make sense of**, or Studio asks something this file doesn't cover: say what you saw.
- a step would change a video that is **not on the waiting list**, or more than one video at once.
- the related video can't be identified with certainty (step 4).

## Never
- Change a Short's title, description, tags, thumbnail or anything this file doesn't name; delete or unlist anything.
- Make a Short public before steps 1-4 have read back clean.
- Run SQL other than the statements above and what `ig_post.py` prints; print the environment, any secret or the
  publishable key.
- Post anything to Instagram but the backlog videos `backlog-next-sql` names, or one of them twice.

## Browser
Read pages with `get_page_text` / `read_page`; take a screenshot only to understand a layout. Close Studio's tours and
pop-ups that are in the way. Before asking Armaan to do anything in the browser, check it's showing (`tabs_context`).

## Report
One line per Short: **published** (title, link `https://youtube.com/shorts/<id>`, related video's title), **waiting** (what
it's waiting for), or **stuck** (Studio's words). Then the total.
Then the Instagram backlog: one line per video, **posted** (title, permalink), **not matched**, or **failed** (why), and
how many are still to go. Then the comments sweep: how many posts had comments turned off, and any that failed.
