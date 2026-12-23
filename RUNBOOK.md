# Image posts

How Memora's single-image and slideshow posts are made, checked and queued as drafts. This is **not a routine of its own**
any more (the old "Memora Static Generation" task is retired): its stages run inside the daily reels run, which follows
`reels/REELS-RUNBOOK.md` and sends here at its "Image posts" step. That run makes 3 single images, then 2 slideshows, with
these stages; Armaan approves them in the run's chat, and the reels run records his verdict and posts the approved ones to
Instagram. The stages below end at Stage 8, with the draft queued as `pending`. Read this file in full before the first
image post; nothing in the reels stages applies here, and nothing here applies to the reels.

## Where you are

A Claude Code cloud session on Anthropic's infrastructure, started by the reels routine's schedule. Nothing here touches Armaan's Mac. What you can reach, and how:

- **Repositories (already cloned on their default branches by the routine; never clone them yourself):**
  `memora-outreach-bot` (this pipeline: templates, `pipeline/`, `topics.json`, `claude-knowledge/`) and
  `memora-outreach-render-previews` (private; the render worker pushes a copy of every finished render there, which is how you see it in Stage 5).
  The reels run's stage 1 links them as `~/ob` and `~/previews`; `cd ~/ob` before Stage 0. If `~/previews` is missing, the routine doesn't attach
  `memora-outreach-render-previews`: skip the image posts and report "the routine's repository list is missing
  memora-outreach-render-previews" (Stage 5 can't look at a render without it).
  Run every command below from `~/ob`, but **write every file you create under `~/work`** (`mkdir -p ~/work` first; batch-wide files at `~/work/`, each post's files in `~/work/post-<n>/`). Never write inside `~/ob` or `~/previews`: files there count as uncommitted changes, and the session's end-of-run check then asks you to commit and push them. If you're ever asked to commit or push, don't: these stages never commit.
- **Supabase: only through the Supabase connector** (`execute_sql`). Project `memora-outreach` (id `dtyiuknezuzqohdxicbg`), the isolated outreach project, never memora-web's (the connector can see both; never touch the other one). The session's shell has no route to `*.supabase.co` or the render worker's `*.workers.dev` URL, and doesn't need one.
- **GitHub: git only, through the session's GitHub proxy**, for the two attached repositories.

Rendering does not happen in this session: Stage 4 queues it to `memora-render-worker` (a Cloudflare Worker) through a database row and polls for the result.

The reels run's stage 0 has already checked the project is awake.

## Hard rules

- **Format must be exactly `single_image`, `slideshow`, or `reel`** on the `outreach_drafts` insert — an actual `CHECK` constraint on the real table, underscore not hyphen. `feature` is also `NOT NULL`; for slideshows without a natural feature tie-in, `pipeline/publish.py` defaults it to the sentinel `"general"` (see that script's comment) — don't leave it blank.
- **Never mention or imply a user count or scale number** in any post, in any form. Memora is pre-launch — content should read as authentic and early, never as an established brand.
- **No countdown/urgency elements, no fabricated testimonials or stats.** The audience skews to minors; see `claude-knowledge/outreach-bot-brief.md` for the full compliance rationale.
- **Slideshows only draw topics from `topics.json`.** Stage 2 does not get to invent a topic — the allowlist exists specifically to keep curriculum content out of territory where boards (IB/AP/GCSE/HSC/...) disagree.
- **Single-image cards only use the 9 layouts under `post-templates/single-image-card/layouts/`**, assigned by `pipeline/assign.py` — never let Stage 2 invent a new layout or bypass the rotation.
- **Posting nothing beats posting something wrong.** If a stage fails after the repair loop's 3 attempts, or something looks wrong that isn't covered below, stop and report rather than improvising or shipping anyway — same discipline as memora-growth.
- **A batch's failures are independent.** One post failing (render error, repair-loop exhaustion, verification failure) must not take down the rest of the batch. Mechanically: every subagent call in Stage 3 and Stage 8 is spun up fresh, per post, per stage — never one subagent handling more than one post's fact-check or verification in the same call. An error or bad tool call inside one post's subagent has no way to reach another post's, because they share no context at all. Run the posts in the batch one at a time in the orchestrator's own loop (not as parallel subagents) — Stage 1's duplicate-avoidance depends on each post seeing the ones already queued earlier in the same batch, which only works if they're assigned in order.
- **Content is about Memora's actual learning features, never about the platform's mechanics.** Every post has to be grounded in something a student actually does inside the product: Agent, Flashcards, Autopilot, Quizzes, adaptive decks/quizzes, or Mora (the `FEATURES` list in `pipeline/assign.py`), or a `topics.json` slideshow topic. Sign-up flow, the dashboard, billing/credits, account settings, curriculum-picker mechanics, or the tech stack are not post topics — those describe how the platform works, not what a student learns, and they read as SaaS marketing rather than the peer-to-peer voice `claude-knowledge/brand-voice.md` calls for.
- **Content is written for free-tier users, not as an upgrade pitch.** Don't reference credit amounts, monthly Agent-use caps, or any capability gated to Plus/Pro (see the pricing table in `claude-knowledge/memora-overview.md`) as if it's generally available, and don't frame a post around upgrading. Every feature mentioned is one a free-tier student can already use — write for the person on the free plan, not the one being sold a plan. Don't mention "limits" on the free tier at all, even neutrally or in passing — no "before you run out of credits," no "free plan has a cap," nothing that frames the free tier as restricted.
- **Exactly 5 hashtags per post, every time: 4 tied to the post's content/audience (a mix, not four of the same flavor -- e.g. one subject-specific, one study-culture, one broader-audience tag) plus exactly one literal `#memora`.** Never more, never fewer -- 5 is Instagram's own hard cap as of its December 2025 policy change, not just a style choice (Meta's own stated reasoning: a few specific tags outperform a long generic list; hashtags help search/discoverability, not algorithmic reach). Favor moderately specific, real-search-volume tags over hyper-niche invented ones -- specific enough that it's obvious what the post is about, common enough that people actually browse or search it (`#equilibrium` over an invented `#lechatelierprinciple`; `#apbio` over `#apbiologystudent2026`). `#memora` is non-negotiable on every post.

## Steps

Run once per post, one post at a time: posts 1–3 are single images (`--format single_image`), posts 4–5 slideshows (`--format slideshow`).

### Stage 0 — Load inputs

- `topics.json` (the allowlist).
- Recent history, plus every slideshow topic ever used -- two queries. Each returns **one JSON value** (`{"rows": [...], "check": "..."}`):
  ```sql
  select json_build_object(
    'rows', coalesce(json_agg(t order by t.created_at desc, t.id), '[]'::json),
    'check', md5(coalesce(string_agg(translate(coalesce(t.headline, '') || chr(31) || coalesce(t.caption, ''),
      chr(160) || chr(8239) || chr(8199) || chr(65039) || chr(65038) || chr(8205) || chr(8203), '   '), chr(30) order by t.created_at desc, t.id), ''))
  ) as history
  from (
    select id, format, feature, topic, archetype, layout, headline, caption, status, created_at
    from outreach_drafts
    order by created_at desc
    limit 20
  ) t;
  ```
  ```sql
  select json_build_object(
    'rows', coalesce(json_agg(t), '[]'::json),
    'check', md5(coalesce(string_agg(t.topic, ',' order by t.topic collate "C"), ''))
  ) as topic_usage
  from (
    select topic, max(created_at) as last_used
    from outreach_drafts
    where topic is not null
    group by topic
  ) t;
  ```
  Save the first value as `~/work/history_raw.json` and the second as `~/work/topic_usage.json` with the file tool, **exactly as returned**: every row, every caption in full, nothing shortened, summarised or retyped (the duplicate checks compare full captions). Then:
  ```bash
  python3 pipeline/history.py ~/work/history_raw.json --topic-usage ~/work/topic_usage.json > ~/work/history_shaped.json
  ```
  `history.py` recomputes `check` and stops with an error if a headline, caption or topic was changed while copying. If it does, save the query result again, exactly; don't work around it.
  Don't skip the second query. The 20-row window only remembers the last handful of slideshows, so without `--topic-usage` Stage 1 starts re-picking topics after about eight decks no matter how long `topics.json` is. Re-run both queries and this reload before assigning each subsequent post in the batch, not just once at the start — otherwise post 2 can't see post 1's freshly-queued row and the duplicate-avoidance in Stage 1 loses its teeth partway through a multi-post batch.
- `claude-knowledge/brand-voice.md`, `claude-knowledge/memora-overview.md`, and `claude-knowledge/outreach-bot-brief.md` for voice and product facts.

### Stage 1 — Plan the batch (deterministic)

```bash
python3 pipeline/assign.py --format <single_image|slideshow> --topics topics.json --history ~/work/history_shaped.json
```

Gives you the assignment object (feature+layout, or topic+archetype) for this post. Do not override this pick — it's the cheapest and most reliable duplicate-avoidance layer specifically because it's deterministic.

### Stage 2 — Write the content (you, Claude)

Before writing anything, use the Read tool to look at a rendered example of the assignment's actual layout/format — not just its JSON shape. For single-image cards, `post-templates/single-image-card/output/<layout>/` already has at least one full-size rendered JPEG example per layout (view any one of them if there's more than one). For slideshows, `post-templates/slideshow/output/lechatelier-principle-contact-sheet.png` shows a full worked deck. `content-example.json` only gives you the field shape to fill in — it doesn't show the actual space budget, visual weight, or composition of what you're writing into, and copy that fits the schema can still read cramped, padded, or tonally mismatched once rendered. This is a look, not a redesign: the layout itself stays fixed by Stage 1's assignment and the template's own CSS — the image is only there to calibrate how much you write and how it should land, never to invent new markup, add fields, or bypass the schema.

Given the assignment, the voice docs, `~/work/history_shaped.json`'s `recent_by_feature` (or the relevant slice for the topic), and what you just saw rendered, write `~/work/post-<n>/content.json` matching the target layout/format's `content-example.json` shape. Don't repeat the angle of anything in the last ~10-15 posts for that feature/topic.

**autopilot-plan** shows one plausible student week, not real data: 1-2 exams (`exams`), exactly 7 `week` days with minutes
(0 = a rest day; mark the exam days with `exam` + `exam_color` matching that exam's chip, and exactly one `today`), 2-3
`session_items` (kind `flashcards` or `quiz`, a real topic for those exams, a short count like "8 due" / "5 new"), and a
`readiness` line whose numbers add up (`secure + practised + not_started` = the total in its label). Keep the topics real and
level-appropriate (they're fact-checked like any subject claim), and don't write the week as if it were a real user's results.

**adaptive-rebuild** shows one rebuild: the `results` dots (`correct` of `total`, 6-12 items), one `rebuild_note` sentence in the
app's own plain voice, and at most **4 change cards in total** across `retired`, `reworded` and `added` (each 0-2; at least one
retired or added). Retired items are ones answered right every time; reworded ones keep the same meaning, said more clearly; new
ones target exactly what the note says was missed. Use "deck"/"cards" or "quiz"/"questions" consistently with `eyebrow` and
`material_label`. Never say rebuilding is free (it costs credits); the cards and questions are subject claims and get fact-checked.

**comparison** is two full-width bands stacked one above the other: `old_title` / `old_items` (the old way) on top, `new_title` / `new_items` (with Memora) below. 2-4 items per band, ideally the same number in both, each short enough to sit on one line (about 45 characters or fewer). Every `new_items` line is a product claim and gets checked against `memora-overview.md` like any other.

**stat-hero's `stat_unit` has a hard 3-line cap.** Unlike the headline, it has no auto-shrink at render time -- if it comes out past 3 lines the Worker throws and the render fails outright, not a style nit. Keep it well under 40 characters if you can; actual wrapping depends on word shapes as much as raw character count (a few short common words wrap far more forgivingly than one long compound one), so when in doubt, write it shorter than you think you need to.

**Slideshows' closing (`type: "closer"`) slide must be freshly written every time, tied to the specific topic just covered -- never reuse `content-example.json`'s closer text as-is.** Its `heading` and `text` should read like the last beat of *this* topic's story (a callback to what the deck just covered, a one-line takeaway, a reason it mattered) -- if the exact same words would fit unedited onto a completely different topic's deck, rewrite them. `cta` can stay a simple "Link in bio"; it's the `heading`/`text` that need to change post to post.

**Two slides decide whether a deck gets swiped and saved**, and `pipeline/deck_check.py` holds every deck to both:
- **Slide 2 is a second cover.** Instagram shows it on its own to people who scrolled past the cover, so its heading has to
  hook someone who never saw slide 1: the surprising part, or the question, in three words or more ("Push an equilibrium and
  it pushes back"). "The idea", "The puzzle" and "What it means" only label the slide.
- **The slide before the closer is the recap**, the one people save: a `list` slide marked `"recap": true`, with 3-5 short
  lines that hold the whole deck, under a heading that names what they sum up ("Le Chatelier on one slide"). It has to make
  sense by itself, and it adds no new facts.

So a deck is the cover, 3-6 content slides, the recap and the closer: 10 slides at most. Once it's written, run
`python3 pipeline/deck_check.py ~/work/post-<n>/content.json` and fix what it names before Stage 3 (Stage 4 refuses a deck
that fails).

**Keep a number and its unit together** with a non-breaking space (U+00A0) in every on-image field, typed in `content.json` as the JSON escape `\u00a0`: `"2\u00a0kg"`, `"9.8\u00a0m/s²"`, `"25\u00a0min"`. A plain space lets the line break between them, which costs a repair render, and a raw non-breaking space is invisible, so it tends to get lost when text is retyped.

**Don't make claims about what exam boards, syllabi or teachers say, call things or require** ("boards name these forces differently", "examiners want..."). They can't be sourced reliably and the fact-check will flag them. Teach the concept itself; if terminology genuinely varies, name both terms without attributing them to boards.

**Every post needs `caption` and `hashtags` written into `content.json`, regardless of layout or format.** `pipeline/publish.py` only pulls these from `content.json` -- it has no other source -- so skipping them means the draft queues with an empty caption and no tags while Stage 4/5 still report success, and there's no fixing it after the fact (no UPDATE allowed). Every layout's `content-example.json` now includes a real caption/hashtags example to work from. Captions also carry more weight now that hashtags are capped at 5 (see Hard rules) -- write them longer than a one-line teaser, 2-4 short paragraphs is normal, matching the length of those examples -- and use emoji naturally where an actual study-account caption would (a couple per caption is plenty, not one after every sentence).

**The caption is what goes on Instagram, word for word**, followed by a blank line and the 5 hashtags, and it can't be
changed once the draft is queued. Three things matter besides the voice:
- **The first line is at most 125 characters.** The feed cuts a caption there, so that line has to stand on its own.
- **What the post is about is named in the words**, once is enough: the name a student would type into search ("Le
  Chatelier's principle", "active recall", "flashcards"). Instagram search reads the caption; a hashtag alone doesn't count.
- **It never asks for an answer** ("tell us…", "comment…", "what do you think?"). Comments are off on every Instagram post,
  so "we're still early, tell us what you'd change" goes nowhere. A question to think about is fine.

So before Stage 3, write the caption alone (no hashtags) to `~/work/post-<n>/caption.txt` with the file tool and run
`python3 reels/plan/voice_lint.py caption ~/work/post-<n>/caption.txt --kind <image|carousel> --topic "<that name>"` (those three
rules, plus the habits that make text sound LLM-written; the reels' captions pass the same check). Rewrite the caption in
`content.json` until it passes: a different way of saying it, not a synonym. Three layout examples (`checklist`, `comparison`,
`quote-callout`) predate this check and would fail it, so don't copy their phrasing.

### Stage 3 — Verify the claims (Sonnet subagent)

For **every post**, slideshow or single-image, spin up a **fresh Agent tool call on Sonnet** (`model: "sonnet"`) — zero memory of Stage 2 — and hand it the content without "this is our content" framing. Tell it explicitly, as part of that framing, to split the check into two different tracks:

- **Claims about Memora itself** (what a feature does, how it behaves) -- verify these only against `claude-knowledge/memora-overview.md`, `claude-knowledge/outreach-bot-brief.md`, and the `FEATURES` list in `pipeline/assign.py`. Don't web-search "Memora" for this -- the site is small and pre-launch, so a search either turns up nothing or surfaces an unrelated same-named result, neither of which is a real check. If a product claim isn't backed by those docs, flag it as unverifiable rather than trying to confirm it externally.
- **Claims about the subject matter itself** (the actual academic fact being taught or referenced) -- these should get a real web search plus reasoning, the same as any factual claim about the world. This is the harder and more valuable half of the check, and it already works well -- keep doing it properly.

Ask it to find what's wrong and say what it actually checked, not just return a bare verdict. This is a tool call inside this same run, not a separate scheduled task. Confirmed working 2026-09-04.

One fresh subagent per post — never reuse one across posts, and never hand a single subagent more than one post's content (see the batch-independence hard rule above).

Anything below confident goes into a `notes` string, carried through to Stage 8.

### Stage 4 — Render and upload (queued)

Rendering runs entirely inside `memora-render-worker` now, not in this container — insert one row per post and let its trigger hand the work off. Build the SQL the same way Stage 8 does, via `pipeline/publish.py` -- never hand-assemble this insert's jsonb literal yourself. A caption or headline with an apostrophe (`you're`, `isn't`) or a quote breaks a hand-written single-quoted string in exactly the way `sql_string()`/`sql_jsonb()` already handle correctly, and there's no reason to re-solve that problem inline for every post:

```bash
python3 pipeline/publish.py render-request-sql --kind <single_image|slideshow> --layout <layout, single_image only, else omit> --content ~/work/post-<n>/content.json > ~/work/post-<n>/render.sql
```

It writes plain SQL (not JSON) to `render.sql`. `Read` that file and pass its contents to `execute_sql` **exactly as written**: don't decode, reformat, shorten or retype any of it. The statement carries an md5 check for every value, so it returns the new row's `id` only if everything arrived unchanged. **No row back means nothing was inserted** because something in the SQL changed on the way: re-read `render.sql` and run it again exactly, once; if it still returns nothing, this post fails (report it).

The insert fires a Database trigger that calls the Worker over `pg_net`, async — Postgres doesn't wait for its HTTP response, so this row's own `status` column is the real source of truth, not the trigger firing. The Worker renders, uploads the finished JPEG(s) straight to Supabase Storage, and writes the result back onto this same row itself: `status`, `public_urls`, and `sizes` (each image's byte count, index-matched to `public_urls` — needed by Stage 8). This absorbs what used to be two separate stages — a local render, then a whole chunked-upload stage through a subagent — into one queued operation, because the Worker does both atomically and uploads with its own credentials.

Poll for completion:

```sql
select status, public_urls, sizes, error from render_requests where id = '<id>';
```

Loop with a short pause between checks (this container has no scheduler of its own) until `status` is `done` or `failed`. A freshly-redeployed Worker can take a few minutes for `pg_net` to establish its first connection to it — if the very first render of a run seems slow, that's DNS propagation on the Worker's side, not a broken poll. `status = 'failed'` means `error` explains what went wrong on the row — that's Stage 6's repair loop, not a run-ending failure.

### Stage 5 — Look at it (you, Claude, vision)

Required for every post, both formats. The rendered image only exists in Supabase Storage, which the session's shell can't reach, so `memora-render-worker` also pushes a copy of each render to the private `memora-outreach-render-previews` repository at `preview/<render_requests id>/<n>.jpg` (see that repo's `src/index.js`, `pushPreview`). The routine attaches that repository, so:

1. Once `render_requests.status` is `done`, update the clone:
   ```bash
   git -C ~/previews fetch --quiet origin main && git -C ~/previews checkout --quiet --detach FETCH_HEAD
   ls ~/previews/preview/<render_requests id>/
   ```
   (The routine may leave the clone on a `claude/` work branch with no upstream, so always name `origin main` like this; a bare `git pull` fails.) The worker pushes the preview just after it marks the row done; if the folder isn't there yet, `sleep 10` and fetch again (up to 6 times).
2. `Read` each `~/previews/preview/<render_requests id>/<n>.jpg` in order (`1` for a single-image card, `1..slide_count` for a slideshow; walk every slide). Check for orphaned words, cramped or empty composition, text that collides or overflows, and, for a slideshow, whether the cover earns a swipe, whether slide 2 would stop someone who never saw the cover, whether the recap makes sense on its own, and whether the deck reads as a coherent sequence. Output: pass, or a specific list of fixes.
3. Once it passes, write the post's **alt text** into `content.json`, while you're looking at the images: `"alt_text"`, a list with
   one text per image in posting order (one for a single-image card; every slide of a deck, the closer too). Instagram reads it
   out to people who can't see the image, so it gives them what everyone else gets: what the picture shows, then the words on it.
   - For example: `A see-saw tipped to the left, four dots on one side and two on the other. "Push an equilibrium and it pushes back. Add more of one side and the reaction runs the other way."`
   - Say maths and symbols as words ("K c", "x squared", "about 5 kilometres"). Don't start with "Image of" or a slide
     number, skip the logo and the footer, and add nothing that isn't on the image.
   - One or two sentences plus the words is normal; 1,000 characters is Instagram's limit for one image.

   Stage 8 refuses a draft without it. The render doesn't use it, so adding it needs no new render.

If the preview never arrives or can't be fetched, that's still a Stage 5 failure: don't queue a post you couldn't look at. The worker's preview push is best-effort, so report it and let Stage 6 or the stop-and-report path handle it.

### Stage 6 — Repair loop

If Stage 4 or 5 failed, edit `~/work/post-<n>/content.json` and re-run 4-5. **Cap at 3 attempts.** Each retry is a **new** `render_requests` row, not an update to the old one — the trigger only fires on `INSERT`, so there's no "re-render the same row" path, and it keeps the table's own history honest about how many attempts a post actually took. On exhaustion, stop and report this post as failed — do not ship a broken render, do not keep looping, and do not let it block the rest of the batch.

### Stage 7 — Duplicate backstop (deterministic)

```bash
python3 pipeline/checks.py ~/work/post-<n>/content.json ~/work/history_shaped.json [--layout <layout>]
```

Pass `--layout` for single_image posts (the same value Stage 4's `render_requests` row uses; omit for slideshows). `flow-outline`, `autopilot-plan` and `adaptive-rebuild` get a higher similarity bar (0.8 vs. the default 0.6) -- each only ever describes one feature, so its headline/subhead necessarily converge on similar phrasing post to post even when the outline_items are completely different. Every other layout keeps the default 0.6.

**Flags, never blocks.** If `flagged` is true, carry its `note` into Stage 8's `notes` column rather than discarding the post.

### Stage 8 — Verify, then queue the draft

The old chunked-upload path is gone, and so is the specific corruption risk it existed to catch — `memora-render-worker` uploads directly to Storage with its own credentials, no chunking, no relay. What's still worth a cheap check before trusting Stage 4's `status = 'done'`: spin up a **fresh Sonnet subagent** per post (a numbers comparison, not a judgment call — kept as its own subagent for the "don't trust your own report" independence Stage 3 already relies on), and for every image have it run:

```sql
select (metadata->>'size')::int as stored_bytes
from storage.objects
where bucket_id = 'outreach-assets' and name = '<path, derived from the matching public_url>';
```

Compare `stored_bytes` against the matching entry in that row's own `sizes` array (index-matched to `public_urls` — the Worker measured this itself right before uploading). **They must match exactly.** A mismatch means the object is truncated or corrupted even though the Worker's own upload call reported success — treat it as a failed upload for this post and do not continue to the insert below. This is the "posting nothing beats posting something wrong" rule, applied to the one failure mode that can slip past a successful-looking upload.

Once every image for this post is confirmed (this stage) and Stage 5 has already passed, have that same subagent run:

```bash
python3 pipeline/publish.py insert-sql \
  --format <format> --archetype <archetype> \
  [--feature <feature>] [--topic <topic slug>] [--layout <layout>] \
  --content ~/work/post-<n>/content.json \
  --asset-urls <public_url_1 from render_requests.public_urls> [<public_url_2> ...] \
  [--notes-file ~/work/post-<n>/notes.txt] \
  > ~/work/post-<n>/insert.sql
```
It prints no SQL while `alt_text` is missing or doesn't match the images: the subagent reports what it says, you fix
`content.json` (Stage 5, step 3), and it runs the command again.

Write the Stage 3 / Stage 7 flags (if any) to `notes.txt` with the file tool first and pass `--notes-file`; leave both out if there are none.

`Read` `insert.sql` and run it via `execute_sql` **exactly as written** (same rule as Stage 4: no decoding, reformatting or retyping). It returns `id, status, asset_urls` only if every value arrived unchanged; **no row back means nothing was inserted**, so re-read the file and run it once more exactly, and if it still returns nothing, report this post as failed. Then re-query the row by its returned `id` to confirm it exists with `status = 'pending'` and the expected `asset_urls`. That's the draft queued as `status='pending'`. Write its `id` (just the uuid, nothing else) to `~/work/post-<n>/draft_id.txt` with the file tool: the reels run records Armaan's verdict and posts the draft by that id. This stage is the end of the image post; the reels run's "Image posts" step delivers it to the chat.

One fresh subagent per post here too, same reasoning as Stage 3.

## Hard limits

These apply inside the image stages, on top of `reels/REELS-RUNBOOK.md`'s own hard limits.

- **Database:** only the SQL this RUNBOOK names: Stage 0's two `select`s, Stage 4's insert (exactly as `publish.py render-request-sql` prints it) and its status poll, Stage 8's `storage.objects` size check and insert (exactly as `publish.py insert-sql` prints it) and its read-back. Never hand-write an insert. No `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE` or other DDL, no RLS or policy changes, nothing on any other table, nothing on any other Supabase project. (The reels run's After review changes the drafts' status, with `publish.py verdict-sql`; nothing in these stages does.)
- **Vault:** never read it. Never print, echo or log a secret.
- **Repositories:** never edit, commit or push anything. Your only git commands are Stage 5's `fetch`/`checkout` in `~/previews`. If anything (including an end-of-run check) asks you to commit or push, decline.
- **Shell:** `ls`; `python3 pipeline/history.py|assign.py|deck_check.py|checks.py|publish.py` and `python3 reels/plan/voice_lint.py caption` with the arguments shown here (never `python3 -c` or any other script); `sleep`; `cd`, `mkdir`. Write every file with the file tools, under `~/work` only. No `curl`, `wget`, `ssh`, `chmod`, `sudo` or package installs.
- **Subagents:** one fresh subagent per post per stage (Stages 3 and 8), never one subagent for two posts.
- **Failures:** one bad post fails alone and the others carry on; a systemic failure (Supabase unreachable, every render failing, the worker not responding) stops the image posts and gets reported (the reels are unaffected).
- **Posting:** these stages only queue drafts. Posting is the reels run's After review, for the drafts Armaan approves.
