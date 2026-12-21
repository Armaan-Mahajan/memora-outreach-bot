# Instagram auto-posting — design

Date: 2026-12-21. Approved approach: Armaan, in chat ("Your proposition for (a) works perfectly — just as YouTube does").

## Intent

Armaan approves reels in chat; from then on nothing else is his job. Today an approved reel is uploaded to YouTube as
private (`yt_upload.py`, then `/publish-shorts` makes it public) and Instagram is posted by hand. After this change the
bot also **posts each approved reel to Instagram (@get_memora) by itself**, right after the approval, with its caption,
cover and the AI label. The 47 Shorts already public on YouTube are **ported to Instagram** too, dripped out over a few
weeks so a brand-new account doesn't dump them in one afternoon.

Also: a **learning** reel that has reputable sources lists them in its **YouTube description and Instagram caption**
(Armaan: "if the agent has sources to back its work (it's fine if it doesn't), add them to the description if they're
reputable sources", "in both YT and Insta").

## Goals

- Approved reels from both bots go live on Instagram with no manual step, in the same run that uploads them to YouTube.
- Every Instagram reel carries the AI info label (`is_ai_generated`; Meta says it can't be added after publishing).
  Carousels and single images carry none (Armaan's call, Dec 21).
- The backlog: every public Short not yet on Instagram is posted, oldest first, 1–2 per `/publish-shorts` run.
- Learning reels: reputable `sources` appear in both descriptions; unreputable ones are left out silently; no sources,
  no section.
- Never post twice; never post anything that wasn't approved.

## Non-goals

- Scheduling posts for "best times": posts go out at approval. (A delayed slot would need a second cloud task and files
  sitting in Storage.)
- Instagram insights/analytics for the improvement bot. Later, separate.
- A Facebook Page or cross-posting to Facebook.

## Anti-goals (a failure even if it "works")

- The Instagram token leaves the database (it never expires and also carries ads permissions).
- Video files pile up in Storage (Armaan ruled out Storage as a store: "way too much space").
- A failed post is retried blindly and goes up twice.
- Something unapproved or rejected reaches Instagram.

## What the dry run proved (2026-12-21)

Meta app "Memora Publisher", Instagram API with **Unified Login** (Meta no longer offers Instagram Login to new apps),
business portfolio "Memora", configuration "System-user access token, never expires". Token in Vault as
`ig_access_token`. From the database (`extensions.http`, `Authorization: Bearer`, host `graph.facebook.com/v27.0`):

- `GET /me/assigned_instagram_accounts?fields=id,username` → `17841463764450413`, `get_memora`
  (`/me` returns `{}` for this token type; this edge is the documented way).
- `/me/permissions`: `instagram_basic`, `instagram_content_publish` granted.
- `GET /{ig}/content_publishing_limit` → quota 100 per 24 h.
- `POST /{ig}/media` with `media_type=REELS`, `video_url` = a **signed URL to a private Storage object**, `caption`,
  `share_to_feed`, `is_ai_generated: true`, `thumb_offset` → container id; `status_code` = `FINISHED` within a minute.
  Nothing published (media_count 0, quota_usage 0).

Not yet exercised: `POST /{ig}/media_publish` (the first real post) and reading `is_ai_generated` back on the published
media. The first real post checks both.

## Approaches considered

1. **Mac does everything in `/publish-shorts`** — one place, but nothing posts unless Armaan runs it, and new reels would
   come from YouTube's re-encoded download.
2. **Split (chosen):** the cloud bot posts new reels at approval from the original render; the Mac drips the backlog
   from a Google Takeout export. Best quality, no step for new posts.
3. **Daily cloud task posting from Storage** — fully hands-off, but needs files parked in Storage (ruled out).

Within (2), Instagram API with Instagram Login (no Facebook) can't take a file upload, only a URL; Unified Login
documents resumable upload too, but that needs the token in the uploading machine. Chosen: **a short-lived file in the
private `ig-staging` bucket, signed URL, deleted after publishing**, so the token stays in the database.

## Design

### Database (proposed SQL, applied by Armaan; same pattern as `reels/supabase/youtube_publish.sql`)

- `private.ig_access_token()` — reads the Vault secret; `private.ig_user_id()` — the account id, looked up once via
  `/me/assigned_instagram_accounts` and cached (or stored as a second Vault secret; builder's call).
- `public.instagram_posts` — one row per Instagram post:
  `id`, `bot` (outreach | teaching), `run_date`, `post_no` (null for backlog), `slug`, `youtube_video_id` (backlog and,
  when known, new posts), `staging_name` (random, `<uuid>.mp4`), `caption`, `thumb_offset_ms`, `container_id`,
  `media_id`, `permalink`, `status` (`reserved` → `uploaded` → `processing` → `published` | `failed` | `waiting`
  for backlog), `note`, timestamps. Unique on (`bot`, `run_date`, `post_no`) and on `youtube_video_id` (duplicate
  guard); RLS on; service_role only, like the YouTube queue.
- Functions (SECURITY DEFINER, `search_path ''`, service_role only):
  - `instagram_reserve(bot, run_date, post_no, slug, caption, thumb_offset_ms, youtube_video_id)` → the staging name.
    Refuses with `already posted: <permalink>` if that post or that YouTube video is already `published`. Validates the
    caption (≤ 2,200 characters, ≤ 30 hashtags, no `<` `>`). For new posts, also refuses unless the post's row
    (`outreach_reels` / `teaching_posts`) is `approved`, so the runbooks record the verdict before posting.
  - `instagram_start(staging_name, video_url)` → container id. Checks `content_publishing_limit` first and refuses at
    the quota. Sends `media_type=REELS`, `video_url`, `caption`, `share_to_feed=true`, `is_ai_generated=true`,
    `cover_url` (the reel's designed thumbnail, uploaded beside the MP4).
  - `instagram_status(staging_name)` → `status_code` (+ message on `ERROR`).
  - `instagram_publish(staging_name)` → `media_id`, `permalink`; marks `published`. Refuses unless the container is
    `FINISHED` and the row isn't already `published`.
  - `instagram_mark(staging_name, status, note)` → for `failed`.
  - Backlog: `instagram_backlog_add(youtube_video_id, bot, slug, caption)` (idempotent) and `instagram_backlog_next(n)`
    (oldest public Shorts still `waiting`).
- **Storage access for the uploader, without a powerful key.** The bots get the project's publishable (anon) key at run
  time from the Supabase connector (`get_publishable_keys`). It is useless on its own: Storage policies on `ig-staging`
  allow anon to **insert, read (to sign) and delete only objects whose name is a staging name with an open reservation**
  (checked by a SECURITY DEFINER helper, e.g. `private.ig_slot_open(name)`, because anon can't read the table). No
  listing. Reservations close when the post is published, fails or is over 2 hours old. The bucket stays private,
  50 MB, `video/mp4`.

### Posting one reel (cloud run, after approval) — a script like `yt_upload.py`, e.g. `ig_post.py`

1. `ig_post.py reserve-sql …` prints the reserve statement → run with `execute_sql` → staging name.
2. `ig_post.py put <mp4> <staging_name>`: upload to `ig-staging/<staging_name>` with the anon key, then request a
   **1-hour signed URL** for it; writes the URL to a mode-600 file (never printed, like the YouTube session URL).
3. `start-sql` → container id; poll `status-sql` about once a minute, up to 5 minutes (Meta's guidance).
4. `FINISHED` → `publish-sql` → permalink. `ERROR`/timeout → `instagram_mark(… 'failed', note)`, no retry.
5. **Always** delete the staging object (success or failure), then confirm the bucket holds nothing for this run.
6. Reply line, after the YouTube one: *Posted to Instagram: <permalink>*, or *Instagram failed: <reason>; nothing was
   posted* (or *posted, but …* if only the cleanup failed).

Caption: the Instagram caption + hashtags the runbooks already write at approval (outreach `REELS-RUNBOOK.md`
"After review", learning `RUNBOOK.md` verdict `instagram.caption` + `hashtags`), plus sources (below). Cover: the reel's
`-thumbnail.jpg` (both bots already render it as the Instagram cover), staged beside the MP4 as `<uuid>.jpg`;
backlog posts have no cover file and use Instagram's default frame.

### Backlog (Mac, `/publish-shorts`)

- Once: Armaan downloads the Google Takeout export (YouTube → videos) and unzips it into `~/Documents/Projects/Memora/instagram-backlog`.
  The skill fills the backlog list from `youtube_uploads` (public Shorts not yet on Instagram) and matches each Takeout
  file to its video by title (an unmatched video is reported, never guessed).
- Each run, after the YouTube part: post the next **2** (oldest first) the same way as above, then delete each local
  file once Instagram confirms it's live. Caption: the stored Instagram caption for that post if the database has one
  (24 of 49 do), else built from the post's caption + hashtags, `#shorts` dropped. Backlog posts carry **no sources**:
  a run's `script.json` isn't kept after the run (the repo holds only the examples) and the database doesn't store
  sources, so there's nothing verified to cite.
- The Mac gets the anon key the same way (Supabase connector).

### Sources (learning bot only)

- Where they come from: `script.json` `sources` (`{line, url, claim}`), already required for every long reel's history
  and real-world lines and checked by the fact-check step. Short reels usually have none → no section.
- **Reputable = an allow-list**, kept in one place (e.g. `tools/sources.py`): DOI links and journal/publisher sites
  (doi.org, nature.com, science.org, royalsocietypublishing.org, springer, wiley, sciencedirect, aps.org, jstor),
  universities and academic sites (`.edu`, `.ac.<cc>`, mathshistory.st-andrews.ac.uk), government and space agencies
  (`.gov`, nasa.gov, esa.int, nist.gov), CERN, Britannica, major museums. **Wikipedia, blogs, video, forums and news are
  left out** (fine for checking a fact, not for citing it). A source not on the list is dropped, not flagged.
- YouTube description: a `Sources:` block of `– <claim, short> <url>` lines, placed before the site line (`yt_meta.py`
  keeps the hashtags-on-the-last-line rule; the 5,000-byte cap is checked).
- Instagram caption: the same block as `– <claim>` lines without URLs (links in captions aren't clickable and long DOIs
  read badly; the claims already name the work and year); counted in the 2,200-character limit.
- Both are produced by the tool from `script.json`, not written by hand, so the bot can't invent a citation.

### Runbooks and routine prompts

- Outreach `REELS-RUNBOOK.md` and learning `RUNBOOK.md` "After review": add the Instagram steps after the YouTube ones,
  the reply lines, failure handling; Hard limits allow `ig_post.py` and its printed SQL.
- `/publish-shorts` skill: the backlog section.
- Armaan edits both routine prompts: "Never post anything except uploading approved Shorts as private **and posting
  approved reels to Instagram**, as the runbook says."

## Order of work

1. Proposed SQL (table, functions, storage policies) + local Postgres tests (as for the YouTube queue).
2. `ig_post.py` + tests (fake Graph API and fake Storage server, like `test_yt_upload.py`); copy to the learning repo.
3. Sources tool + `yt_meta.py` / caption checks (learning repo).
4. Runbooks, `/publish-shorts` backlog section.
5. Armaan applies the SQL and edits the prompts; first real post checks `media_publish` and the AI label.

## Left to the builder

Exact column types, function signatures and error strings; where the IG user id is cached; the polling loop's timing;
the allow-list's exact entries beyond those named; how the backlog matcher normalises titles.

## Addendum (Dec 21): carousels and single images

The learning bot also posts approved carousels and single images, after the verdict, the same way as reels: one
`instagram_posts` row per post and format (`kind` reel/carousel/image; a post approved as a reel and a carousel is two
Instagram posts), approval checked against `teaching_posts.posted_as`. `ig_post.py put-photos` turns each slide (the
delivered `-carousel.zip`, 2–10 slides in name order) or the `-image.png` into a JPEG, stages it as `<staging>-NN.jpg`
and signs it; `instagram_start_photos` builds the item or carousel containers with no AI label. Status, publish, delete
and fail are shared with reels. The outreach bot and the backlog stay reels only. Re-applying
`reels/supabase/instagram_publish.sql` upgrades the first version in place.

## Addendum (Dec 21): comments off

Comments are off on every Instagram post (Armaan); YouTube keeps them. Instagram has no switch at creation, so
`instagram_publish` turns them off right after publishing (POST `/{media-id}` with `comment_enabled: false`) and
reports `comments_off`; a refusal never undoes the publish. `instagram_comments_off_all()` sweeps every post on the
account, hand-made ones included; `/publish-shorts` runs it each time. Needs the token to carry
`instagram_manage_comments` (and `pages_read_engagement`).
