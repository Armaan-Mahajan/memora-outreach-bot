# One outreach run: reels and image posts together, a 12-a-day Instagram limit

Approved by Armaan in conversation, Dec 21 2026. Builds on `2026-12-21-instagram-autopost-design.md`.

## Intent

The outreach bot had two scheduled tasks: the daily reels run ("Memora Outreach Bot (R)", `reels/REELS-RUNBOOK.md`) and
the image run ("Memora Static Generation", `RUNBOOK.md`). The image run sent its posts to `outreach_drafts`, where Armaan
approved them in a local dashboard, and approving posted nothing. The image run has been off since October; Armaan deletes
its scheduled task himself, since it can't be deleted from a session.

Now one daily run does both, everything is approved in its chat, and approved posts go to Instagram by themselves. Since
Armaan approves nearly everything, both bots share a hard Instagram limit so the account never posts more than 12 times a
day.

## Goals

- **One run, one chat.** The reels run makes its 2 reels as now, then 5 image posts: 3 single images and 2 carousels,
  made by the existing image pipeline (`pipeline/`, `post-templates/`, the render worker, the fact-check and vision check).
- **One reply approves both.** Armaan names approved reels and image posts in one reply (e.g. "reels 1, 2; images 1, 3,
  4"). The run records approved and rejected image posts in `outreach_drafts`. An image post's Instagram caption is the
  draft's own `caption`, a blank line and its 5 `hashtags`, as written before review; it passes `voice_lint.py caption`
  before the draft is queued, since a queued draft's caption can't be changed.
- **Approved image posts post themselves**, right after the verdict: single images as Instagram image posts, slideshows as
  carousels. No AI label and comments off, like the learning bot's.
- **12 Instagram posts per day, across both bots and the backlog**, enforced by the database. A day is the IST calendar
  day. Instagram posts are counted when reserved, so two runs posting at once can't both take the last slot.
- **Over the limit, a post is dropped, not queued.** The database refuses the reservation with `over today's limit of 12`.
  The run doesn't post it, never tries again, and tells Armaan in its chat, one line per dropped post. (A YouTube Short is
  not affected: it is still uploaded.)
- **Priority comes from the posting order inside each run:** reels first, then carousels, then single images. Across the
  two bots, whichever approval comes first takes the room. Armaan has said he'll put reels first and be stricter with
  images and carousels.

## Non-goals

- A waiting list or a scheduled time for posts. (Dropping is Armaan's call: it keeps every run self-contained.)
- The review dashboard. It isn't needed any more; it and `outreach_drafts` stay, and nothing deletes them.
- The 10 drafts still `pending` from Dec 3. They stay as they are; nothing posts them.
- Changing the reels, the image templates or the topic rotation.

## Anti-goals

- More than 12 Instagram posts in a day, by any path.
- An image post on Instagram that Armaan didn't approve in that run's chat, or one posted twice.
- A dropped post coming back later without Armaan asking.

## How it works (decided)

**Database** (`reels/supabase/instagram_publish.sql`, re-applied by Armaan; it upgrades in place):

- `instagram_posts` gains `draft_id uuid unique` (the `outreach_drafts` row of an outreach image post) and a status
  `dropped` for a post refused by the limit.
- `instagram_reserve` counts today's posts (IST): rows `published` or `processing`, plus rows `reserved` in the last two
  hours (an abandoned reservation stops counting). 12 or more: it records the post as `dropped` with a note and raises
  `over today's limit of 12`. It applies to every bot, kind and the backlog.
- A dropped post is final: reserving it again raises `dropped: over today's limit` (like `already posted`).
- Outreach image posts are reserved by draft: the draft must be `approved` and its format must match (`single_image` →
  `image`, `slideshow` → `carousel`). The database builds the caption from the draft, so the run passes no caption file.
- `instagram_start_draft(staging)`: for an outreach image post, the database takes the image URLs from the draft's own
  `asset_urls` (public JPEGs the render worker put in the public `outreach-assets` bucket, 1 for an image, 2–10 for a
  carousel) and builds the containers as `instagram_start_photos` does. The session passes no URLs and uploads nothing,
  so there's no staging step and nothing to delete.
- `instagram_publish` also marks the draft `posted` once it's live.
- The image verdict: `pipeline/publish.py verdict-sql` prints the SQL that sets each of today's drafts to `approved` or
  `rejected`, md5-guarded like its other inserts. It's the only status change the run makes.

**The run** (`reels/REELS-RUNBOOK.md`, which takes in the image stages of `RUNBOOK.md`):

1. Reels, stages 0–9 as now, then the image posts: `RUNBOOK.md` stages 0–8 for each of the 5, one at a time, ending with
   the draft queued as `pending`. The image stages keep their own rules: fresh Sonnet subagents per post for the fact-check
   and the upload check, one failing post doesn't stop the others.
2. Delivery: the reels as now, then each image post as its rendered JPEGs (the copies in `memora-outreach-render-previews`)
   in one file message per post, with its caption, layout or topic and any flags.
3. After review: Armaan's reply names reels and images. Reels go through After review as now. Images: `verdict-sql`, then
   the caption check.
4. Post to Instagram, in this order: approved reels, then carousels, then single images. Each image post: reserve (by
   draft), `instagram_start_draft`, status checks, publish, as for reels without the upload and delete steps.
5. The reply lists every post: *Posted to Instagram*, *Instagram failed*, or *Dropped: over today's limit of 12*.

The routine needs `memora-outreach-render-previews` attached (Armaan adds it in the routine's settings), and its prompt's
posting sentence changes to name image posts.

**Learning bot**: its runbook posts reels first, then carousels, then images, and reports a dropped post the same way.
`/publish-shorts`: a backlog post refused by the limit stays `waiting` (it's not a new post, so it isn't dropped); the
skill stops posting the backlog for that run and says so.

## Calls made in the design (Armaan can overrule)

- **IST calendar day**, not a rolling 24 hours: "12 a day" means today's date in India, which is when both runs happen and
  when Armaan approves.
- **Reservations count**, so two runs posting at once can't go past 12; a reservation over two hours old without a
  container stops counting.
- **The backlog shares the 12 but isn't dropped**: an old Short refused by the limit waits for a later run. If both bots
  fill the day, the backlog moves slowly.
- **Images post from the public files the render worker already stored**, so outreach image posts need no upload.
- **Rejected image drafts stay** in `outreach_drafts` as `rejected`, so their angles aren't reused (as before).

## Left to the builder

Exact error strings and function signatures; how `verdict-sql` names the day's drafts (the run keeps each post's draft id
from Stage 8); test layout.
