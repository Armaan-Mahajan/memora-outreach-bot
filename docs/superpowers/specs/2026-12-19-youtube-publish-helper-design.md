# YouTube publishing after approval: design

Approved by Armaan in chat, 2026-12-19. Covers both bots (memora-outreach-bot and memora-teaching-bot).

## Why
Today Armaan approves reels in the bot's chat, then uploads each YouTube Short by hand from the text the bot writes.
He wants approval to be the last thing he does by hand: the Short goes up with all its metadata, waits for YouTube's
checks, gets the previously posted video as its "related video", and goes public.

## Goals
- On approval, the bot run uploads each approved Short with the metadata it already writes (`yt-<n>.json`).
- A Short is never public before YouTube's checks pass and its related video is set.
- Related video: if the post is a series part whose previous part is on YouTube, that part; otherwise the channel's most
  recent public Short at the moment of publishing, whichever bot made it.
- The Studio steps run from a helper Armaan starts by hand on his Mac (`/publish-shorts`), written as goals and checks,
  not click paths, so it survives Studio redesigns.

## Non-goals
- Instagram (stays manual).
- A scheduled helper. Armaan triggers it himself.
- Custom Shorts thumbnails (the Data API does not set them for Shorts). *Changed 28 December 2026: the helper picks a frame of the
  video as the thumbnail in Studio, and the related video is always the Short posted just before.*

## Anti-goals (a failure even if it "works")
- A Short goes public with a failed or pending check, or with the wrong related video.
- The helper touches any video that is not on the waiting list.
- A secret leaves the database, or a second OAuth client or flow appears.
- The helper signs in to Google itself.

