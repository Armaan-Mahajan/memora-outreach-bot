# YouTube Publish Helper Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** After Armaan approves reels in a bot run, the run uploads each approved Short to YouTube as private and queues it; `/publish-shorts`, run by Armaan on his Mac, waits for Studio's checks, sets the related video and makes it public.

**Architecture:** Proposed SQL (Armaan applies it) adds a waiting list and `SECURITY DEFINER` functions that start a resumable upload with the Vault token and read video state. A stdlib Python script in each bot prints the SQL (run through the Supabase connector) and sends the MP4 to the one-time upload URL. A project skill in memora-outreach-bot drives Studio through the desktop app's built-in browser, by goals and read-backs.

**Tech Stack:** Postgres 16 / Supabase (`http` extension, Vault), Python 3 stdlib (`urllib`), pytest, a Claude Code project skill.

**Spec:** `docs/superpowers/specs/2026-12-19-youtube-publish-helper-design.md`

## Global Constraints
- Every upload is `privacyStatus: private`, `categoryId: 27`, `defaultLanguage`/`defaultAudioLanguage: en`, `selfDeclaredMadeForKids: false`, `containsSyntheticMedia: true` (ruling, Task 2: the runbooks' standing AI-label rule), and no `contentRating.ytRating` (no age restriction). Fixed in SQL, not taken from the caller.
- No secret leaves the database; no new OAuth client or flow; never print Vault values or the environment.
- Never apply SQL: `reels/supabase/youtube_publish.sql` is proposed; Armaan applies it.
- No Supabase Storage.
- The upload URL goes to a file, never into a report or a chat reply.
- SQL strings from Python go through the repo's `q()` (printable ASCII, `chr()` for the rest).
- Related video: the series' previous part if it is on YouTube, else the channel's most recent public Short (≤ 180 s) at publish time, whichever bot made it; never the video itself.
- The helper never touches a video that is not on the waiting list, and never signs in to Google.
- Commit trailer exactly as the session gives it; no model identifiers in commits or code. Outreach pushes to `claude/keen-hypatia-jaf0ze` and `main`; teaching pushes to `main`.

## Review Focus
1. Titles/descriptions with apostrophes, emoji, `#`, `<`/`>` and newlines must arrive intact, and `<`/`>` (YouTube refuses them) must be refused before upload — pinned in Task 1 and Task 2.
2. A dropped connection mid-upload resumes from YouTube's `Range`, not from 0, and a dead upload URL (404/410) stops with a clear message and queues nothing — Task 2.
3. Re-running "After review" for the same post must not upload a second copy — Task 1 (`youtube_start_upload` refuses when the queue has that bot/date/post).
4. The "most recent public Short" excludes non-public videos, videos over 180 s and the Short being published — Task 1.
5. A series part whose previous part was uploaded by hand (not on the waiting list) still finds it, by the title recorded in `teaching_posts.platforms` — Task 1.

---

### Task 1: Proposed SQL and its local test harness (memora-outreach-bot)

**Files:**
- Create: `reels/supabase/youtube_publish.sql`
- Create: `reels/supabase/tests/stubs.sql` (local stand-ins for `extensions.http*`, `private.yt_*`, `public.youtube_uploads`, `public.teaching_posts`)
- Create: `reels/supabase/tests/test_youtube_publish_sql.py`

**Ruling (vs spec):** `youtube_start_upload` also takes `bot, run_date, post_no`, so it can refuse a second upload of the same post (Review Focus 3). Cost if wrong: one wider signature.

**Interfaces:**
- Produces (all `security definer`, `set search_path = ''`, executable by `service_role` only, revoked from `public, anon, authenticated`):
  - table `public.youtube_publish_queue(id bigint identity pk, video_id text unique not null check (video_id ~ '^[A-Za-z0-9_-]{11}$'), bot text check in ('outreach','teaching'), run_date date not null, post_no int not null, slug text not null, topic_slug text, title text not null, related_video_id text, status text not null default 'waiting' check in ('waiting','public','stuck'), note text, queued_at timestamptz default now(), published_at timestamptz, unique (bot, run_date, post_no))`, RLS on, no policies.
  - `public.youtube_start_upload(meta jsonb, bytes bigint, bot text, run_date date, post_no int) returns text` — the upload URL.
  - `public.youtube_queue_add(video_id text, bot text, run_date date, post_no int, slug text, topic_slug text, title text, related_video_id text) returns jsonb` — the row.
  - `public.youtube_video_state(video_ids text[]) returns jsonb` — `[{video, title, upload_status, failure_reason, rejection_reason, processing_status, privacy, licensed, made_for_kids}]`.
  - `public.youtube_latest_public_short(exclude_video text) returns jsonb` — `{video, title, published}` or `null`.
  - `public.youtube_series_previous(prev_topic_slug text) returns text` — video id or `null`.
  - `public.youtube_queue_mark(video_id text, status text, note text) returns jsonb`.

- [ ] **Step 1: Write the harness and failing tests.** A module-scoped fixture: `initdb` into a temp dir and `pg_ctl start` on a unix socket only (`-k <tmp> -h ''`), run as the `postgres` user via `runuser` when uid is 0; skip the module if `/usr/lib/postgresql/*/bin/initdb` is missing. Load `stubs.sql`, then `youtube_publish.sql`. The `extensions.http` stub records each request in `stub.requests` and returns the next row of `stub.responses`. Tests:

```python
def test_start_upload_sends_fixed_fields_and_returns_location(db):
    db.respond(200, headers={"Location": "https://www.googleapis.com/upload/youtube/v3/videos?upload_id=XYZ"})
    url = db.one("select public.youtube_start_upload(%s::jsonb, 17638750, 'outreach', '2026-12-20', 1)",
                 json.dumps({"title": "It's 8 km/s #shorts", "description": "Line one\nLine two 🙂", "tags": "orbits, memora",
                             "status": {"privacyStatus": "public"}, "contentDetails": {"contentRating": {"ytRating": "ytAgeRestricted"}}}))
    assert url.endswith("upload_id=XYZ")
    req = db.last_request()
    assert req.method == "POST" and "uploadType=resumable" in req.uri and "part=snippet,status" in req.uri
    assert req.header("X-Upload-Content-Length") == "17638750" and req.header("X-Upload-Content-Type") == "video/mp4"
    body = json.loads(req.content)
    assert body["status"] == {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
    assert "contentDetails" not in body
    assert body["snippet"] == {"title": "It's 8 km/s #shorts", "description": "Line one\nLine two 🙂", "tags": ["orbits", "memora"],
                               "categoryId": "27", "defaultLanguage": "en", "defaultAudioLanguage": "en"}

def test_start_upload_refuses_angle_brackets_and_long_titles(db): ...   # '<' or '>' in title/description; title > 100 chars; description > 5000 bytes; tags > 500 chars → exception naming the field; no request sent
def test_start_upload_refuses_a_post_already_queued(db): ...            # a queue row for ('outreach', date, 1) → exception "already uploaded: <video_id>"; no request sent
def test_start_upload_reports_youtube_error(db): ...                     # 403 with {"error":{"message":"quotaExceeded"}} → exception containing HTTP 403 and the message
def test_queue_add_is_idempotent_on_video_id(db): ...                    # same video_id twice → one row, second call returns the existing row
def test_video_state_maps_fields(db): ...                                # canned videos.list item → the documented keys; part includes status,processingDetails,contentDetails
def test_latest_public_short_skips_private_long_and_excluded(db): ...    # stub youtube_uploads: newest is private, next is PT4M, next is the excluded id, next is public PT45S → that one
def test_series_previous_prefers_queue_then_recorded_title(db): ...      # queue row with topic_slug → its id; else teaching_posts.platforms->'youtube'->>'title' matched in youtube_uploads → that id; else null
def test_queue_mark_rejects_unknown_status_and_unknown_video(db): ...
def test_functions_are_service_role_only(db): ...                        # has_function_privilege('anon', ...) is false for each function; anon can't select the table
```

- [ ] **Step 2: Run it to verify it fails.** Run: `cd reels && python3 -m pytest -q supabase/tests` — Expected: FAIL (`youtube_publish.sql` missing).
- [ ] **Step 3: Write `youtube_publish.sql`.** Header comment in the style of `improvement_bot.sql` (what each object is for, "proposed: Armaan applies it", no new OAuth). `youtube_start_upload` takes only `title`, `description`, `tags` from `meta` (tags: comma string or array, trimmed), checks the queue first, calls `extensions.http` with `private.yt_access_token()`, returns the `location` header, raises on non-200 or a missing location. `youtube_latest_public_short` reads `public.youtube_uploads(current_date - 60)`; ISO durations ≤ `PT3M`. `youtube_series_previous` looks in the queue by `topic_slug` (status `public` or `waiting`), then `teaching_posts` by `topic_slug` → its recorded YouTube title → `youtube_uploads(current_date - 120)`.
- [ ] **Step 4: Run to verify it passes.** Same command — Expected: all pass.
- [ ] **Step 5: Commit** `reels/supabase/youtube_publish.sql reels/supabase/tests/` — "Proposed SQL: YouTube upload start, waiting list and state reads".

### Task 2: `yt_upload.py` and the outreach runbook (memora-outreach-bot)

**Files:**
- Create: `reels/plan/yt_upload.py`
- Create: `reels/plan/tests/test_yt_upload.py`
- Modify: `reels/REELS-RUNBOOK.md` ("After review"; "Hard limits" if it forbids posting)

**Interfaces:**
- Consumes: Task 1's function signatures.
- Produces (CLI; every SQL-printing command prints one statement to stdout):
  - `yt_upload.py start-sql <yt.json> <mp4> --bot <outreach|teaching> --date <YYYY-MM-DD> --post <n>` → `select public.youtube_start_upload(...)`; exits 2 on a missing/empty MP4 or `<`/`>` in the text.
  - `yt_upload.py save-url <result-file> <url-file>` → reads the saved `execute_sql` result, extracts the one `https://www.googleapis.com/upload/youtube/v3/videos?…upload_id=…` URL, writes it to `<url-file>` (mode 600), prints only "saved".
  - `yt_upload.py put <url-file> <mp4> --out <video.json>` → resumable upload in 8 MiB chunks (multiple of 256 KiB); on a connection error or 5xx, asks `Content-Range: bytes */<size>`, resumes from the returned `Range` (up to 5 tries, backoff 2/4/8/16/32 s); on 200/201 writes `{"video_id": "...", "privacy": "..."}`; on 404/410 exits 3 with "upload URL expired: start again"; never prints the URL.
  - `yt_upload.py queue-sql <video.json> <yt.json> --bot --date --post --slug [--topic-slug S] [--related ID]` → `select public.youtube_queue_add(...)`.
  - `yt_upload.py state-sql <video_id>...` → `select public.youtube_video_state(...)`.
- Uses the `q()` quoting from `reel_sql.py` (import it, don't copy it).

- [ ] **Step 1: Write the failing tests** against a local `http.server` fake upload endpoint on a thread (plain HTTP; the script accepts any URL whose path contains `/upload/youtube/v3/videos` and whose query has `upload_id`):
  - `test_start_sql_quotes_text_intact` — title `It's "8" km/s 🙂`, description with newlines → the printed SQL has no backslashes, is printable ASCII, and round-trips through local `psql -Atc "select <expr>"` (skip if no psql) to the original strings.
  - `test_start_sql_refuses_angle_brackets` → exit 2, nothing printed on stdout.
  - `test_put_uploads_in_chunks_and_writes_video_id` — fake server takes 8 MiB chunks, returns 308 + `Range`, final 200 `{"id":"abcdefghijk","status":{"privacyStatus":"private"}}`; asserts chunk boundaries and no `Authorization` header sent.
  - `test_put_resumes_from_server_range_after_a_drop` — server closes the connection mid-chunk once, then reports `Range: bytes=0-8388607`; the next PUT starts at 8388608.
  - `test_put_expired_url_exits_3_and_writes_nothing`.
  - `test_put_never_prints_the_url` — stdout/stderr of all runs above contain no `upload_id`.
  - `test_save_url_extracts_one_url_and_chmods_600`.
  - `test_queue_sql_carries_related_and_topic_slug`.
- [ ] **Step 2: Run to verify they fail.** `cd reels && python3 -m pytest -q plan/tests/test_yt_upload.py` — Expected: FAIL (no module).
- [ ] **Step 3: Implement `reels/plan/yt_upload.py`** (stdlib only: `urllib.request` honours `HTTPS_PROXY`; build the SSL context from `SSL_CERT_FILE` when set).
- [ ] **Step 4: Run the whole reels suite.** `cd reels && python3 -m pytest -q` — Expected: all pass (55 + new).
- [ ] **Step 5: Runbook.** In "After review", after `yt_meta.py` passes for each approved reel and before `reel_sql.py verdict`: the five commands in order (`start-sql` → `execute_sql` → save result → `save-url` → `put` → `queue-sql` → `execute_sql`), each one's failure rule (stop that reel, say why in the reply, never retry an upload whose `put` exited 0). Related: outreach never has a series, so no `--related`. The reply to Armaan lists each queued Short (title, video id) and ends "Run `/publish-shorts` on your Mac to publish them." Keep the YouTube text block in the reply (it's the record). If "Hard limits" says never post, change it to "never post anything except the private uploads in After review".
- [ ] **Step 6: Commit** `reels/plan/yt_upload.py reels/plan/tests/test_yt_upload.py reels/REELS-RUNBOOK.md` — "Outreach: upload approved Shorts privately and queue them".

### Task 3: The teaching bot's upload (memora-teaching-bot)

**Files:**
- Create: `reels/remotion/tools/yt_upload.py` (copy of Task 2's script; its own `q()` import from `teach_sql.py`)
- Create: `reels/remotion/tools/test_yt_upload.py` (Task 2's tests, adapted paths)
- Modify: `reels/remotion/tools/history.py` (new subcommand `prev-part`)
- Modify: `reels/remotion/tools/test_history_story.py`
- Modify: `RUNBOOK.md` ("After review", "Hard limits")

**Interfaces:**
- Consumes: Task 1 SQL; Task 2 CLI (same commands, `--bot teaching`).
- Produces: `history.py prev-part <topic_slug>` → prints the previous part's topic slug, or nothing (exit 0) for a part 1 / non-series topic.

- [ ] **Step 1: Failing tests:** `test_prev_part_names_the_previous_topic` (`gabriels-horn`, part 2 of "Infinity, drawn" → `koch-snowflake`; `block-overhang` → `gabriels-horn`), `test_prev_part_is_empty_for_part_one_and_non_series`; plus the copied yt_upload tests.
- [ ] **Step 2: Run to verify they fail.** `cd reels/remotion/tools && python3 -m pytest -q` — Expected: the new tests FAIL.
- [ ] **Step 3: Implement** `prev-part` and copy `yt_upload.py`.
- [ ] **Step 4: Run the suite.** Same command — Expected: all pass (78 + new).
- [ ] **Step 5: Runbook.** Same After-review steps as Task 2, only for posts where `posted_as` includes `reel` and `platforms` includes YouTube. A series part: run `history.py prev-part`, then `select public.youtube_series_previous(<slug>)`; pass the id as `--related` when it is not null, and pass `--topic-slug` for every post. Hard limits: allow "the private uploads in After review".
- [ ] **Step 6: Commit and push to main** — "Teaching: upload approved Shorts privately and queue them".

### Task 4: `/publish-shorts` (memora-outreach-bot)

**Files:**
- Create: `.claude/skills/publish-shorts/SKILL.md`
- Create: `reels/plan/tests/test_publish_skill.py`

**Interfaces:**
- Consumes: Task 1's `youtube_publish_queue`, `youtube_video_state`, `youtube_latest_public_short`, `youtube_queue_mark`.

- [ ] **Step 1: Failing test** `test_publish_skill_names_real_functions_and_rules`: the skill's frontmatter has `name: publish-shorts` and a description; every `public.youtube_*` name in it exists in `youtube_publish.sql`; it contains the stop rules (sign-in page, unreadable page, a video not on the list, an uncertain related video) and the audience check ("not made for kids", "no age restriction").
- [ ] **Step 2: Run to verify it fails.** `cd reels && python3 -m pytest -q plan/tests/test_publish_skill.py` — Expected: FAIL (file missing).
- [ ] **Step 3: Write the skill.** Goal-and-check style, no click paths or selectors. In order: `git pull` (stop if it fails); Supabase `get_project` must be ACTIVE_HEALTHY; read `waiting` rows oldest first; per Short, the six goals from the spec's section 3 with their read-backs, the API cross-check via `youtube_video_state` (processed, no rejection, not licensed, private until the last step), checks still running → wait up to ~5 min polling every minute, then leave it `waiting`; related video = row's `related_video_id`, else `youtube_latest_public_short(<this id>)`, and confirm its title on the page; mark `public`/`stuck` with `youtube_queue_mark` (notes dollar-quoted). Built-in browser rules: read with `get_page_text`/`read_page`, screenshots only to understand a layout. Ends with the report: published, waiting, stuck with reasons.
- [ ] **Step 4: Run to verify it passes**, then the whole reels suite.
- [ ] **Step 5: Commit and push both branches** — "Add /publish-shorts helper skill".

### Task 5: Hand-off (Armaan; no code)
- [ ] Send Armaan: (1) apply `reels/supabase/youtube_publish.sql`; (2) add `www.googleapis.com` to "Memora Reels"; (3) clone memora-outreach-bot on the Mac, open a local session in it, sign in to Studio in the built-in browser; (4) the exact replacement line for both routine prompts: "Never post anything except uploading approved Shorts as private, as the runbook says"; (5) the first run: watch the first complete upload's `privacy` in `video.json` and the Studio page; if YouTube locked it as private for the project, stop and raise the API audit.
