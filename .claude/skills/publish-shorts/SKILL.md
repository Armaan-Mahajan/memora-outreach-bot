---
name: publish-shorts
description: Publish the Memora Shorts waiting on the YouTube list - run by Armaan on his Mac, in a local session with the built-in browser. Waits for Studio's checks, sets the related video, checks the audience and makes each Short public.
---

# /publish-shorts

The bots upload each approved Short to YouTube as **private** and put it on a waiting list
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
Nothing waiting: say so and stop. Otherwise take them **oldest first**, one at a time, to the end of the steps below before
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
- Run SQL other than the statements above; print the environment or any secret.

## Browser
Read pages with `get_page_text` / `read_page`; take a screenshot only to understand a layout. Close Studio's tours and
pop-ups that are in the way. Before asking Armaan to do anything in the browser, check it's showing (`tabs_context`).

## Report
One line per Short: **published** (title, link `https://youtube.com/shorts/<id>`, related video's title), **waiting** (what
it's waiting for), or **stuck** (Studio's words). Then the total.
