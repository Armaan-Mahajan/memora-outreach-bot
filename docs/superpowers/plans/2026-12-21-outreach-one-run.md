# One Outreach Run + 12-a-day Instagram Limit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The daily outreach run makes 2 reels and 5 image posts, Armaan approves all of them in its chat, approved posts go to Instagram, and the database holds both bots and the backlog to 12 Instagram posts per IST day, dropping anything over.

**Architecture:** The limit and the outreach image posting live in `reels/supabase/instagram_publish.sql` (re-applied by Armaan; upgrades in place). Outreach image posts are reserved by `outreach_drafts` id and started from the draft's own public JPEG URLs, so the session uploads nothing. Small CLI additions print the SQL (`pipeline/publish.py verdict-sql`, `ig_post.py reserve-draft-sql` / `start-draft-sql`); the runbooks wire the image stages into the reels run.

**Tech Stack:** PL/pgSQL (Supabase, `extensions.http`), Python 3 CLIs, pytest with a throwaway local Postgres (`reels/supabase/tests/stubs.sql`), Markdown runbooks with pytest checks.

**Spec:** `docs/superpowers/specs/2026-12-21-outreach-one-run-design.md`

## Global Constraints

- Limit: **12** Instagram posts per **IST calendar day** (`Asia/Kolkata`), across bots `outreach`, `teaching` and the backlog.
- Counted: rows `published` or `processing`, plus `reserved` with `reserved_at > now() - interval '2 hours'`, whose `reserved_at` falls on today's IST date. `failed` and `dropped` never count.
- Over the limit a new post is recorded `dropped` (note `over today's limit of 12`) and never posted; the reserve call returns the text `dropped` (no exception: an exception would roll the record back). Reserving a dropped post again raises `dropped: over today's limit`. A backlog post over the limit stays `waiting`; reserve returns `no room today`.
- Outreach image posts: draft `format` `single_image` → kind `image`, `slideshow` → `carousel`; draft must be `approved`; URLs must start `https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/public/outreach-assets/` and end `.jpg`; 1 URL for an image, 2–10 for a carousel. Caption = draft `caption`, blank line, hashtags joined by spaces. No `is_ai_generated`; comments off after publishing (already in `instagram_publish`).
- Posting order in every run: reels, then carousels, then single images.
- Never apply SQL to the real database (Armaan does). All new public functions: SECURITY DEFINER, `search_path ''`, executable by `service_role` only.
- Commit trailer on every commit:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_01MQpYA7MxNvAVZ5vJHayghK`.
- Push: outreach to `claude/keen-hypatia-jaf0ze` and `main`; teaching to `main`.

## Review Focus

1. Two runs reserving at once with 11 used: only one may get the 12th slot (an advisory lock in reserve; test asserts the lock is taken).
2. A post reserved yesterday at 23:50 IST doesn't count today; one at 00:10 IST today does.
3. A reservation abandoned more than 2 hours ago (run died) doesn't hold a slot.
4. A failed post re-reserved when the day is full is dropped, and a dropped post can't be re-reserved.
5. A draft whose `asset_urls` point anywhere but `outreach-assets` public JPEGs, or whose status isn't `approved`, is refused before any Instagram call.

---

### Task 1: Database — daily limit, dropped posts, outreach image posts

**Files:**
- Modify: `reels/supabase/instagram_publish.sql`
- Modify: `reels/supabase/tests/stubs.sql` (add `public.outreach_drafts`: id uuid pk default gen_random_uuid(), format, status default 'pending', caption, hashtags text[] default '{}', asset_urls text[] default '{}', updated_at timestamptz default now())
- Test: `reels/supabase/tests/test_instagram_publish_sql.py`

**Interfaces:**
- Produces: `instagram_posts.draft_id uuid unique`; status value `dropped`; `private.ig_daily_limit() returns int` (12); `private.ig_used_today() returns int`; `public.instagram_reserve(...)` same 7-arg signature, now returns a uuid, `dropped`, or (backlog) `no room today`; `public.instagram_reserve_draft(draft_id uuid, run_date date, post_no int) returns text` (uuid or `dropped`); `public.instagram_start_draft(staging text) returns text` (container id); `instagram_publish` sets the draft `posted`.

- [ ] **Step 1: Write the failing tests** (helpers: `draft(db, format, status='approved', urls=..., caption=..., hashtags=...)` inserting into `outreach_drafts` and returning its id; `fill_today(db, n)` inserting n `published` rows reserved now)
  - `test_limit_drops_the_thirteenth`: `fill_today(db, 12)`; approve + `reserve()` returns `'dropped'`; the row has status `dropped`, note contains `over today's limit of 12`, staging null; reserving again errors `dropped: over today's limit`; no http requests.
  - `test_limit_counts_reserved_processing_published_today_only`: 11 published today + 1 failed + 1 dropped + 1 reserved 3 h ago → reserve succeeds (uuid); then one more → `dropped`.
  - `test_limit_uses_the_ist_day`: rows reserved at `2026-12-20 23:50 Asia/Kolkata` don't count, rows at `00:10` today IST do (set `reserved_at` explicitly; freeze "today" by inserting relative to `now() at time zone 'Asia/Kolkata'`).
  - `test_limit_is_shared_by_bots_and_backlog`: 12 teaching rows today → outreach reel `dropped`; backlog reserve returns `'no room today'` and its row stays `waiting`.
  - `test_reserve_takes_the_lock`: `pg_get_functiondef('public.instagram_reserve'::regproc)` and `instagram_reserve_draft` both contain `pg_advisory_xact_lock`.
  - `test_reserve_draft`: approved `single_image` draft → kind `image`, `draft_id` set, caption == `caption + '\n\n' + '#a #b #c #d #memora'`; `slideshow` → `carousel`; a `pending`/`rejected` draft errors `not approved`; a `reel` draft errors; a second reserve of a published one errors `already posted`.
  - `test_start_draft_posts_the_draft_images`: carousel draft with 3 URLs → POSTs `{'image_url': u, 'is_carousel_item': True}` ×3 then `{'media_type': 'CAROUSEL', 'children': 'K1,K2,K3', 'caption': ...}`; no `is_ai_generated` anywhere; image draft → one POST `{'image_url', 'caption'}`.
  - `test_start_draft_refuses_foreign_or_wrong_count_urls` (parametrized): a `/object/sign/` URL, another host, a `.png`, image with 2 URLs, carousel with 1 or 11 → error, zero http requests.
  - `test_publish_marks_the_draft_posted`: after publish the draft's status is `posted`; with the permalink read failing it is still `posted`.
  - Upgrade test: after v1 fixture + current file twice, `dropped` is accepted by the status check and `draft_id` exists.
- [ ] **Step 2: Run** `python3 -m pytest -q reels/supabase/tests` — Expected: the new tests FAIL (no `outreach_drafts` / functions).
- [ ] **Step 3: Implement** in `instagram_publish.sql`: upgrade block (add `draft_id`; drop `instagram_posts_status_check` and re-add it with `dropped`; v1's inline check has that auto name); `private.ig_daily_limit()`, `private.ig_used_today()`; in `instagram_reserve` take `pg_advisory_xact_lock(hashtext('instagram_daily_limit'))` then compare `ig_used_today()` with the limit after validation and before reserving (new post: insert/update the row as `dropped` and return `'dropped'`; backlog: return `'no room today'`), and treat an existing `dropped` row like `already posted`. `instagram_reserve_draft`: same lock and limit, validates the draft, builds the caption, reuses the caption checks (factor them into `private.ig_check_caption(text)`). `instagram_start_draft`: validates and takes the draft's `asset_urls`, then the same quota check and container building as `instagram_start_photos` (factor that into `private.ig_photo_containers(v_row instagram_posts, urls text[], tok text) returns text`). `instagram_publish`: in its no-raise section, `update outreach_drafts set status = 'posted', updated_at = now() where id = v_row.draft_id` inside `begin … exception when others then null; end`. `instagram_start` / `instagram_start_photos` refuse rows with a `draft_id`. Header comment and grants/revokes for every new function.
- [ ] **Step 4: Run** the suite — Expected: all pass (incl. existing 82).
- [ ] **Step 5: Commit** `Instagram SQL: 12-a-day limit across both bots, dropped posts, outreach image posts from their drafts`.

### Task 2: `publish.py verdict-sql`

**Files:**
- Modify: `pipeline/publish.py`
- Create: `pipeline/tests/test_publish_verdict.py`

**Interfaces:**
- Produces: `python3 pipeline/publish.py verdict-sql --verdict FILE` where FILE is `{"approved": [uuid, …], "rejected": [uuid, …]}`; prints one statement:
  `update outreach_drafts d set status = v.status, updated_at = now() from (values ('<id>'::uuid, 'approved'), …) v(id, status) where d.id = v.id and d.status = 'pending' returning d.id, d.status;`
  Exit 2 (nothing on stdout) when: a value isn't a lowercase uuid, an id is in both lists or twice, both lists are empty, or the file is unreadable.

- [ ] **Step 1: Write the failing tests**: `test_verdict_sql_sets_each_draft` (exact text match for 1 approved + 1 rejected), `test_verdict_sql_refuses` (parametrized over the four exit-2 cases), `test_verdict_sql_is_ascii` (all chars `' '..'~'`).
- [ ] **Step 2: Run** `python3 -m pytest -q pipeline/tests` — Expected: FAIL (no subcommand).
- [ ] **Step 3: Implement** `cmd_verdict_sql(args)` and its subparser.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `publish.py verdict-sql: record the chat verdict on image drafts`.

### Task 3: `ig_post.py` draft commands

**Files:**
- Modify: `reels/plan/ig_post.py`, `reels/plan/tests/test_ig_post.py`
- Copy to teaching: `reels/remotion/tools/ig_post.py`, `reels/remotion/tools/test_ig_post.py` (with the two existing substitutions: `teach_sql`, `SCRIPT` path)

**Interfaces:**
- Consumes: Task 1's `instagram_reserve_draft`, `instagram_start_draft`.
- Produces: `ig_post.py reserve-draft-sql --draft UUID --date YYYY-MM-DD --post N` → `select public.instagram_reserve_draft('<uuid>', '<date>', N);` and `ig_post.py start-draft-sql STAGING` → `select public.instagram_start_draft('<staging>');`.

- [ ] **Step 1: Write the failing tests**: exact output for both; `reserve-draft-sql` exits 2 with an uppercase/short uuid, a bad date, post 0.
- [ ] **Step 2: Run** `python3 -m pytest -q reels/plan/tests/test_ig_post.py` — Expected: FAIL.
- [ ] **Step 3: Implement** both subcommands; docstring lines.
- [ ] **Step 4: Run** — Expected: PASS; copy to teaching and run its `test_ig_post.py` — PASS.
- [ ] **Step 5: Commit** both repos (`ig_post.py: reserve-draft-sql and start-draft-sql for outreach image posts`).

### Task 4: Outreach runbooks — one run

**Files:**
- Modify: `reels/REELS-RUNBOOK.md`, `RUNBOOK.md`, `README.md`
- Test: `reels/plan/tests/test_publish_skill.py` (outreach runbook checks live here)

**Interfaces:**
- Consumes: Tasks 1–3's commands.

- [ ] **Step 1: Write the failing tests**:
  - `test_reels_runbook_makes_the_image_posts`: REELS-RUNBOOK has `## Image posts` after `### 9. Deliver` and before `## After review`; it names `RUNBOOK.md`, `3 single images`, `2 carousels`, `draft_id.txt`, and says one file message per image post.
  - `test_after_review_records_the_image_verdict`: After review contains `publish.py verdict-sql` and `images` in the example reply.
  - `test_post_to_instagram_order_and_limit`: in Post to Instagram, `$G reserve-sql` < `reserve-draft-sql` < `start-draft-sql`; the text has `reels, then carousels, then single images`, `dropped`, `Dropped: over today's limit of 12`; no `$G put S` for image posts (the draft section has no `put-photos`).
  - `test_image_runbook_has_no_dashboard`: `RUNBOOK.md` has no `npm run dev` and no `Pending** tab`; its intro says the stages run inside the reels run.
  - Hard limits of REELS-RUNBOOK allow `pipeline/publish.py`, Sonnet subagents per image post, the `~/previews` fetch, and `outreach_drafts` status changes only through `verdict-sql`.