## Constraints found
- The bots' YouTube access is an OAuth client in Vault (`yt_client_id`, `yt_client_secret`,
  `yt_refresh_token`), used only inside `SECURITY DEFINER` functions (`private.yt_access_token()`, `private.yt_get()`,
  via the `http` extension). Checked 2026-12-19 (scopes only, through Google's tokeninfo inside SQL): its token already
  carries `youtube`, `youtube.upload` and `youtube.force-ssl`, so uploading needs **no re-consent**.
- The Data API has no field for a Short's related video, and no field for Studio's copyright / ad-suitability checks.
  It does have `status.uploadStatus`, `rejectionReason`, `processingDetails` and `contentDetails.licensedContent`.
- Uploads: a dedicated bucket, 1 unit a call, 100 uploads a day per project (videos.insert page, read 2026-12-19). The same
  page set says unverified projects' uploads are no longer forced private; older copies said they were. The first
  complete upload proves which.
- **Proven 2026-12-19:** an upload session started inside the database (token never left it) accepted the first 2 MiB of
  a real reel sent from a cloud container **with no `Authorization` header** (HTTP 308, `range: bytes=0-2097151`). The
  session was left unfinished, so no video was created.
- The desktop app's built-in browser is not available in cloud sessions, so the bot runs cannot do the Studio steps.
- The bot runs' environment ("Memora Reels") allows `*.supabase.co` but not `www.googleapis.com`.
- A 20-50 MB MP4 cannot go through `execute_sql` (the image path's base64 chunks are far too slow for video).

## Approaches considered
1. **API upload, Armaan links the related video by hand, bot makes it public on his "linked".** Least to build; a tap-through
   per Short; checks are the API's signals only.
2. **API upload, then a helper on Armaan's Mac does the Studio steps in the built-in browser.** Real Studio checks and no
   manual linking; needs the Mac and a helper to maintain. **Chosen**, triggered by hand rather than on a schedule.
3. Built-in browser from the bot run itself: not possible (cloud sessions have no built-in browser).

## Design

### 1. Upload (bot run, cloud), after Armaan approves
- For each approved Short, after its `yt-<n>.json` passes `yt_meta.py`:
  1. The run calls a new database function that starts a **resumable upload** with the metadata and returns the one-time
     upload URL. Fixed in the function, not left to the caller: `privacyStatus: private`, `categoryId: 27` (Education),
     `defaultLanguage`/`defaultAudioLanguage: en`, `selfDeclaredMadeForKids: false` (not made for kids),
     `containsSyntheticMedia: true` (the runbooks' standing rule: "altered or synthetic content" = yes, the voice is AI),
     and **no age restriction** (no `contentRating.ytRating`, so viewers under 18 can
     watch; Armaan, 2026-12-19).
  2. A script sends the MP4 to that URL (resumable, resumes on a dropped connection), and reads back the video id.
  3. The run adds the Short to the **waiting list** and records the video id with the post's verdict.
- The upload URL is single-use and scoped to that one upload; it goes to a file, not into the chat or the report.
- The upload URL accepts the bytes without a bearer header (proven, see Constraints). No Supabase Storage: Armaan doesn't
  want the space used, and it isn't needed.

### 2. Database (proposed SQL; Armaan applies it, as always)
- `public.youtube_publish_queue`: video id (unique), bot (`outreach` / `teaching`), slug, title, `related_video_id`
  (filled only for a series part), status (`waiting` / `public` / `stuck`), note, queued / published times.
- `public.youtube_start_upload(meta jsonb, bytes bigint)`: validates the metadata (lengths, the fixed fields above), uses the
  existing Vault token, returns the upload URL. `service_role` only, like the other YouTube functions.
- Reads of a video's state (processing, upload status, rejection, licensed content, privacy) reuse `private.yt_get` in a
  small function next to `youtube_uploads()`.
- No new OAuth client and no re-consent: the existing token already allows uploads.

### 3. The helper: `/publish-shorts` on Armaan's Mac
- A project skill in memora-outreach-bot (`.claude/skills/publish-shorts/`), run in a local session in a clone of the repo
  (`git pull` first, so updates arrive without re-pasting anything). Uses the built-in browser (already signed in to Studio)
  and the Supabase connector.
- For each waiting Short, oldest first, it works toward goals, each with a read-back check:
  1. **Open the Short's details in Studio** (by its video id) and confirm the title matches the waiting list.
  2. **Checks are done and clean.** Also confirm through the API: processed, not rejected, not claimed. If checks are still
     running, wait a few minutes, then leave it `waiting` for the next run. If anything is flagged, mark it `stuck` with
     Studio's words and leave it private.
  3. **Audience is right:** "No, it's not made for kids" and no age restriction. Fix it if Studio shows otherwise.
  4. **Related video is set** to the series' previous part, or else the channel's most recent public Short. Read it back.
  5. **Visibility is Public and saved.** Confirm in the content list and through the API.
  6. Mark it `public` with the time.
- **Stop rules** (do nothing more, report): a Google sign-in or verification page; a page it can't make sense of; any step
  that would change a video not on the list; a related video it can't identify with certainty.
- Ends with a short report: published, still waiting, stuck (with reasons).

### 4. Bot changes (both repos)
- RUNBOOK "After review": upload and queue each approved Short after its text passes; the reply to Armaan lists what was
  queued and says to run `/publish-shorts`. Instagram text stays as today.
- A series part's queue row gets the previous part's video id (from the recorded verdict, or by title through
  `youtube_uploads()` for parts uploaded by hand).

### 5. Armaan's one-time setup
1. Apply the proposed SQL.
2. Add `www.googleapis.com` to the "Memora Reels" environment's allowed hosts.
3. Clone memora-outreach-bot on the Mac; open a local session there and sign in to Studio in the built-in browser.
4. In both routine prompts, replace "Never post anything" with "Never post anything except uploading approved Shorts as
   private, as the runbook says".

## Order of work
1. Write the proposed SQL, the upload script and the helper skill, with tests for everything that runs offline.
2. Armaan does setup steps 1-2. The first complete upload (private) shows whether YouTube locks API uploads as private
   for this project; if it does, stop and tell Armaan (it needs YouTube's API audit).
3. Wire both runbooks, then a first real run end to end, with Armaan watching `/publish-shorts`.

## How the pieces talk (as today)
- Bot runs reach the database the way `teach_sql.py` / `reel_sql.py` do: a script prints the SQL, the session runs it
  through the Supabase connector and saves the result to a file the next script reads.
- The helper reads and updates `youtube_publish_queue` the same way, through the Supabase connector in the local session.

## Left to the builder
- Script names and where the upload script lives in each repo (one shared copy if the repos allow it).
- How the helper waits between check polls, within "a few minutes".
- The exact SQL validation messages.

## Calls made on Armaan's behalf (check these)
- `containsSyntheticMedia: true`, changed during the build: both bots' runbooks already tell Armaan to answer "yes" to
  "altered or synthetic content" (AI voice), and that standing rule wins over the design's first guess.
- The helper makes the Short public in Studio. The bot run stays upload-only: its database function can only start
  uploads as private, even though the token itself could do more.
- If the Mac is off, Shorts wait; nothing goes public without the helper.
