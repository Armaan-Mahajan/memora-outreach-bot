---
name: publish-shorts
description: Finish the Memora Shorts the bot uploaded to YouTube - run by Armaan on his Mac, in a local session with the built-in browser. Looks at Studio's checks and the audience, links the Short posted before it as the related video, picks a frame as the thumbnail, and publishes any Short YouTube held back as private.
---

# /publish-shorts

Approved Shorts go up on YouTube one every 4 hours 45 minutes, already **public** (Armaan, 29 December 2026: never private first and public later),
and are kept on a list (`public.youtube_publish_queue` in the memora-outreach Supabase project, `dtyiuknezuzqohdxicbg`). This skill
finishes each one in YouTube Studio: checks clean, audience right, related video and thumbnail set. A Short that is still private
(YouTube held it back, or it was uploaded before the change) is also made public here.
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
select video_id, run_date, post_no, title, status, queued_at, posted_before from (
  select q.*, lag(q.video_id || ' ' || q.title) over (order by q.queued_at, q.post_no) as posted_before
  from public.youtube_publish_queue q where q.status <> 'stuck' and q.queued_at >= '2026-12-29 12:00+00') l
where status = 'waiting' or note = 'went up public' order by queued_at, post_no;
```
The date is when the channel changed: what was on the list before it was on the old channel, which is deleted.
`waiting` is still private; `went up public` is out and only needs finishing. Nothing on the list: say so and go to
**Instagram leftovers** below. Otherwise take them **oldest first**, one at a time, to the end of the steps below before the next (so a later Short can link to the one published just before it). Then get YouTube's own view of all of them:
`select public.youtube_video_state(array['<id>', …]);`

## For each Short
1. **Its Studio page is open, and it's the right video.** Open the video's details in Studio (`studio.youtube.com/video/<id>/edit`
   usually works). Read back: the page is for this video id and shows the title on the list. Any other video: stop the run.
2. **YouTube's checks are done and clean.**
   - In Studio: the checks (copyright; ad suitability, if shown) have finished and report no issues.
   - In `youtube_video_state` for this id: `upload_status` is `processed`, `processing_status` is `succeeded`,
     `rejection_reason` is null, `licensed` is false, and `privacy` is `private` (or `public`, for one that is out already).
   - Still processing or still checking: look again every minute for up to about 5 minutes, then leave it `waiting` (don't
     mark it) and go to the next Short. It goes out on a later run.
   - Any issue (a claim, a restriction, a rejection, a failed upload): leave its visibility as it is, mark it `stuck` with Studio's words,
     and go to the next Short.
   - Already public: that's how the bot uploads them. Do the other steps and skip step 6.
3. **The audience is right:** "No, it's not made for kids", and **no age restriction** (viewers under 18 can watch). If Studio
   shows anything else, set it, save, and read it back.
4. **The related video is set.** It is always the Short posted just before this one:
   - the Short you made public just before this one in this run;
   - for a Short that is out already, its `posted_before` in the list (video id and title);
     if its `posted_before` is empty, the one `select public.youtube_latest_public_short('<this id>');` gives, but only if it was published before this one
     (a Short posted by hand isn't on the list). Otherwise there is none: skip this step;
   - for the first of the run that is still private, the channel's newest public Short: `select public.youtube_latest_public_short('<this id>');`.
     If that returns null, there is no Short posted before this one: skip this step.
   Know its title before you start, pick exactly that video in Studio, save, and read back that the related video shown has that
   title. If there is one but you can't tell which video Studio is offering, leave its visibility as it is, mark it `stuck`
   ("related video: …"), and stop the run.
5. **The thumbnail is a frame of the video.** Look at the frames Studio offers for this Short (a frame picker or its suggested
   frames; a screenshot is fine here) and choose the best one:
   - it shows what the title is about, large and clear, at the most striking moment. If two are as good, take the earlier one;
   - it isn't the end card, the app window, a blur between two shots, or a nearly empty or dark picture.
   Save, and read back that the chosen frame is the one shown. Use only a frame of the video: never upload an image. If Studio
   gives no frame to choose, leave the thumbnail as it is, say so in the report, and go on.
6. **It's public.** Set the visibility to Public and save. Read back: Studio's content list shows it Public, and
   `youtube_video_state` says `privacy` is `public`.
7. **Mark it:** `select public.youtube_queue_mark('<id>', 'public', $n$<related video title>$n$);`. With no related video, the
   note is `$n$no related video: none posted before$n$`, or `$n$no related video: channel not verified yet$n$`.

**Not verified yet.** YouTube keeps some features locked until a channel is verified. If Studio says so for the related video or the
thumbnail (step 4 or 5), skip that step for every Short in this run, do the other one if it works, and still make the Short public.
The next run tries again; Shorts already public stay as they are. Never start a verification yourself.

Notes go in dollar quotes (`$n$…$n$`), so apostrophes in Studio's words are safe.

When every Short on the list has been handled (or left waiting), go to **Instagram leftovers**.

## Instagram leftovers
This skill posts nothing to Instagram: the database posts approved reels when they are due, and older Shorts are not posted there (Armaan,
28 December 2026). `G` is `python3 reels/plan/ig_post.py` (in this repo). Run the SQL it prints with `execute_sql` exactly as
printed.

`$G leftovers-sql`, once: any names it lists (other than `.emptyFolderPlaceholder`, which the dashboard leaves; ignore it) are
staged files left behind; tell Armaan to delete them from the `ig-staging` bucket in the Supabase dashboard. Leave the comments
on Instagram and YouTube alone.

## Stop rules
Do nothing more, mark nothing further, and report, when:
- a Google **sign-in** or verification page appears: "Sign in to Studio in this app's browser, then run /publish-shorts
  again." Never sign in, type a password or pick an account yourself. (Studio's notice about a feature that is locked until the
  channel is verified is not this: see **Not verified yet**.)
- Studio is on **another channel**: it can't open a waiting Short, or its content list doesn't have it. "Switch Studio in this
  app's browser to the Memora channel the bot uploads to, then run /publish-shorts again." Never switch the channel yourself.
- a page you **can't make sense of**, or Studio asks something this file doesn't cover: say what you saw.
- a step would change a video that is **not on the waiting list**, or more than one video at once.
- the related video can't be identified with certainty (step 4).

## Never
- Make a public Short private or unlisted, not even for a moment.
- Change a Short's title, description, tags or anything this file doesn't name; delete or unlist anything.
- Make a Short public before steps 1-4 have read back clean.
- Run SQL other than the statements above and what that `ig_post.py` command prints; print the environment or any secret.
- Post anything to Instagram.

## Browser
Read pages with `get_page_text` / `read_page`; take a screenshot only to understand a layout or to choose a thumbnail. Close Studio's tours and
pop-ups that are in the way. Before asking Armaan to do anything in the browser, check it's showing (`tabs_context`).

## Report
One line per Short: **finished** or **published** (title, link `https://youtube.com/shorts/<id>`, related video's title or "none", and the
thumbnail: what the frame shows, or that Studio gave no choice), **waiting** (what
it's waiting for), or **stuck** (Studio's words). Then the total. If a step was skipped because the
channel is not verified, say which one, and what Studio says Armaan has to do to unlock it.
Then the staged Instagram files left over, if any.
