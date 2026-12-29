-- Applied by Armaan in the SQL editor of the memora-outreach project (dtyiuknezuzqohdxicbg), after youtube_publish.sql:
-- on 2026-12-22, and private.ig_photo_containers (alt text) again on 2026-12-24. Not applied yet: the outreach bot's carousels
-- (2026-12-one-bot.sql, the two functions that changed since). Tested locally against reels/supabase/tests/stubs.sql
-- (reels/supabase/tests/test_instagram_publish_sql.py).
--
-- Posting approved reels to Instagram, @get_memora (docs/superpowers/specs/2026-12-21-instagram-autopost-design.md).
-- The bot posts each approved image, carousel and reel right after the verdict; /publish-shorts on the Mac drips the YouTube
-- backlog. (The learning bot was retired in December 2026; its posts stay in the list.)
--
-- Same shape as youtube_publish.sql: SECURITY DEFINER, empty search_path, executable by service_role only. The token
-- (Vault: ig_access_token, a system-user token that never expires) is read and used only in here and never returned.
-- Every Graph call goes to https://graph.facebook.com/v27.0 with Authorization: Bearer.
-- Comments are on, as Instagram does by itself for a new post (Armaan, Dec 29; they were off from Dec 21).
--
-- The bot's machine only moves bytes: it uploads <staging>.mp4 (and <staging>.jpg, the cover) to the private ig-staging
-- bucket with the project's publishable (anon) key, then hands instagram_start 1-hour signed URLs. The Storage policies
-- at the end let that key insert, read (to sign) and delete only the two objects of an open reservation; nothing else,
-- and no listing. going_out.sql replaces ig_gate.slot_open and instagram_staging_leftovers: run it again after this file.
--
--   public.instagram_posts                               one row per Instagram post (new posts and the backlog)
--   public.instagram_reserve(bot, run_date, post_no, slug, caption, youtube_video_id, kind)
--                                                        -> staging name (uuid). Refuses unless the post is approved,
--                                                        or already posted / still processing
--   public.instagram_start(staging, video_url, cover_url) -> container id (checks the daily quota first)
--   public.instagram_start_photos(staging, image_urls)   -> container id of a carousel or a single image staged by the bot
--   public.instagram_status(staging)                     -> {status_code, status} of the container
--   public.instagram_publish(staging)                    -> {media_id, permalink}; only once the
--                                                        container is FINISHED.
--                                                        If an earlier try already went live (container PUBLISHED), it
--                                                        records that post instead of posting again
--   public.instagram_comments_on_all(seconds)            turns comments on on every post on the account (hand-made
--                                                        ones too) -> {turned_on, already_on, failed, error, finished};
--                                                        finished false: time ran out, run it again. Needs the token to
--                                                        carry instagram_manage_comments
--   public.instagram_mark_failed(staging, note)
--   public.instagram_backlog_fill()                      -> how many public Shorts were added to the backlog
--   public.instagram_backlog_next(n)                     -> the n oldest backlog posts still to go
--   public.instagram_staging_leftovers()                 -> ig-staging objects with no open reservation
--   public.instagram_reserve_draft(draft_id, run_date, post_no)
--                                                        -> staging name of an approved outreach image post (an
--                                                        outreach_drafts row: single_image -> image, slideshow -> carousel)
--   public.instagram_start_draft(staging)                -> container id, from the draft's own public JPEGs
--   ig_gate.slot_open(name)                              the Storage policies' check (the only thing anon can run)
--
-- Images carry alt text (2026-12-23; reels can't): a list of texts, one per image, that each bot stores with its post, in
-- outreach_drafts.content_json->'alt_text', outreach_reels.platforms->'instagram'->'carousel'->'alt_text', or
-- teaching_posts.platforms->'instagram'->'alt_text'->'carousel' / 'image'.
-- instagram_start_photos and instagram_start_draft pick it up from there (private.ig_photo_containers).
--
-- At most 12 Instagram posts per IST day, across both bots and the backlog (docs/superpowers/specs/
-- 2026-12-21-outreach-one-run-design.md). A reservation over the limit is recorded as 'dropped' and the reserve call
-- returns 'dropped' (the backlog: 'no room today', and the post stays waiting). A dropped post is never posted.

-- ── the post list ───────────────────────────────────────────────────────────────────────────────────────────────────
create table if not exists public.instagram_posts (
  id               bigint      generated always as identity primary key,
  bot              text        check (bot in ('outreach', 'teaching')),
  run_date         date,                                     -- IST date of the run that made it
  post_no          int         check (post_no >= 1),         -- outreach reel_no / teaching post_no
  slug             text,
  youtube_video_id text        unique check (youtube_video_id ~ '^[A-Za-z0-9_-]{11}$'),
  yt_title         text,                                     -- backlog: the YouTube title (for matching the file)
  yt_published_at  timestamptz,                              -- backlog: posted oldest first
  staging          text        unique check (staging ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
  caption          text,
  container_id     text,
  media_id         text,
  permalink        text,
  status           text        not null default 'waiting'
                               check (status in ('waiting', 'reserved', 'processing', 'published', 'failed', 'dropped')),
  note             text,
  reserved_at      timestamptz,
  published_at     timestamptz,
  created_at       timestamptz not null default now(),
  kind             text        not null default 'reel' check (kind in ('reel', 'carousel', 'image')),
  comments_off     boolean,                                  -- true: turned off (Dec 21 to 29); false: on again
  draft_id         uuid        unique,                       -- an outreach image post: its outreach_drafts row
  constraint instagram_posts_post_kind_key unique (bot, run_date, post_no, kind),
  -- a new post names its bot, date and number; only a backlog post may lack them, and then it has a video id
  check ((bot is not null and run_date is not null and post_no is not null) or youtube_video_id is not null)
);
-- 2026-12-21, second version: carousels and single images. On a database that has the first version, add the kind and
-- make a post's reel and its carousel separate rows.
alter table public.instagram_posts add column if not exists kind text not null default 'reel'
  check (kind in ('reel', 'carousel', 'image'));
alter table public.instagram_posts drop constraint if exists instagram_posts_bot_run_date_post_no_key;
-- third version: comments off.
alter table public.instagram_posts add column if not exists comments_off boolean;
-- fourth version: the daily limit and outreach image posts.
alter table public.instagram_posts add column if not exists draft_id uuid unique;
alter table public.instagram_posts drop constraint if exists instagram_posts_status_check;
alter table public.instagram_posts add constraint instagram_posts_status_check
  check (status in ('waiting', 'reserved', 'processing', 'published', 'failed', 'dropped'));
do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'instagram_posts_post_kind_key') then
    alter table public.instagram_posts add constraint instagram_posts_post_kind_key unique (bot, run_date, post_no, kind);
  end if;
end $$;
alter table public.instagram_posts enable row level security;   -- no policies: service_role and postgres only
revoke all on table public.instagram_posts from public, anon, authenticated;
grant all on table public.instagram_posts to service_role;

-- the account id, looked up once (GET /me returns {} for a system-user token; this edge is the documented way)
create table if not exists private.ig_account (id text primary key, username text not null, checked_at timestamptz
                                               not null default now());
alter table private.ig_account enable row level security;   -- no policies: only the functions below read it
revoke all on table private.ig_account from public, anon, authenticated;

-- ── private helpers ─────────────────────────────────────────────────────────────────────────────────────────────────
create or replace function private.ig_access_token()
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare t text;
begin
  select s.decrypted_secret into t from vault.decrypted_secrets s where s.name = 'ig_access_token';
  if t is null or t = '' then raise exception 'instagram: no ig_access_token in Vault'; end if;
  return t;
end $$;

-- a Graph API error as one line, never the token
create or replace function private.ig_error(r extensions.http_response)
returns text
language plpgsql
set search_path = ''
as $$
declare m text;
begin
  begin
    m := (r.content::jsonb)#>>'{error,message}';
  exception when others then
    m := null;
  end;
  return 'instagram: ' || r.status || ' ' || coalesce(m, left(coalesce(r.content, ''), 200));
end $$;

-- Every call to Instagram goes through here. The http extension gives up after 5 seconds by itself, and Instagram often
-- needs longer to take a slide or publish a post (2026-12-22), so each call gets 45. Set per call and only for this
-- transaction: as a function setting (SET http.timeout_msec) Postgres refuses it to anyone but a superuser.
create or replace function private.ig_http(req extensions.http_request)
returns extensions.http_response
language plpgsql
security definer
set search_path = ''
as $$
begin
  perform set_config('http.timeout_msec', '45000', true);
  return extensions.http(req);
end $$;

create or replace function private.ig_get(path text, tok text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare r extensions.http_response;
begin
  r := private.ig_http(('GET', 'https://graph.facebook.com/v27.0/' || path,
                        array[extensions.http_header('Authorization', 'Bearer ' || tok)], null, null)::extensions.http_request);
  if r.status <> 200 then raise exception '%', private.ig_error(r); end if;
  return r.content::jsonb;
end $$;

create or replace function private.ig_post(path text, body jsonb, tok text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare r extensions.http_response;
begin
  r := private.ig_http(('POST', 'https://graph.facebook.com/v27.0/' || path,
                        array[extensions.http_header('Authorization', 'Bearer ' || tok)],
                        'application/json; charset=UTF-8', body::text)::extensions.http_request);
  if r.status <> 200 then raise exception '%', private.ig_error(r); end if;
  return r.content::jsonb;
end $$;

create or replace function private.ig_daily_limit()
returns int
language sql
immutable
set search_path = ''
as $$ select 12 $$;

-- Today's posts (IST): live or on their way, plus reservations under two hours old (an abandoned one stops counting).
create or replace function private.ig_used_today(exclude_id bigint default null)
returns int
language sql
stable
security definer
set search_path = ''
as $$
  select count(*)::int from public.instagram_posts p
   where (p.reserved_at at time zone 'Asia/Kolkata')::date = (now() at time zone 'Asia/Kolkata')::date
     and (p.status in ('published', 'processing')
          or (p.status = 'reserved' and p.reserved_at > now() - interval '2 hours'))
     and p.id is distinct from exclude_id
$$;

create or replace function private.ig_check_caption(cap text)
returns void
language plpgsql
set search_path = ''
as $$
declare v_tags int;
begin
  if cap is null or btrim(cap) = '' then raise exception 'instagram_reserve: the caption is empty'; end if;
  if char_length(cap) > 2200 then
    raise exception 'instagram_reserve: the caption is % characters, Instagram allows 2,200', char_length(cap);
  end if;
  select count(*) into v_tags from regexp_matches(cap, '#[[:alnum:]_]+', 'g');
  if v_tags > 30 then raise exception 'instagram_reserve: % hashtags, Instagram allows 30', v_tags; end if;
  if cap ~ '[<>]' then raise exception 'instagram_reserve: the caption has < or >'; end if;
end $$;

-- comments off, December 21 to 29, 2026: gone
drop function if exists public.instagram_comments_off_all();
drop function if exists private.ig_comments_off(text, text);

create or replace function private.ig_user_id(tok text)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare v_id text; v jsonb;
begin
  select a.id into v_id from private.ig_account a where a.username = 'get_memora';
  if v_id is not null then return v_id; end if;
  v := private.ig_get('me/assigned_instagram_accounts?fields=id,username', tok);
  select x->>'id' into v_id from jsonb_array_elements(coalesce(v->'data', '[]')) x where x->>'username' = 'get_memora';
  if v_id is null or v_id !~ '^[0-9]+$' then
    raise exception 'instagram: the token is not assigned to @get_memora';
  end if;
  insert into private.ig_account (id, username) values (v_id, 'get_memora') on conflict (id) do nothing;
  return v_id;
end $$;

create or replace function private.ig_row(staging text)
returns public.instagram_posts
language plpgsql
security definer
set search_path = ''
as $$
declare v public.instagram_posts;
begin
  select * into v from public.instagram_posts p where p.staging = ig_row.staging;
  if not found then raise exception 'instagram: % is not on the post list', staging; end if;
  return v;
end $$;

-- ── reserve ─────────────────────────────────────────────────────────────────────────────────────────────────────────
drop function if exists public.instagram_reserve(text, date, int, text, text, text);   -- the first version, without kind
create or replace function public.instagram_reserve(bot text, run_date date, post_no int, slug text, caption text,
                                                    youtube_video_id text default null, kind text default 'reel')
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_cap text := caption;
  v_status text;
  v_as text[];
  v_row public.instagram_posts;
  v_staging text := gen_random_uuid()::text;
begin
  -- one reservation at a time, so two runs can't both take the last slot of the day
  perform pg_advisory_xact_lock(hashtext('instagram_daily_limit'));
  perform private.ig_check_caption(v_cap);
  if youtube_video_id is not null and youtube_video_id !~ '^[A-Za-z0-9_-]{11}$' then
    raise exception 'instagram_reserve: not a video id: %', youtube_video_id;
  end if;
  if kind is null or kind not in ('reel', 'carousel', 'image') then
    raise exception 'instagram_reserve: kind must be reel, carousel or image';
  end if;

  if bot is null then
    -- the backlog: a public Short already on the list
    if youtube_video_id is null then raise exception 'instagram_reserve: a backlog post needs its video id'; end if;
    if kind <> 'reel' then raise exception 'instagram_reserve: the backlog is reels only'; end if;
    select * into v_row from public.instagram_posts p where p.youtube_video_id = instagram_reserve.youtube_video_id;
    if not found then
      raise exception 'instagram_reserve: % is not on the backlog list (run instagram_backlog_fill)', youtube_video_id;
    end if;
  else
    if bot not in ('outreach', 'teaching') then raise exception 'instagram_reserve: bot must be outreach or teaching'; end if;
    if run_date is null or post_no is null or post_no < 1 then
      raise exception 'instagram_reserve: run_date and post_no (>= 1) are required';
    end if;
    if bot = 'outreach' then
      if kind = 'image' then
        raise exception 'instagram_reserve: the outreach bot''s images are drafts; use instagram_reserve_draft';
      end if;
      -- a carousel is made from the reel itself, and is approved with it: the verdict then holds its caption
      select r.status, case when btrim(coalesce(r.platforms#>>'{instagram,carousel,caption}', '')) <> '' then array['carousel'] end
        into v_status, v_as from public.outreach_reels r
       where r.run_date = instagram_reserve.run_date and r.reel_no = instagram_reserve.post_no;
    else
      select t.status, t.posted_as into v_status, v_as from public.teaching_posts t
       where t.run_date = instagram_reserve.run_date and t.post_no = instagram_reserve.post_no;
    end if;
    if v_status is distinct from 'approved' then
      raise exception 'instagram_reserve: % post % of % is not approved (%)', bot, post_no, run_date,
        coalesce(v_status, 'no such post');
    end if;
    -- a carousel or an image only when the verdict approved the post in that form
    if kind <> 'reel' and not (kind = any(coalesce(v_as, '{}'))) then
      raise exception 'instagram_reserve: % post % of % is not approved as %', bot, post_no, run_date,
        case kind when 'image' then 'an image' else 'a ' || kind end;
    end if;
    select * into v_row from public.instagram_posts p
     where p.bot = instagram_reserve.bot and p.run_date = instagram_reserve.run_date
       and p.post_no = instagram_reserve.post_no and p.kind = instagram_reserve.kind;
  end if;

  if v_row.id is not null then
    if v_row.status = 'published' then
      raise exception 'instagram_reserve: already posted: %', coalesce(v_row.permalink, v_row.media_id, 'yes');
    end if;
    if v_row.status = 'processing' then
      raise exception 'instagram_reserve: an earlier try was still processing; check the profile '
                      '(instagram.com/get_memora) before anything else, and mark it failed only if it is not there';
    end if;
    if v_row.status = 'dropped' then raise exception 'instagram_reserve: dropped: over today''s limit'; end if;
  end if;

  if private.ig_used_today(v_row.id) >= private.ig_daily_limit() then
    if bot is null then return 'no room today'; end if;   -- the backlog waits for a later run
    if v_row.id is not null then
      update public.instagram_posts p
         set staging = null, caption = v_cap, status = 'dropped', reserved_at = now(), container_id = null,
             note = 'over today''s limit of ' || private.ig_daily_limit()
       where p.id = v_row.id;
    else
      insert into public.instagram_posts (bot, run_date, post_no, slug, caption, status, reserved_at, kind, note)
      values (bot, run_date, post_no, slug, v_cap, 'dropped', now(), kind,
              'over today''s limit of ' || private.ig_daily_limit());
    end if;
    return 'dropped';
  end if;

  if v_row.id is not null then
    update public.instagram_posts p
       set staging = v_staging, caption = v_cap, status = 'reserved', reserved_at = now(), container_id = null,
           note = null, slug = coalesce(instagram_reserve.slug, p.slug)
     where p.id = v_row.id;
  else
    insert into public.instagram_posts (bot, run_date, post_no, slug, youtube_video_id, staging, caption, status,
                                        reserved_at, kind)
    values (bot, run_date, post_no, slug,
            case when not exists (select 1 from public.instagram_posts q
                                   where q.youtube_video_id = instagram_reserve.youtube_video_id)
                 then youtube_video_id end,
            v_staging, v_cap, 'reserved', now(), kind);
  end if;
  return v_staging;
end $$;

create or replace function public.instagram_reserve_draft(draft_id uuid, run_date date, post_no int)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_format text;
  v_status text;
  v_text text;
  v_tags text[];
  v_kind text;
  v_cap text;
  v_row public.instagram_posts;
  v_staging text := gen_random_uuid()::text;
begin
  perform pg_advisory_xact_lock(hashtext('instagram_daily_limit'));
  if run_date is null or post_no is null or post_no < 1 then
    raise exception 'instagram_reserve_draft: run_date and post_no (>= 1) are required';
  end if;
  select d.format, d.status, d.caption, d.hashtags into v_format, v_status, v_text, v_tags
    from public.outreach_drafts d where d.id = instagram_reserve_draft.draft_id;
  if not found then raise exception 'instagram_reserve_draft: no such draft %', draft_id; end if;
  if v_format not in ('single_image', 'slideshow') then
    raise exception 'instagram_reserve_draft: a % draft is not an image post (reels use instagram_reserve)', v_format;
  end if;
  if v_status is distinct from 'approved' then
    raise exception 'instagram_reserve_draft: draft % is not approved (%)', draft_id, coalesce(v_status, 'no status');
  end if;
  if v_text is null or btrim(v_text) = '' then raise exception 'instagram_reserve_draft: the draft has no caption'; end if;
  v_kind := case v_format when 'single_image' then 'image' else 'carousel' end;
  v_cap := btrim(v_text) || E'\n\n' || array_to_string(coalesce(v_tags, '{}'), ' ');
  perform private.ig_check_caption(v_cap);

  select * into v_row from public.instagram_posts p where p.draft_id = instagram_reserve_draft.draft_id;
  if v_row.id is not null then
    if v_row.status = 'published' then
      raise exception 'instagram_reserve_draft: already posted: %', coalesce(v_row.permalink, v_row.media_id, 'yes');
    end if;
    if v_row.status = 'processing' then
      raise exception 'instagram_reserve_draft: an earlier try was still processing; check the profile '
                      '(instagram.com/get_memora) before anything else, and mark it failed only if it is not there';
    end if;
    if v_row.status = 'dropped' then raise exception 'instagram_reserve_draft: dropped: over today''s limit'; end if;
  end if;

  if private.ig_used_today(v_row.id) >= private.ig_daily_limit() then
    if v_row.id is not null then
      update public.instagram_posts p
         set staging = null, caption = v_cap, status = 'dropped', reserved_at = now(), container_id = null,
             note = 'over today''s limit of ' || private.ig_daily_limit()
       where p.id = v_row.id;
    else
      insert into public.instagram_posts (bot, run_date, post_no, kind, draft_id, caption, status, reserved_at, note)
      values ('outreach', run_date, post_no, v_kind, draft_id, v_cap, 'dropped', now(),
              'over today''s limit of ' || private.ig_daily_limit());
    end if;
    return 'dropped';
  end if;

  if v_row.id is not null then
    update public.instagram_posts p
       set staging = v_staging, caption = v_cap, status = 'reserved', reserved_at = now(), container_id = null, note = null
     where p.id = v_row.id;
  else
    insert into public.instagram_posts (bot, run_date, post_no, kind, draft_id, staging, caption, status, reserved_at)
    values ('outreach', run_date, post_no, v_kind, draft_id, v_staging, v_cap, 'reserved', now());
  end if;
  return v_staging;
end $$;

-- ── start: create the container ─────────────────────────────────────────────────────────────────────────────────────
create or replace function public.instagram_start(staging text, video_url text, cover_url text default null)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_row public.instagram_posts := private.ig_row(staging);
  v_prefix text := 'https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/sign/ig-staging/' || staging;
  tok text;
  v_ig text;
  v jsonb;
  v_body jsonb;
  v_id text;
begin
  if v_row.kind <> 'reel' then
    raise exception 'instagram_start: % is a %; use instagram_start_photos', staging, v_row.kind;
  end if;
  if v_row.status <> 'reserved' then
    raise exception 'instagram_start: % is %, not reserved', staging, v_row.status;
  end if;
  -- the files must be this reservation's own signed objects: Instagram fetches these URLs
  if video_url is null or left(video_url, char_length(v_prefix) + 11) <> v_prefix || '.mp4?token='
     or video_url ~ '\s' then
    raise exception 'instagram_start: video_url is not the signed URL of %.mp4 in ig-staging', staging;
  end if;
  if cover_url is not null and (left(cover_url, char_length(v_prefix) + 11) <> v_prefix || '.jpg?token='
                                or cover_url ~ '\s') then
    raise exception 'instagram_start: cover_url is not the signed URL of %.jpg in ig-staging', staging;
  end if;

  tok := private.ig_access_token();
  v_ig := private.ig_user_id(tok);
  v := private.ig_get(v_ig || '/content_publishing_limit?fields=quota_usage,config', tok);
  v := coalesce(v->'data'->0, v);
  if coalesce((v->>'quota_usage')::int, 0) >= coalesce((v#>>'{config,quota_total}')::int, 100) then
    raise exception 'instagram_start: the daily posting quota is used up (% of %)', v->>'quota_usage',
      coalesce(v#>>'{config,quota_total}', '100');
  end if;

  -- fixed here, never taken from the caller: a reel, on the grid, with Meta's AI info label (it can't be added later)
  v_body := jsonb_build_object('media_type', 'REELS', 'share_to_feed', true, 'is_ai_generated', true,
                               'caption', v_row.caption, 'video_url', video_url);
  if cover_url is not null then v_body := v_body || jsonb_build_object('cover_url', cover_url); end if;
  v := private.ig_post(v_ig || '/media', v_body, tok);
  v_id := v->>'id';
  if v_id is null or v_id !~ '^[0-9A-Za-z_]+$' then raise exception 'instagram_start: Instagram returned no container id'; end if;

  update public.instagram_posts p set status = 'processing', container_id = v_id where p.id = v_row.id;
  return v_id;
end $$;

-- ── start a single image or a carousel ──────────────────────────────────────────────────────────────
-- image_urls: the signed URLs of <staging>-01.jpg, -02.jpg, … in posting order (1 for an image, 2-10 for a carousel).
-- No AI label (Armaan, 2026-12-21): the slides are diagrams drawn by code, not generated imagery.
-- The containers of an image or a carousel (no AI label), after the daily quota check; sets the row processing.
create or replace function private.ig_photo_containers(v_row public.instagram_posts, urls text[], tok text)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare
  n int := cardinality(urls);
  i int;
  v_ig text := private.ig_user_id(tok);
  v jsonb;
  v_children text[] := '{}';
  v_id text;
  v_alt jsonb;     -- one text per image, in posting order; null: post without
  v_body jsonb;
  v_note text;
  r extensions.http_response;
begin
  v := private.ig_get(v_ig || '/content_publishing_limit?fields=quota_usage,config', tok);
  v := coalesce(v->'data'->0, v);
  if coalesce((v->>'quota_usage')::int, 0) >= coalesce((v#>>'{config,quota_total}')::int, 100) then
    raise exception 'instagram: the daily posting quota is used up (% of %)', v->>'quota_usage',
      coalesce(v#>>'{config,quota_total}', '100');
  end if;

  -- Alt text, from where each kind of post keeps its texts: the outreach draft's content, the verdict on the outreach reel
  -- the carousel is made from, or the learning bot's verdict. It is extra: text that doesn't fit the images, or that
  -- Instagram refuses, is left out and noted, and the post still goes up.
  if v_row.draft_id is not null then
    select d.content_json->'alt_text' into v_alt from public.outreach_drafts d where d.id = v_row.draft_id;
  elsif v_row.bot = 'outreach' then
    select o.platforms#>'{instagram,carousel,alt_text}' into v_alt from public.outreach_reels o
     where o.run_date = v_row.run_date and o.reel_no = v_row.post_no;
  else
    select t.platforms#>array['instagram', 'alt_text', v_row.kind] into v_alt from public.teaching_posts t
     where t.run_date = v_row.run_date and t.post_no = v_row.post_no;
  end if;
  v_alt := nullif(v_alt, 'null'::jsonb);
  if (case when v_alt is null then false
           when jsonb_typeof(v_alt) <> 'array' then true
           else jsonb_array_length(v_alt) <> n or exists (
             select 1 from jsonb_array_elements(v_alt) x where jsonb_typeof(x) <> 'string'
                or char_length(btrim(x#>>'{}', E' \t\r\n')) not between 1 and 1000) end) then
    v_note := 'posted without alt text: it needs one text of 1-1000 characters for each of the ' || n || ' image(s)';
    v_alt := null;
  end if;

  for i in 1..n loop
    v_body := jsonb_build_object('image_url', urls[i]) || case when v_row.kind = 'image'
      then jsonb_build_object('caption', v_row.caption) else jsonb_build_object('is_carousel_item', true) end;
    v := null;
    if v_alt is not null then
      r := private.ig_http(('POST', 'https://graph.facebook.com/v27.0/' || v_ig || '/media',
                            array[extensions.http_header('Authorization', 'Bearer ' || tok)],
                            'application/json; charset=UTF-8',
                            (v_body || jsonb_build_object('alt_text', btrim(v_alt->>(i - 1), E' \t\r\n')))::text
                           )::extensions.http_request);
      if r.status = 200 then
        v := r.content::jsonb;
      else
        v_note := left('posted without alt text: ' || private.ig_error(r), 500);
        v_alt := null;   -- nor for the slides after this one
      end if;
    end if;
    if v is null then v := private.ig_post(v_ig || '/media', v_body, tok); end if;
    if v->>'id' is null or (v->>'id') !~ '^[0-9A-Za-z_]+$' then
      raise exception 'instagram: Instagram returned no id for image %', i;
    end if;
    v_children := v_children || (v->>'id');
  end loop;
  if v_row.kind <> 'image' then
    v := private.ig_post(v_ig || '/media', jsonb_build_object('media_type', 'CAROUSEL',
                         'children', array_to_string(v_children, ','), 'caption', v_row.caption), tok);
  end if;
  v_id := v->>'id';
  if v_id is null or v_id !~ '^[0-9A-Za-z_]+$' then
    raise exception 'instagram: Instagram returned no container id';
  end if;
  update public.instagram_posts p set status = 'processing', container_id = v_id, note = coalesce(v_note, p.note)
   where p.id = v_row.id;
  return v_id;
end $$;

create or replace function public.instagram_start_photos(staging text, image_urls text[])
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_row public.instagram_posts := private.ig_row(staging);
  v_prefix text := 'https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/sign/ig-staging/' || staging;
  n int := coalesce(cardinality(image_urls), 0);
  i int;
  u text;
begin
  if v_row.kind = 'reel' then
    raise exception 'instagram_start_photos: % is a reel; use instagram_start', staging;
  end if;
  if v_row.draft_id is not null then
    raise exception 'instagram_start_photos: % is an outreach image post; use instagram_start_draft', staging;
  end if;
  if v_row.status <> 'reserved' then
    raise exception 'instagram_start_photos: % is %, not reserved', staging, v_row.status;
  end if;
  if (v_row.kind = 'image' and n <> 1) or (v_row.kind = 'carousel' and (n < 2 or n > 10)) then
    raise exception 'instagram_start_photos: an % takes % image_url(s), got %', v_row.kind,
      case v_row.kind when 'image' then '1' else '2-10' end, n;
  end if;
  for i in 1..n loop
    u := image_urls[i];
    if u is null or left(u, char_length(v_prefix) + 14) <> v_prefix || '-' || lpad(i::text, 2, '0') || '.jpg?token='
       or u ~ '\s' then
      raise exception 'instagram_start_photos: image_url % is not the signed URL of %-%.jpg in ig-staging', i, staging,
        lpad(i::text, 2, '0');
    end if;
  end loop;
  return private.ig_photo_containers(v_row, image_urls, private.ig_access_token());
end $$;

create or replace function public.instagram_start_draft(staging text)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_row public.instagram_posts := private.ig_row(staging);
  v_prefix text := 'https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/public/outreach-assets/';
  v_urls text[];
  n int;
  i int;
  u text;
begin
  if v_row.draft_id is null then
    raise exception 'instagram_start_draft: % is not an outreach image post', staging;
  end if;
  if v_row.status <> 'reserved' then
    raise exception 'instagram_start_draft: % is %, not reserved', staging, v_row.status;
  end if;
  select d.asset_urls into v_urls from public.outreach_drafts d where d.id = v_row.draft_id;
  n := coalesce(cardinality(v_urls), 0);
  if (v_row.kind = 'image' and n <> 1) or (v_row.kind = 'carousel' and (n < 2 or n > 10)) then
    raise exception 'instagram_start_draft: an % takes % image(s), the draft has %', v_row.kind,
      case v_row.kind when 'image' then '1' else '2-10' end, n;
  end if;
  for i in 1..n loop
    u := v_urls[i];
    if u is null or left(u, char_length(v_prefix)) <> v_prefix or u !~ '\.jpg$' or u ~ '[\s?#]' or u ~ '\.\.' then
      raise exception 'instagram_start_draft: image % of the draft is not a JPEG in outreach-assets', i;
    end if;
  end loop;
  return private.ig_photo_containers(v_row, v_urls, private.ig_access_token());
end $$;

-- ── status / publish / failed ───────────────────────────────────────────────────────────────────────────────────────
create or replace function public.instagram_status(staging text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare v_row public.instagram_posts := private.ig_row(staging); v jsonb;
begin
  if v_row.container_id is null then raise exception 'instagram_status: % has no container yet', staging; end if;
  v := private.ig_get(v_row.container_id || '?fields=status_code,status', private.ig_access_token());
  return jsonb_build_object('status_code', v->>'status_code', 'status', v->>'status');
end $$;

create or replace function public.instagram_publish(staging text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_row public.instagram_posts := private.ig_row(staging);
  tok text;
  v_ig text;
  v jsonb;
  v_media text;
  v_at timestamptz;
  v_link text;
  r extensions.http_response;
begin
  if v_row.status = 'published' then
    raise exception 'instagram_publish: already posted: %', coalesce(v_row.permalink, v_row.media_id);
  end if;
  if v_row.status <> 'processing' or v_row.container_id is null then
    raise exception 'instagram_publish: % is %, not processing', staging, v_row.status;
  end if;
  tok := private.ig_access_token();
  v := private.ig_get(v_row.container_id || '?fields=status_code', tok);
  v_ig := private.ig_user_id(tok);
  if v->>'status_code' = 'PUBLISHED' then
    -- An earlier try went live but its answer never came back. Don't post again: find the post and record it. It is the
    -- newest one since the reservation with this caption (white space aside) that no other row has.
    v := private.ig_get(v_ig || '/media?fields=id,caption,timestamp&limit=25', tok);
    select x->>'id', (x->>'timestamp')::timestamptz into v_media, v_at
      from jsonb_array_elements(coalesce(v->'data', '[]'::jsonb)) x
     where btrim(regexp_replace(x->>'caption', '\s+', ' ', 'g')) = btrim(regexp_replace(v_row.caption, '\s+', ' ', 'g'))
       and (x->>'timestamp')::timestamptz >= v_row.reserved_at
       and not exists (select 1 from public.instagram_posts p where p.media_id = x->>'id')
     order by (x->>'timestamp')::timestamptz desc limit 1;
    if v_media is null then
      raise exception 'instagram_publish: it is live, but no recent post has its caption; check the profile';
    end if;
  elsif v->>'status_code' = 'FINISHED' then
    v := private.ig_post(v_ig || '/media_publish', jsonb_build_object('creation_id', v_row.container_id), tok);
    v_media := v->>'id';
    if v_media is null then raise exception 'instagram_publish: Instagram returned no media id'; end if;
  else
    raise exception 'instagram_publish: the container is %, not FINISHED', coalesce(v->>'status_code', 'unknown');
  end if;

  -- it is live from here on: nothing below may raise, or the mark would roll back and the row stay processing
  update public.instagram_posts p set status = 'published', media_id = v_media, published_at = coalesce(v_at, now())
   where p.id = v_row.id;
  begin
    r := private.ig_http(('GET', 'https://graph.facebook.com/v27.0/' || v_media || '?fields=permalink',
                          array[extensions.http_header('Authorization', 'Bearer ' || tok)], null,
                          null)::extensions.http_request);
    if r.status = 200 then v_link := (r.content::jsonb)->>'permalink'; end if;
  exception when others then
    v_link := null;
  end;
  if v_link is not null then
    update public.instagram_posts p set permalink = v_link where p.id = v_row.id;
  end if;
  if v_row.draft_id is not null then
    begin
      update public.outreach_drafts d set status = 'posted', updated_at = now() where d.id = v_row.draft_id;
    exception when others then
      null;   -- it is live; the draft's status is only bookkeeping
    end;
  end if;
  return jsonb_build_object('media_id', v_media, 'permalink', v_link);
end $$;

create or replace function public.instagram_comments_on_all(seconds int default 40)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  tok text := private.ig_access_token();
  v_ig text := private.ig_user_id(tok);
  v_until timestamptz := clock_timestamp() + make_interval(secs => seconds);   -- the SQL editor gives up after about a minute
  v jsonb;
  r extensions.http_response;
  item jsonb;
  v_after text;
  v_why text;
  pages int := 0;
  n_on int := 0;
  n_already int := 0;
  n_failed int := 0;
  first_err text;
  v_finished boolean := true;
begin
  <<every_page>>
  loop
    v := private.ig_get(v_ig || '/media?fields=id,is_comment_enabled&limit=50'
                        || coalesce('&after=' || replace(replace(replace(v_after, '+', '%2B'), '/', '%2F'), '=', '%3D'),
                                    ''), tok);
    for item in select * from jsonb_array_elements(coalesce(v->'data', '[]'::jsonb)) loop
      v_why := null;
      if item->>'is_comment_enabled' = 'true' then
        n_already := n_already + 1;
      else
        if clock_timestamp() >= v_until then
          v_finished := false;
          exit every_page;
        end if;
        begin
          if item->>'id' !~ '^[0-9A-Za-z_]{1,64}$' then raise exception 'not a media id'; end if;
          r := private.ig_http(('POST', 'https://graph.facebook.com/v27.0/' || (item->>'id'),
                                array[extensions.http_header('Authorization', 'Bearer ' || tok)],
                                'application/json; charset=UTF-8', '{"comment_enabled": true}')::extensions.http_request);
          if r.status <> 200 then v_why := private.ig_error(r); end if;
        exception when others then
          v_why := 'no answer from Instagram';
        end;
        if v_why is null then n_on := n_on + 1; else n_failed := n_failed + 1; end if;
      end if;
      if v_why is null then
        update public.instagram_posts p set comments_off = false where p.media_id = item->>'id' and p.comments_off;
      else
        first_err := coalesce(first_err, item->>'id' || ': ' || v_why);
      end if;
    end loop;
    pages := pages + 1;
    v_after := v#>>'{paging,cursors,after}';
    exit when v#>>'{paging,next}' is null or v_after is null or v_after !~ '^[A-Za-z0-9_+/=-]+$'
      or length(v_after) > 1024 or pages >= 40;
  end loop;
  return jsonb_build_object('turned_on', n_on, 'already_on', n_already, 'failed', n_failed, 'error', first_err,
                            'finished', v_finished);
end $$;

create or replace function public.instagram_mark_failed(staging text, note text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare v_row public.instagram_posts := private.ig_row(staging);
begin
  if v_row.status = 'published' then
    raise exception 'instagram_mark_failed: % is already published', staging;
  end if;
  update public.instagram_posts p set status = 'failed', note = instagram_mark_failed.note
   where p.id = v_row.id returning * into v_row;
  return jsonb_build_object('staging', v_row.staging, 'status', v_row.status, 'note', v_row.note,
                            'bot', v_row.bot, 'run_date', v_row.run_date, 'post_no', v_row.post_no);
end $$;

-- ── the backlog ─────────────────────────────────────────────────────────────────────────────────────────────────────
-- Every public Short (<= 3 min) not yet on the list. Its post is found through the YouTube waiting list (bot uploads),
-- else by its exact YouTube title on an approved post. A post that already has a row (posted, failed or in progress)
-- only gets the video id recorded: it is never queued a second time, and a failure is never retried from here.
create or replace function public.instagram_backlog_fill()
returns int
language plpgsql
security definer
set search_path = ''
as $$
declare
  u jsonb;
  x jsonb;
  v_bot text; v_date date; v_no int; v_slug text; v_cap text;
  v_existing bigint;
  n int := 0;
begin
  u := public.youtube_uploads(current_date - 400);
  if u ? 'error' then raise exception 'instagram_backlog_fill: %', u; end if;
  for x in select e from jsonb_array_elements(coalesce(u->'videos', '[]')) e
            where e->>'privacy' = 'public' and private.iso_seconds(e->>'duration') <= 180
              and (e->>'video') ~ '^[A-Za-z0-9_-]{11}$'
              and not exists (select 1 from public.instagram_posts p where p.youtube_video_id = e->>'video')
  loop
    v_bot := null; v_date := null; v_no := null; v_slug := null; v_cap := null;
    select q.bot, q.run_date, q.post_no, q.slug into v_bot, v_date, v_no, v_slug
      from public.youtube_publish_queue q where q.video_id = x->>'video';
    if v_bot is null then
      select 'teaching', t.run_date, t.post_no, t.slug into v_bot, v_date, v_no, v_slug
        from public.teaching_posts t
       where t.status = 'approved' and t.platforms#>>'{youtube,title}' = x->>'title'
       order by t.run_date desc limit 1;
    end if;
    if v_bot is null then
      select 'outreach', r.run_date, r.reel_no, r.slug into v_bot, v_date, v_no, v_slug
        from public.outreach_reels r
       where r.status = 'approved' and r.platforms#>>'{youtube,title}' = x->>'title'
       order by r.run_date desc limit 1;
    end if;

    if v_bot is not null then
      select p.id into v_existing from public.instagram_posts p
       where p.bot = v_bot and p.run_date = v_date and p.post_no = v_no and p.kind = 'reel';
      if v_existing is not null then
        update public.instagram_posts p set youtube_video_id = x->>'video' where p.id = v_existing;
        v_existing := null;
        continue;
      end if;
      -- the stored Instagram caption, else the post's caption; then its hashtags without #shorts
      select case when nullif(btrim(coalesce(c.platforms#>>'{instagram,caption}', c.caption)), '') is not null then
             concat_ws(E'\n\n', coalesce(c.platforms#>>'{instagram,caption}', c.caption),
                       nullif(array_to_string(array(select h from unnest(c.tags) h where lower(h) <> '#shorts'), ' '), ''))
             end
        into v_cap
        from (select t.platforms, t.caption,
                     coalesce(array(select jsonb_array_elements_text(t.platforms#>'{instagram,hashtags}')), t.hashtags) tags
                from public.teaching_posts t where v_bot = 'teaching' and t.run_date = v_date and t.post_no = v_no
              union all
              select r.platforms, r.caption,
                     coalesce(array(select jsonb_array_elements_text(r.platforms#>'{instagram,hashtags}')), r.hashtags)
                from public.outreach_reels r where v_bot = 'outreach' and r.run_date = v_date and r.reel_no = v_no) c
       limit 1;
    end if;

    insert into public.instagram_posts (bot, run_date, post_no, slug, youtube_video_id, yt_title, yt_published_at,
                                        caption, status)
    values (v_bot, v_date, v_no, v_slug, x->>'video', x->>'title', (x->>'published')::timestamptz, v_cap, 'waiting');
    n := n + 1;
  end loop;
  return n;
end $$;

create or replace function public.instagram_backlog_next(n int)
returns jsonb
language sql
security definer
set search_path = ''
as $$
  select coalesce(jsonb_agg(jsonb_build_object('youtube_video_id', p.youtube_video_id, 'title', p.yt_title,
                                               'published', p.yt_published_at, 'bot', p.bot, 'slug', p.slug,
                                               'caption', p.caption) order by p.yt_published_at, p.id), '[]')
    from (select * from public.instagram_posts q
           where q.status in ('waiting', 'reserved') and q.yt_published_at is not null
           order by q.yt_published_at, q.id limit greatest(least(n, 10), 0)) p
$$;

-- ── Storage: what the publishable key may touch ─────────────────────────────────────────────────────────────────────
-- Its own schema, so anon needs no access to private. Open = <staging>.mp4 / .jpg (a reel and its cover) or
-- <staging>-01.jpg … -10.jpg (a single image or a carousel's slides) of a reserved or processing row
-- reserved less than 2 hours ago.
create schema if not exists ig_gate;
revoke all on schema ig_gate from public;
grant usage on schema ig_gate to anon, authenticated, service_role;

create or replace function ig_gate.slot_open(object_name text)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select object_name ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(\.(mp4|jpg)|-(0[1-9]|10)\.jpg)$'
     and exists (select 1 from public.instagram_posts p
                  where p.staging = left(object_name, 36)
                    and p.status in ('reserved', 'processing')
                    and p.reserved_at > now() - interval '2 hours')
$$;

create or replace function public.instagram_staging_leftovers()
returns jsonb
language sql
security definer
set search_path = ''
as $$
  select coalesce(jsonb_agg(o.name order by o.name), '[]') from storage.objects o
   where o.bucket_id = 'ig-staging' and not ig_gate.slot_open(o.name)
$$;

update storage.buckets set allowed_mime_types = array['video/mp4', 'image/jpeg'] where id = 'ig-staging';

drop policy if exists "ig-staging: upload to an open slot" on storage.objects;
drop policy if exists "ig-staging: read an open slot" on storage.objects;
drop policy if exists "ig-staging: delete an open slot" on storage.objects;
create policy "ig-staging: upload to an open slot" on storage.objects for insert to anon
  with check (bucket_id = 'ig-staging' and ig_gate.slot_open(name));
create policy "ig-staging: read an open slot" on storage.objects for select to anon
  using (bucket_id = 'ig-staging' and ig_gate.slot_open(name));
create policy "ig-staging: delete an open slot" on storage.objects for delete to anon
  using (bucket_id = 'ig-staging' and ig_gate.slot_open(name));

-- ── who may run them ────────────────────────────────────────────────────────────────────────────────────────────────
revoke all on function private.ig_access_token() from public, anon, authenticated;
revoke all on function private.ig_error(extensions.http_response) from public, anon, authenticated;
revoke all on function private.ig_http(extensions.http_request) from public, anon, authenticated;
revoke all on function private.ig_get(text, text) from public, anon, authenticated;
revoke all on function private.ig_post(text, jsonb, text) from public, anon, authenticated;
revoke all on function private.ig_user_id(text) from public, anon, authenticated;
revoke all on function private.ig_daily_limit() from public, anon, authenticated;
revoke all on function private.ig_used_today(bigint) from public, anon, authenticated;
revoke all on function private.ig_check_caption(text) from public, anon, authenticated;
revoke all on function private.ig_photo_containers(public.instagram_posts, text[], text) from public, anon, authenticated;
revoke all on function public.instagram_reserve_draft(uuid, date, int) from public, anon, authenticated;
revoke all on function public.instagram_start_draft(text) from public, anon, authenticated;
grant execute on function public.instagram_reserve_draft(uuid, date, int) to service_role;
grant execute on function public.instagram_start_draft(text) to service_role;
revoke all on function public.instagram_comments_on_all(int) from public, anon, authenticated;
grant execute on function public.instagram_comments_on_all(int) to service_role;
revoke all on function private.ig_row(text) from public, anon, authenticated;
revoke all on function public.instagram_reserve(text, date, int, text, text, text, text) from public, anon, authenticated;
revoke all on function public.instagram_start_photos(text, text[]) from public, anon, authenticated;
revoke all on function public.instagram_start(text, text, text) from public, anon, authenticated;
revoke all on function public.instagram_status(text) from public, anon, authenticated;
revoke all on function public.instagram_publish(text) from public, anon, authenticated;
revoke all on function public.instagram_mark_failed(text, text) from public, anon, authenticated;
revoke all on function public.instagram_backlog_fill() from public, anon, authenticated;
revoke all on function public.instagram_backlog_next(int) from public, anon, authenticated;
revoke all on function public.instagram_staging_leftovers() from public, anon, authenticated;
revoke all on function ig_gate.slot_open(text) from public;
grant execute on function public.instagram_reserve(text, date, int, text, text, text, text) to service_role;
grant execute on function public.instagram_start_photos(text, text[]) to service_role;
grant execute on function public.instagram_start(text, text, text) to service_role;
grant execute on function public.instagram_status(text) to service_role;
grant execute on function public.instagram_publish(text) to service_role;
grant execute on function public.instagram_mark_failed(text, text) to service_role;
grant execute on function public.instagram_backlog_fill() to service_role;
grant execute on function public.instagram_backlog_next(int) to service_role;
grant execute on function public.instagram_staging_leftovers() to service_role;
grant execute on function ig_gate.slot_open(text) to anon, authenticated, service_role;
