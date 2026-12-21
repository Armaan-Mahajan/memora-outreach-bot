# Instagram auto-posting Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Approved reels from both bots post themselves to Instagram (@get_memora) after the verdict; `/publish-shorts`
drips the 47-Short backlog; learning reels cite reputable sources in their YouTube description and Instagram caption.

**Architecture:** Same shape as the YouTube helper. Proposed SQL (Armaan applies it) holds the token, a post list and every
Graph API call (`graph.facebook.com/v27.0`, Bearer). The bot's machine only moves bytes: it uploads the MP4 and cover
to the private `ig-staging` bucket with the project's publishable (anon) key, which Storage policies let touch only
the objects of an open reservation, then hands the database 1-hour signed URLs. A stdlib script (`ig_post.py`) prints
the SQL and does the Storage I/O, mirroring `yt_upload.py`.

**Tech Stack:** Postgres/plpgsql on Supabase (`http` extension, Vault, Storage RLS), Python 3 stdlib, pytest with a
throwaway local Postgres and a local fake Storage server.

**Spec:** `docs/superpowers/specs/2026-12-21-instagram-autopost-design.md`

## Global Constraints

- The Instagram token never leaves the database; no script prints it, and no SQL returns it.
- Every post: `media_type=REELS`, `share_to_feed=true`, `is_ai_generated=true`, fixed in SQL, never taken from the caller.
- Graph host `https://graph.facebook.com/v27.0`; account id from `GET /me/assigned_instagram_accounts?fields=id,username`
  (username `get_memora`); quota from `GET /{ig}/content_publishing_limit?fields=quota_usage,config`.
- Storage: bucket `ig-staging`, private, 50 MB, MIME `video/mp4` and `image/jpeg`; base
  `https://dtyiuknezuzqohdxicbg.supabase.co`; object names `<uuid>.mp4` / `<uuid>.jpg`; signed URLs expire in 3600 s.
- Captions ≤ 2,200 characters, ≤ 30 hashtags, no `<` or `>`.
- A new post is reserved only when its row is `approved` (`outreach_reels.status`, keyed `run_date`+`reel_no`;
  `teaching_posts.status`, keyed `run_date`+`post_no`). Nothing is retried after a failure; a `processing` row blocks
  a new reservation.
- Staging files are deleted after the container is `FINISHED` (Instagram has the media by then) or on failure, and
  **before** `media_publish`.