- [ ] **Step 2: Run** `python3 -m pytest -q reels/plan/tests/test_publish_skill.py` — Expected: FAIL.
- [ ] **Step 3: Edit the runbooks.**
  - REELS-RUNBOOK:
    - New `## Image posts` section: run `RUNBOOK.md` Stages 0–8 for 3 single images, then 2 carousels, one at a time. Keep each post's draft id in `~/work/post-<n>/draft_id.txt`.
    - Delivery: the reels, then each image post's preview JPEGs from `~/previews/preview/<render id>/` with its caption.
    - After review: an example reply naming reels and images. Write `~/work/images-verdict.json`, run `verdict-sql`, and check the returned row count.
    - Post to Instagram: handle `dropped` for reels. Add an image-post subsection: `reserve-draft-sql`, `start-draft-sql`, status checks, publish, `fail-sql`; no put or delete. Post in order: reels, carousels, images.
    - Reply lines and Hard limits updated.
  - RUNBOOK.md: the intro says it's no longer a routine of its own, Stage 8 ends at the queued `pending` draft, and Stage 9 and the dashboard text are removed. Add a caption `voice_lint.py caption` check in Stage 2, before queuing.
  - README: one run; image posts approved in chat and posted; the 12-a-day limit.
- [ ] **Step 4: Run** `python3 -m pytest -q reels/plan/tests` — Expected: PASS.
- [ ] **Step 5: Commit** `Outreach: one daily run for reels and image posts, approved in chat, 12-a-day Instagram limit`.

