-- Applied by Armaan (December 2026) in the SQL editor of the memora-outreach project (dtyiuknezuzqohdxicbg).
-- Tested locally against reels/supabase/tests/stubs.sql (reels/supabase/tests/test_youtube_publish_sql.py).
--
-- Publishing approved Shorts (docs/superpowers/specs/2026-12-19-youtube-publish-helper-design.md). The bot uploads each
-- approved Short as PUBLIC, when it is due (since 2026-12-29, going_out.sql; before that as private), and it is kept on a list. /publish-shorts on Armaan's
-- Mac adds the related video and the thumbnail, and publishes a Short that YouTube itself held back as private.
--
-- Built like public.youtube_weekly_stats() and memora-improvement-bot's youtube_uploads(): SECURITY DEFINER, empty
-- search_path, the existing Vault-backed private.yt_access_token() / private.yt_get(), executable by service_role only.
-- No new OAuth client and no re-consent (the token already carries youtube.upload, checked 2026-12-19), and no secret
-- ever leaves the database: youtube_start_upload returns only the one-time upload URL for that one file.
--
--   public.youtube_publish_queue                        the waiting list
--   public.youtube_start_upload(meta, bytes, bot, run_date, post_no)
--                                                       starts a resumable upload (always public, the audience fixed
--                                                       here, never taken from the caller); returns the upload URL.
--                                                       Refuses a post already on the list, so a re-run can't upload twice.
--   public.youtube_queue_add(...)                       puts an uploaded Short on the list (idempotent on video id)
--   public.youtube_video_state(ids)                     upload / processing / rejection / claim / privacy per video
--   public.youtube_latest_public_short(exclude_video)   the channel's newest public Short (<= 3 min), not that video
--   public.youtube_series_previous(prev_topic_slug)     the video id of a series' previous part, or null
--   public.youtube_queue_mark(video_id, status, note)   waiting / public / stuck

-- ── the waiting list ────────────────────────────────────────────────────────────────────────────────────────────────
create table if not exists public.youtube_publish_queue (
  id               bigint      generated always as identity primary key,
  video_id         text        not null unique check (video_id ~ '^[A-Za-z0-9_-]{11}$'),
  bot              text        not null check (bot in ('outreach', 'teaching')),
  run_date         date        not null,                     -- IST date of the run that made it
  post_no          int         not null check (post_no >= 1),
  slug             text        not null,
  topic_slug       text,                                     -- teaching: topics.json slug (series lookups)
  title            text        not null,                     -- the YouTube title it was uploaded with
  related_video_id text        check (related_video_id ~ '^[A-Za-z0-9_-]{11}$'),   -- set only for a series part
  status           text        not null default 'waiting' check (status in ('waiting', 'public', 'stuck')),
  note             text,                                     -- why it's stuck, or what the helper saw
  queued_at        timestamptz not null default now(),
  published_at     timestamptz,
  unique (bot, run_date, post_no)
);
alter table public.youtube_publish_queue enable row level security;   -- no policies: service_role and postgres only
revoke all on table public.youtube_publish_queue from public, anon, authenticated;
grant all on table public.youtube_publish_queue to service_role;

-- ── start an upload ─────────────────────────────────────────────────────────────────────────────────────────────────
create or replace function public.youtube_start_upload(meta jsonb, bytes bigint, bot text, run_date date, post_no int)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_title text := btrim(coalesce(meta->>'title', ''));
  v_desc  text := coalesce(meta->>'description', '');
  v_tags  text[];
  v_tags_len int;
  v_existing text;
  v_body jsonb;
  r extensions.http_response;
  v_loc text;
  v_msg text;