- Proposed SQL is never applied by the bot or by Claude; Armaan applies it. Read-only checks only.
- SQL text printed by scripts uses the repo's `q()` quoting (outreach `reel_sql.q`, teaching `teach_sql.q`).
- Commits end with the session trailer; outreach pushes to `claude/keen-hypatia-jaf0ze` and `main`, teaching to `main`.
- Sources: learning reels only; allow-listed domains only (Wikipedia, blogs, video, forums, news left out); no block when
  none qualify. YouTube line `– <claim>: <url>`, Instagram line `– <claim>` (links in captions aren't clickable).

## Review Focus

1. A run dies after `media_publish` was sent but before the row was marked: re-running must not post twice —
   `instagram_reserve` refuses a `processing` row with a message to check the profile (Task 1 test).
2. Instagram returns `ERROR` or never finishes: the files are still deleted and the row is `failed`, never published
   (Task 1 `publish` refuses non-FINISHED; Task 2 `delete` test).
3. The daily quota is used up: `instagram_start` refuses before calling `/media` (Task 1 test).
4. A caption with emoji, quotes, apostrophes and newlines reaches Instagram byte-for-byte (Task 2 round-trip test).
5. The anon key is public: it must not read, write or delete any object without an open reservation, nor list the
   bucket, and a reservation older than 2 hours closes (Task 1 RLS tests).

---

### Task 1: The database side (`instagram_publish.sql`)

**Files:**
- Create: `reels/supabase/instagram_publish.sql`
- Modify: `reels/supabase/tests/stubs.sql` (add `vault.decrypted_secrets`, `storage.buckets`, `storage.objects` with RLS,
  `public.outreach_reels` minimal: `run_date`, `reel_no`, `slug`, `status`, `caption`, `hashtags text[]`, `platforms jsonb`;
  extend `teaching_posts` with `caption`, `hashtags`)
- Create: `reels/supabase/tests/test_instagram_publish_sql.py` (reuse the cluster fixture by importing it from
  `test_youtube_publish_sql.py`; load stubs, `youtube_publish.sql`, then `instagram_publish.sql`)

**Interfaces:**
- Produces (all `security definer`, `search_path ''`, executable by `service_role` only unless noted):
  - `private.ig_access_token() returns text` (Vault `ig_access_token`)
  - `private.ig_user_id(tok text) returns text` (the `get_memora` id; raises if absent)
  - `private.ig_slot_open(object_name text) returns boolean` (granted to `anon`)
  - table `public.instagram_posts`: `id`, `bot` (outreach|teaching, null allowed only for backlog), `run_date`, `post_no`,
    `slug`, `youtube_video_id` (unique when not null), `staging` (uuid text, unique), `caption`, `container_id`,
    `media_id`, `permalink`, `status` (`waiting`|`reserved`|`processing`|`published`|`failed`), `note`,
    `reserved_at`, `published_at`, `created_at`; unique (`bot`, `run_date`, `post_no`); RLS on, no policies.
  - `public.instagram_reserve(bot text, run_date date, post_no int, slug text, caption text, youtube_video_id text default null) returns text` → staging uuid
  - `public.instagram_start(staging text, video_url text, cover_url text default null) returns text` → container id
  - `public.instagram_status(staging text) returns jsonb` → `{"status_code", "status"}`
  - `public.instagram_publish(staging text) returns jsonb` → `{"media_id", "permalink"}`
  - `public.instagram_mark_failed(staging text, note text) returns jsonb`
  - `public.instagram_backlog_fill() returns int`; `public.instagram_backlog_next(n int) returns jsonb`
    (`[{"youtube_video_id","title","published","bot","slug","caption"}]`, oldest first)
  - `public.instagram_staging_leftovers() returns jsonb` (names in `ig-staging` with no open reservation)
  - Storage: `update storage.buckets set allowed_mime_types = array['video/mp4','image/jpeg'] where id = 'ig-staging'`;
    anon policies on `storage.objects` for insert/select/delete with `bucket_id = 'ig-staging' and private.ig_slot_open(name)`.

- [ ] **Step 1: Write the failing tests** in `test_instagram_publish_sql.py` (stub `http()` answers queued per call):
  - `test_reserve_requires_approved_row` — outreach row `sent` → error containing `not approved`; `approved` → 36-char uuid.
  - `test_reserve_backlog_needs_waiting_row` — `youtube_video_id` with no `waiting` row → error; after `instagram_backlog_fill`, reserve returns a uuid.
  - `test_reserve_refuses_published` → error `already posted: https://www.instagram.com/reel/X/`.
  - `test_reserve_refuses_processing` → error containing `check the profile`.
  - `test_reserve_after_failed_gives_new_staging` — new uuid ≠ old, row back to `reserved`.
  - `test_reserve_validates_caption` — 2,201 chars, 31 hashtags, `<` each raise.
  - `test_start_sends_fixed_fields` — after quota `{"quota_usage":0,"config":{"quota_total":100}}`, last request is `POST …/17841463764450413/media` with JSON `media_type=REELS`, `share_to_feed=true`, `is_ai_generated=true`, the caption, both URLs, header `Authorization: Bearer TOKEN-IG`; returns the container id; row `processing`.
  - `test_start_refuses_foreign_url` — a `video_url` not starting `https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/sign/ig-staging/<staging>.mp4?token=` raises; no `/media` request sent.
  - `test_start_refuses_at_quota` — usage 100 of 100 raises `quota`; no `/media` request.
  - `test_publish_refuses_unless_finished` — container `IN_PROGRESS` raises, row stays `processing`.
  - `test_publish_marks_published` — `FINISHED` → `media_publish` with `creation_id`, then permalink read; returns both; row `published`, `published_at` set.
  - `test_mark_failed` — `processing` → `failed` with note; `published` row refuses.
  - `test_backlog_fill_and_next` — stub uploads: two public ≤180 s videos and one 300 s; fill returns 2; a matching `teaching_posts.platforms.youtube.title` copies bot, slug, caption + hashtags; `next(1)` returns the older.
  - `test_slot_open_rules` — true for `<staging>.mp4`/`.jpg` of a `reserved`/`processing` row reserved < 2 h ago; false for other names, `published`/`failed` rows, and a row reserved 3 h ago.
  - `test_anon_cannot_touch_closed_objects` — `set role anon`: insert into `storage.objects` for an unreserved name fails; `select` of another object returns 0 rows; insert for an open slot succeeds.
  - `test_token_never_returned` — no function result or raised message contains `TOKEN-IG`.
  - `test_only_service_role_executes` — `anon` lacks EXECUTE on every `public.instagram_*`.

- [ ] **Step 2: Run** `cd reels && python3 -m pytest -q supabase/tests/test_instagram_publish_sql.py` — Expected: FAIL (file missing).

- [ ] **Step 3: Implement `instagram_publish.sql`** to the Interfaces above. Graph errors surface as
  `raise exception 'instagram: <status> <error.message>'`. `instagram_publish` reads the permalink with
  `GET /{media_id}?fields=permalink`. `instagram_backlog_fill` takes public videos ≤ 180 s from
  `public.youtube_uploads(current_date - 400)` not already in the table; bot/slug/caption come from an `approved`
  `teaching_posts` or `outreach_reels` row whose `platforms->'youtube'->>'title'` equals the video title (caption =
  `platforms->'instagram'->>'caption'` + blank line + hashtags joined by spaces), else null.

- [ ] **Step 4: Run** the same command — Expected: all pass; then `python3 -m pytest -q` in `reels/` — Expected: all pass.

- [ ] **Step 5: Commit** `git add reels/supabase && git commit -m "instagram_publish.sql: post list, Graph calls and staging policies (proposed)"`.

### Task 2: `ig_post.py` (outreach)

**Files:**
- Create: `reels/plan/ig_post.py`
- Create: `reels/plan/tests/test_ig_post.py`

**Interfaces:**
- Consumes: Task 1's function names and argument order; `reel_sql.q`.
- Produces the CLI (exit 2 = bad input, nothing on stdout):
  - `reserve-sql --bot B --date D --post N --slug S --caption-file F` | `reserve-sql --backlog VIDEO_ID --caption-file F`
  - `put STAGING MP4 [--cover JPG] --key-file K --out URLS_JSON` → uploads `<staging>.mp4` (and `.jpg`), signs each for
    3600 s, writes `{"video_url", "cover_url"}` (mode 600), prints only `uploaded`. Exit 4: Storage refused (4xx);
    exit 5: kept failing (5 tries, `IG_PUT_BACKOFF`·2ⁿ s); exit 6: the proxy blocked the host. Never prints a URL or the key.
  - `start-sql STAGING URLS_JSON`, `status-sql STAGING`, `publish-sql STAGING`, `fail-sql STAGING --note TEXT`
  - `delete STAGING --key-file K` → deletes both objects (missing cover is fine), prints `deleted`; exit 4/5/6 as `put`.
  - `backlog-fill-sql`, `backlog-next-sql N`, `leftovers-sql`
  - Env `IG_STORAGE_BASE` (default `https://dtyiuknezuzqohdxicbg.supabase.co`; `http://127.0.0.1:<port>` allowed, nothing else).
  - Storage calls: `POST /storage/v1/object/ig-staging/<name>` (headers `apikey`, `Authorization: Bearer <key>`,
    `content-type`), `POST /storage/v1/object/sign/ig-staging/<name>` body `{"expiresIn": 3600}` → `signedURL`,
    `DELETE /storage/v1/object/ig-staging` body `{"prefixes": [...]}`.

- [ ] **Step 1: Write the failing tests** (pattern of `test_yt_upload.py`, fake Storage server on localhost):
  - `test_reserve_sql_quotes_caption_intact` — caption with emoji, `'`, `"`, newlines decodes back exactly (reuse the `unq` decoder).
  - `test_reserve_sql_refuses_bad_input` — bad date, post 0, missing file, `<` in caption.
  - `test_put_uploads_both_and_signs` — fake receives two uploads with `apikey`/Bearer headers; out file holds two URLs starting with the base + `/storage/v1/object/sign/ig-staging/<staging>.`; mode 600; stdout is `uploaded`.
  - `test_put_without_cover` — `cover_url` null.
  - `test_put_never_prints_key_or_urls`; `test_put_refused_exits_4`; `test_put_retries_then_exits_5`; `test_put_proxy_block_exits_6`.
  - `test_start_sql_reads_urls_file`; `test_status_publish_fail_sql`.
  - `test_delete_removes_both`; `test_delete_refused_exits_4`.
  - `test_refuses_foreign_storage_base` — `IG_STORAGE_BASE=https://example.com` → exit 2.
  - `test_staging_must_be_a_uuid` — exit 2.

- [ ] **Step 2: Run** `python3 -m pytest -q reels/plan/tests/test_ig_post.py` — Expected: FAIL (script missing).
- [ ] **Step 3: Implement `ig_post.py`** (stdlib `urllib`, no redirects, as `yt_upload.py`).
- [ ] **Step 4: Run** it and the whole `reels/` suite — Expected: all pass.
- [ ] **Step 5: Commit** `git add reels/plan/ig_post.py reels/plan/tests/test_ig_post.py && git commit -m "ig_post.py: stage, sign and post a reel to Instagram"`.

### Task 3: Sources in the learning bot's descriptions (teaching repo)

**Files:**
- Create: `reels/remotion/tools/sources.py`, `reels/remotion/tools/test_sources.py`
- Modify: `reels/remotion/tools/yt_meta.py` (skip a `Sources:` block when linting; still count it in the description length)

**Interfaces:**
- `reputable(url: str) -> bool`; `kept(script: dict) -> list[dict]` (reputable `sources`, deduplicated by url, in order);
  `yt_block(srcs) -> str` (`"Sources:\n– {claim}: {url}"` lines); `ig_block(srcs) -> str` (`"Sources:\n– {claim}"` lines).
- CLI: `sources.py yt <script.json> <yt.json>` puts the block + blank line just before `SITE_LINE` (replacing an existing
  block); `sources.py ig <script.json> <ig.txt>` puts it + blank line before the last line (the hashtags). No reputable
  sources → file unchanged. Prints `sources: N kept, M left out`.
- Allow-list: suffix match on host for `doi.org, nature.com, science.org, sciencemag.org, royalsocietypublishing.org,
  springer.com, wiley.com, sciencedirect.com, aps.org, jstor.org, britannica.com, cern.ch, home.cern, esa.int, nasa.gov,
  nist.gov, si.edu, nhm.ac.uk, sciencemuseum.org.uk, mathshistory.st-andrews.ac.uk`, plus hosts ending `.edu`, `.gov`,
  or containing `.ac.`/`.edu.`/`.gov.` before a country code.

- [ ] **Step 1: Write the failing tests:** `test_reputable` (doi.org, mit.edu, ox.ac.uk, nasa.gov yes; en.wikipedia.org,
  medium.com, youtube.com, reddit.com, bbc.co.uk no; `notnasa.gov.evil.com` no); `test_koch_snowflake_keeps_only_doi`
  (the real `src/reels/koch-snowflake/script.json`); `test_yt_inserts_before_site_line_and_is_idempotent`;
  `test_ig_inserts_before_hashtags`; `test_no_sources_leaves_files_unchanged`; `test_yt_meta_passes_with_sources_block`.
- [ ] **Step 2: Run** `cd reels/remotion/tools && python3 -m pytest -q test_sources.py` — Expected: FAIL.
- [ ] **Step 3: Implement** `sources.py` and the `yt_meta.py` change.
- [ ] **Step 4: Run** the teaching suite (`python3 -m pytest -q` in `reels/remotion/tools`) — Expected: all pass.
- [ ] **Step 5: Commit** in the teaching repo: `git commit -m "sources.py: cite reputable sources in YouTube and Instagram text"`.

### Task 4: Learning bot posts to Instagram (teaching repo)

**Files:**
- Create: `reels/remotion/tools/ig_post.py` (copy of Task 2, importing `q` from `teach_sql`), `reels/remotion/tools/test_ig_post.py` (copy)
- Modify: `RUNBOOK.md` ("After review": new **Post to Instagram** section after the verdict; Hard limits; Posting)

**Interfaces:** Task 2's CLI; Task 3's `sources.py`.

- [ ] **Step 1:** Copy the two files; run `python3 -m pytest -q test_ig_post.py` — Expected: all pass.
- [ ] **Step 2:** RUNBOOK "After review": before writing `yt-<n>.json` checks, run `sources.py yt`; after the caption lint,
  write `~/teach-run/ig-<n>.txt` (caption, blank line, hashtags) and run `sources.py ig`. After the verdict SQL, for each
  **reel** approved for Instagram: get the publishable key with the Supabase connector (`get_publishable_keys`) into
  `~/.ig-key` (mode 600); `reserve-sql` → `execute_sql` → staging; `put` with `--cover <date>-post <n>-thumbnail.jpg`
  (the alt if Armaan asked); `start-sql`; `status-sql` about once a minute, at most 5 times; then **always** `delete`;
  `FINISHED` → `publish-sql`, else `fail-sql`. Reply lines: *Posted to Instagram: <permalink>* / *Instagram failed:
  <reason>; nothing was posted*. Exit codes 4/5/6 handled like `yt_upload.py`'s. Carousels and images stay manual.
  Hard limits: allow `ig_post.py`, `sources.py`, their printed SQL and `get_publishable_keys`; posting: "uploads approved
  Shorts as private and posts approved reels to Instagram".
- [ ] **Step 3:** Add a runbook test (as `test_publish_skill.py` does) asserting the section names `instagram_reserve`
  order after the verdict and "always" before `delete`; run the suite — Expected: all pass.
- [ ] **Step 4: Commit and push** the teaching repo to `main`.

### Task 5: Outreach bot posts to Instagram, and the backlog in `/publish-shorts`

**Files:**
- Modify: `reels/REELS-RUNBOOK.md` (same **Post to Instagram** section after the verdict, cover `<date>-reel <n>-thumbnail.jpg`,
  caption file `~/reels-run/history/ig-<n>.txt`; Hard limits)
- Modify: `.claude/skills/publish-shorts/SKILL.md` (new part **Instagram backlog**), `reels/plan/tests/test_publish_skill.py`

**Interfaces:** Task 2's CLI.

- [ ] **Step 1: Write failing tests** in `test_publish_skill.py`: the skill mentions `backlog-fill-sql`,
  `backlog-next-sql 2`, `~/Documents/Projects/Memora/instagram-backlog`, "never guess" for an unmatched title, and deletes the local file
  only after `publish-sql` succeeds; the outreach runbook's Instagram section comes after `reel_sql.py verdict`.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3:** Write the runbook section (as Task 4) and the skill part: after the YouTube work, `backlog-fill-sql`;
  `backlog-next-sql 2`; match each title to a file in `~/Documents/Projects/Memora/instagram-backlog` (lowercase, letters and digits only;
  none or several → report and skip); caption = stored caption, else the YouTube title without hashtags + "\n\nLink in
  bio.\n\n#memora"; reserve with `--backlog`; `put` without a cover; then the same start/status/delete/publish steps;
  remove the local file after a successful publish; report each permalink. Also `leftovers-sql`: any name listed →
  tell Armaan to delete it in the dashboard.
- [ ] **Step 4: Run** the whole outreach suite — Expected: all pass.
- [ ] **Step 5: Commit and push** to `claude/keen-hypatia-jaf0ze` and `main`; delete the plan's ledger; hand Armaan:
  the SQL file to apply and the routine-prompt sentence.