### Task 5: Learning bot runbook, `/publish-shorts`, push

**Files:**
- Modify: teaching `RUNBOOK.md`, `reels/remotion/tools/test_runbook_instagram.py`; outreach `.claude/skills/publish-shorts/SKILL.md`, `reels/plan/tests/test_publish_skill.py`

- [ ] **Step 1: Write the failing tests**: teaching `test_posting_order_and_the_daily_limit` (Post to Instagram says `reels first, then carousels, then images`, handles `dropped`, reply line `Dropped: over today's limit of 12`); outreach `test_skill_stops_the_backlog_when_the_day_is_full` (backlog section handles `no room today`: stop posting the backlog this run, report it).
- [ ] **Step 2: Run** both — Expected: FAIL.
- [ ] **Step 3: Edit** both docs.
- [ ] **Step 4: Run** both repos' full suites: `python3 -m pytest -q reels/plan/tests reels/supabase/tests pipeline/tests` (outreach) and `python3 -m pytest -q reels/remotion/tools` (teaching) — Expected: all pass.
- [ ] **Step 5: Commit and push** both repos (outreach to both branches).

## After the build (for Armaan)

Re-apply `reels/supabase/instagram_publish.sql`; attach `memora-outreach-render-previews` to "Memora Outreach Bot (R)"; change its prompt's posting sentence to name image posts (exact text given in the hand-off); delete "Memora Static Generation" at its routines page; `git pull --ff-only` on the Mac for `/publish-shorts`.