begin
  if bot is null or bot not in ('outreach', 'teaching') then
    raise exception 'youtube_start_upload: bot must be outreach or teaching';
  end if;
  if run_date is null or post_no is null or post_no < 1 then
    raise exception 'youtube_start_upload: run_date and post_no (>= 1) are required';
  end if;
  if bytes is null or bytes < 1 or bytes > 10737418240 then
    raise exception 'youtube_start_upload: bytes must be the file size (1 byte to 10 GiB)';
  end if;
  if char_length(v_title) = 0 or char_length(v_title) > 100 then
    raise exception 'youtube_start_upload: title must be 1-100 characters (it is %)', char_length(v_title);
  end if;
  if octet_length(v_desc) > 5000 then
    raise exception 'youtube_start_upload: description is % bytes, YouTube allows 5000', octet_length(v_desc);
  end if;
  if v_title ~ '[<>]' then raise exception 'youtube_start_upload: title has < or >, which YouTube refuses'; end if;
  if v_desc ~ '[<>]' then raise exception 'youtube_start_upload: description has < or >, which YouTube refuses'; end if;

  -- tags: a comma-separated string or an array; trimmed, empties dropped
  if jsonb_typeof(meta->'tags') = 'array' then
    select coalesce(array_agg(btrim(t)) filter (where btrim(t) <> ''), '{}') into v_tags
      from jsonb_array_elements_text(meta->'tags') t;
  else
    select coalesce(array_agg(btrim(t)) filter (where btrim(t) <> ''), '{}') into v_tags
      from unnest(string_to_array(coalesce(meta->>'tags', ''), ',')) t;
  end if;
  -- YouTube counts a tag with a space as quoted (+2) and the commas between tags
  select coalesce(sum(char_length(t) + case when t ~ ' ' then 2 else 0 end), 0) + greatest(cardinality(v_tags) - 1, 0)
    into v_tags_len from unnest(v_tags) t;
  if v_tags_len > 500 then
    raise exception 'youtube_start_upload: tags come to % characters as YouTube counts them, the limit is 500', v_tags_len;
  end if;

  select q.video_id into v_existing from public.youtube_publish_queue q
   where q.bot = youtube_start_upload.bot and q.run_date = youtube_start_upload.run_date
     and q.post_no = youtube_start_upload.post_no;
  if v_existing is not null then
    raise exception 'youtube_start_upload: already uploaded: % (% post % of %)', v_existing, bot, post_no, run_date;
  end if;

  -- the audience and privacy are fixed here (Armaan, 2026-12-19): public at once since 2026-12-29, not made for kids,
  -- no age restriction (no contentRating); and the runbooks' standing AI label, "altered or synthetic content" = yes
  -- (the voice is AI)
  v_body := jsonb_build_object(
    'snippet', jsonb_build_object('title', v_title, 'description', v_desc, 'tags', to_jsonb(v_tags),
                                  'categoryId', '27', 'defaultLanguage', 'en', 'defaultAudioLanguage', 'en'),
    'status', jsonb_build_object('privacyStatus', 'public', 'selfDeclaredMadeForKids', false,
                                 'containsSyntheticMedia', true));

  r := extensions.http((
    'POST',
    'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',
    array[extensions.http_header('Authorization', 'Bearer ' || private.yt_access_token()),
          extensions.http_header('X-Upload-Content-Length', bytes::text),
          extensions.http_header('X-Upload-Content-Type', 'video/mp4')],
    'application/json; charset=UTF-8',
    v_body::text)::extensions.http_request);

  if r.status <> 200 then
    begin
      v_msg := (r.content::jsonb)#>>'{error,message}';
    exception when others then
      v_msg := left(coalesce(r.content, ''), 200);
    end;
    raise exception 'youtube_start_upload: YouTube answered HTTP % %', r.status, coalesce(v_msg, '');
  end if;
  select h.value into v_loc from unnest(r.headers) h where lower(h.field) = 'location' limit 1;
  if v_loc is null or v_loc !~ '^https://www\.googleapis\.com/upload/youtube/v3/videos\?' then
    raise exception 'youtube_start_upload: YouTube returned no upload URL';
  end if;
  return v_loc;
end $$;

-- ── the waiting list: add and mark ──────────────────────────────────────────────────────────────────────────────────
create or replace function public.youtube_queue_add(video_id text, bot text, run_date date, post_no int, slug text,
                                                    topic_slug text, title text, related_video_id text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare v_row public.youtube_publish_queue;
begin
  if video_id is null or video_id !~ '^[A-Za-z0-9_-]{11}$' then
    raise exception 'youtube_queue_add: not a video id: %', video_id;
  end if;
  if related_video_id is not null and related_video_id !~ '^[A-Za-z0-9_-]{11}$' then
    raise exception 'youtube_queue_add: related is not a video id: %', related_video_id;
  end if;
  insert into public.youtube_publish_queue as q (video_id, bot, run_date, post_no, slug, topic_slug, title, related_video_id)
  values (youtube_queue_add.video_id, youtube_queue_add.bot, youtube_queue_add.run_date, youtube_queue_add.post_no,
          youtube_queue_add.slug, youtube_queue_add.topic_slug, youtube_queue_add.title,
          youtube_queue_add.related_video_id)
  on conflict on constraint youtube_publish_queue_video_id_key do nothing;
  select * into v_row from public.youtube_publish_queue q where q.video_id = youtube_queue_add.video_id;
  return to_jsonb(v_row);
end $$;

create or replace function public.youtube_queue_mark(video_id text, status text, note text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare v_row public.youtube_publish_queue;
begin
  if status is null or status not in ('waiting', 'public', 'stuck') then
    raise exception 'youtube_queue_mark: status must be waiting, public or stuck';
  end if;
  update public.youtube_publish_queue q
     set status = youtube_queue_mark.status,
         note = youtube_queue_mark.note,
         published_at = case when youtube_queue_mark.status = 'public' then coalesce(q.published_at, now()) else q.published_at end
   where q.video_id = youtube_queue_mark.video_id
  returning * into v_row;
  if not found then
    raise exception 'youtube_queue_mark: % is not on the waiting list', video_id;
  end if;
  return to_jsonb(v_row);
end $$;

-- ── reads ───────────────────────────────────────────────────────────────────────────────────────────────────────────
create or replace function public.youtube_video_state(video_ids text[])
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare v jsonb; bad text;
begin
  if video_ids is null or cardinality(video_ids) = 0 or cardinality(video_ids) > 50 then
    raise exception 'youtube_video_state: 1-50 video ids';
  end if;
  -- ids only ever go into a URL: YouTube's id alphabet only
  select i into bad from unnest(video_ids) i where i is null or i !~ '^[A-Za-z0-9_-]{11}$' limit 1;
  if found then raise exception 'youtube_video_state: not a video id: %', bad; end if;
  v := private.yt_get('https://www.googleapis.com/youtube/v3/videos?part=snippet,status,processingDetails,contentDetails&id='
                      || array_to_string(video_ids, ','), private.yt_access_token());
  if v ? 'error' then raise exception 'youtube_video_state: YouTube answered %', v; end if;
  return (
    select jsonb_agg(coalesce(
             (select jsonb_build_object(
                       'video', it->>'id',
                       'title', it#>>'{snippet,title}',
                       'upload_status', it#>>'{status,uploadStatus}',
                       'failure_reason', it#>>'{status,failureReason}',
                       'rejection_reason', it#>>'{status,rejectionReason}',
                       'processing_status', it#>>'{processingDetails,processingStatus}',
                       'privacy', it#>>'{status,privacyStatus}',
                       'licensed', (it#>>'{contentDetails,licensedContent}')::boolean,
                       'made_for_kids', (it#>>'{status,madeForKids}')::boolean)
                from jsonb_array_elements(v->'items') it where it->>'id' = ids.id),
             jsonb_build_object('video', ids.id, 'missing', true)) order by ids.n)
      from unnest(video_ids) with ordinality as ids(id, n));
end $$;

-- seconds in an ISO 8601 duration (P1DT2H3M4S); null if it isn't one
create or replace function private.iso_seconds(d text)
returns int
language sql
immutable
set search_path = ''
as $$
  select case when d ~ '^P(\d+D)?(T(\d+H)?(\d+M)?(\d+S)?)?$' then
    coalesce(substring(d from '(\d+)D')::int, 0) * 86400 + coalesce(substring(d from '(\d+)H')::int, 0) * 3600
    + coalesce(substring(d from '(\d+)M')::int, 0) * 60 + coalesce(substring(d from '(\d+)S')::int, 0) end
$$;

create or replace function public.youtube_latest_public_short(exclude_video text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare u jsonb;
begin
  u := public.youtube_uploads(current_date - 60);
  if u ? 'error' then raise exception 'youtube_latest_public_short: %', u; end if;
  return (
    select jsonb_build_object('video', x->>'video', 'title', x->>'title', 'published', x->>'published')
      from jsonb_array_elements(u->'videos') x
     where x->>'privacy' = 'public'
       and x->>'video' is distinct from exclude_video
       and private.iso_seconds(x->>'duration') <= 180
     order by (x->>'published')::timestamptz desc
     limit 1);
end $$;

create or replace function public.youtube_series_previous(prev_topic_slug text)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare v_id text; v_title text; u jsonb;
begin
  if prev_topic_slug is null or btrim(prev_topic_slug) = '' then return null; end if;
  -- uploaded by a bot: it's on the list
  select q.video_id into v_id from public.youtube_publish_queue q
   where q.topic_slug = prev_topic_slug and q.status in ('waiting', 'public')
   order by q.queued_at desc limit 1;
  if v_id is not null then return v_id; end if;
  -- uploaded by hand: the YouTube title recorded with its verdict (platforms, if that column exists), matched exactly
  select to_jsonb(tp)#>>'{platforms,youtube,title}' into v_title from public.teaching_posts tp
   where tp.topic_slug = prev_topic_slug and tp.status = 'approved'
     and to_jsonb(tp)#>>'{platforms,youtube,title}' is not null
   order by tp.run_date desc limit 1;
  if v_title is null then return null; end if;
  u := public.youtube_uploads(current_date - 120);
  if u ? 'error' then raise exception 'youtube_series_previous: %', u; end if;
  select x->>'video' into v_id from jsonb_array_elements(u->'videos') x
   where x->>'title' = v_title order by (x->>'published')::timestamptz desc limit 1;
  return v_id;
end $$;

-- ── who may run them ────────────────────────────────────────────────────────────────────────────────────────────────
revoke all on function public.youtube_start_upload(jsonb, bigint, text, date, int) from public, anon, authenticated;
revoke all on function public.youtube_queue_add(text, text, date, int, text, text, text, text) from public, anon, authenticated;
revoke all on function public.youtube_queue_mark(text, text, text) from public, anon, authenticated;
revoke all on function public.youtube_video_state(text[]) from public, anon, authenticated;
revoke all on function public.youtube_latest_public_short(text) from public, anon, authenticated;
revoke all on function public.youtube_series_previous(text) from public, anon, authenticated;
revoke all on function private.iso_seconds(text) from public, anon, authenticated;
grant execute on function public.youtube_start_upload(jsonb, bigint, text, date, int) to service_role;
grant execute on function public.youtube_queue_add(text, text, date, int, text, text, text, text) to service_role;
grant execute on function public.youtube_queue_mark(text, text, text) to service_role;
grant execute on function public.youtube_video_state(text[]) to service_role;
grant execute on function public.youtube_latest_public_short(text) to service_role;
grant execute on function public.youtube_series_previous(text) to service_role;
