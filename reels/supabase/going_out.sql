-- For Armaan to run in the SQL editor of the memora-outreach project (dtyiuknezuzqohdxicbg), after youtube_publish.sql and
-- instagram_publish.sql (and again after either of them is ever run again). Running it twice is harmless.
-- Tested locally: reels/supabase/tests/test_going_out_sql.py.
--
-- Approved reels go out one every 4 hours 45 minutes, on Instagram and on YouTube at the same time, in the order they were put on the
-- list (Armaan, 29 December 2026: the story reels first, then the current ones, then the ones without a voice).
--
-- After the verdict the bot puts each reel's file in the private ig-staging bucket and its texts on public.reel_queue, and it
-- is done: the database sends each one when it is due, so no session has to stay open. A Short is uploaded at its time, already
-- public. YouTube's own scheduling isn't used: it keeps a video private until its time.
--
--   public.reel_queue                                    the list: one row per approved reel
--   public.reel_queue_add(run_date, post_no, slug, bytes, ig_caption, yt)
--                                                        -> staging name (uuid). Refuses what isn't approved, or bad texts
--   public.reel_queue_files(staging, video_url, cover_url)   the signed URLs of its files (they work for 7 days)
--   public.reel_queue_go(stagings)                       gives them their times, in that order -> [{post_no, slug, goes_out}]
--   public.reel_queue_drop(run_date, post_no)            takes one out, until it has started
--   public.reel_queue_list(days)                         what went out lately, what is waiting, and what went wrong
--   public.reel_queue_clean()                            finished reels whose files are still in the bucket
--   private.reel_due() / reel_instagram() / reel_youtube()   the timer's three jobs, every 2 minutes, each its own
--                                                        transaction. Every step can be done again: Instagram records a post
--                                                        that is already live, and YouTube says how much of an upload it has

-- ── Shorts are public from the start (this edits the two applied functions in place) ────────────────────────────────
do $do$
declare
  up text := pg_get_functiondef('public.youtube_start_upload(jsonb, bigint, text, date, int)'::regprocedure);
  mark text := pg_get_functiondef('public.youtube_queue_mark(text, text, text)'::regprocedure);
begin
  up := replace(up, $a$'privacyStatus', 'private'$a$, $a$'privacyStatus', 'public'$a$);
  up := replace(up, 'private until /publish-shorts', 'public at once since 2026-12-29');
  mark := replace(mark, 'then now() else', 'then coalesce(q.published_at, now()) else');
  if position($a$'privacyStatus', 'public'$a$ in up) = 0 or position('coalesce(q.published_at, now())' in mark) = 0 then
    raise exception 'the functions are not the ones expected: nothing changed';
  end if;
  execute up;
  execute mark;
end $do$;

-- ── the list ────────────────────────────────────────────────────────────────────────────────────────────────────────
create table if not exists public.reel_queue (
  id          bigint      generated always as identity primary key,
  run_date    date        not null,                          -- IST date of the run that made it
  post_no     int         not null check (post_no >= 1),
  slug        text        not null,
  staging     text        not null unique default gen_random_uuid()::text,   -- its files: <staging>.mp4 and .jpg
  bytes       bigint      not null check (bytes between 1 and 52428800),     -- the bucket takes 50 MB
  ig_caption  text        not null,
  yt          jsonb       not null,                          -- title, description, tags
  video_url   text,                                          -- signed: never shown, cleared when it's done
  cover_url   text,
  added_at    timestamptz not null default now(),
  due_at      timestamptz,                                   -- null until reel_queue_go
  started_at  timestamptz,
  ig          text        not null default 'waiting'
                          check (ig in ('waiting', 'processing', 'published', 'failed', 'dropped')),
  ig_tries    int         not null default 0,
  ig_note     text,
  youtube     text        not null default 'waiting'
                          check (youtube in ('waiting', 'uploading', 'checking', 'public', 'private', 'failed', 'dropped')),
  yt_tries    int         not null default 0,
  yt_note     text,
  yt_url      text,                                          -- the one-time upload link: never shown, cleared when it's done
  yt_video    text,
  done_at     timestamptz,
  unique (run_date, post_no)
);
create index if not exists reel_queue_open on public.reel_queue (due_at) where done_at is null;
alter table public.reel_queue enable row level security;     -- no policies: service_role and postgres only
revoke all on table public.reel_queue from public, anon, authenticated;
grant all on table public.reel_queue to service_role;

create or replace function private.reel_gap() returns interval language sql immutable set search_path = ''
as $$ select interval '4 hours 45 minutes' $$;

create or replace function public.reel_queue_add(run_date date, post_no int, slug text, bytes bigint, ig_caption text, yt jsonb)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare v_status text; v_row public.reel_queue; v_title text := btrim(coalesce(yt->>'title', '')); v_desc text := coalesce(yt->>'description', '');
begin
  select r.status into v_status from public.outreach_reels r
   where r.run_date = reel_queue_add.run_date and r.reel_no = reel_queue_add.post_no;
  if v_status is distinct from 'approved' then
    raise exception 'reel_queue_add: reel % of % is not approved (%)', post_no, run_date, coalesce(v_status, 'no such reel');
  end if;
  -- everything that would be refused later is refused now, while there is somebody to put it right
  perform private.ig_check_caption(ig_caption);
  if char_length(v_title) not between 1 and 100 then raise exception 'reel_queue_add: the YouTube title must be 1-100 characters'; end if;
  if octet_length(v_desc) > 5000 then raise exception 'reel_queue_add: the YouTube description is over 5000 bytes'; end if;
  if v_title ~ '[<>]' or v_desc ~ '[<>]' then raise exception 'reel_queue_add: a YouTube text has < or >'; end if;
  if bytes is null or bytes not between 1 and 52428800 then raise exception 'reel_queue_add: bytes must be the file size, at most 50 MB'; end if;

  select * into v_row from public.reel_queue q where q.run_date = reel_queue_add.run_date and q.post_no = reel_queue_add.post_no;
  if v_row.ig is distinct from 'dropped' and (v_row.due_at is not null or v_row.done_at is not null) then
    raise exception 'reel_queue_add: reel % of % is already on the list', post_no, run_date;
  end if;
  if exists (select 1 from public.instagram_posts p where p.bot = 'outreach' and p.run_date = reel_queue_add.run_date
                and p.post_no = reel_queue_add.post_no and p.kind = 'reel' and p.status in ('processing', 'published'))
     or exists (select 1 from public.youtube_publish_queue y where y.bot = 'outreach' and y.run_date = reel_queue_add.run_date
                and y.post_no = reel_queue_add.post_no) then
    raise exception 'reel_queue_add: reel % of % is already posted', post_no, run_date;
  end if;
  insert into public.reel_queue as q (run_date, post_no, slug, bytes, ig_caption, yt)
  values (reel_queue_add.run_date, reel_queue_add.post_no, reel_queue_add.slug, reel_queue_add.bytes, reel_queue_add.ig_caption,
          jsonb_build_object('title', v_title, 'description', v_desc, 'tags', coalesce(yt->'tags', '""'::jsonb)))
  on conflict on constraint reel_queue_run_date_post_no_key do update
     set slug = excluded.slug, bytes = excluded.bytes, ig_caption = excluded.ig_caption, yt = excluded.yt, added_at = now(),
         video_url = null, cover_url = null,
         -- one that was taken out starts afresh, with a new name for its files
         staging = case when q.ig = 'dropped' then gen_random_uuid()::text else q.staging end,
         ig = 'waiting', youtube = 'waiting', due_at = null, done_at = null
  returning * into v_row;
  return v_row.staging;
end $$;

create or replace function public.reel_queue_files(staging text, video_url text, cover_url text)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare v_prefix text := 'https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/sign/ig-staging/' || staging;
begin
  if video_url is null or video_url ~ '\s' or not starts_with(video_url, v_prefix || '.mp4?token=')
     or cover_url ~ '\s' or not starts_with(coalesce(cover_url, v_prefix || '.jpg?token='), v_prefix || '.jpg?token=') then
    raise exception 'reel_queue_files: not the signed URLs of this reel''s own files';
  end if;
  update public.reel_queue q set video_url = reel_queue_files.video_url, cover_url = reel_queue_files.cover_url
   where q.staging = reel_queue_files.staging and q.due_at is null and q.done_at is null;
  if not found then raise exception 'reel_queue_files: no reel without a time has this staging name'; end if;
  return 'saved';
end $$;

-- when a reel goes out, in India's time
create or replace function private.reel_ist(t timestamptz) returns text language sql stable set search_path = ''
as $$ select to_char(t at time zone 'Asia/Kolkata', 'DD Mon HH24:MI') || ' IST' $$;

create or replace function public.reel_queue_go(stagings text[])
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare s text; v_row public.reel_queue; v_next timestamptz; v_out jsonb := '[]';
begin
  perform pg_advisory_xact_lock(hashtext('reel_queue'));
  if coalesce(cardinality(stagings), 0) = 0 then raise exception 'reel_queue_go: no reels'; end if;
  select greatest(now(), max(greatest(q.due_at, q.started_at)) + private.reel_gap()) into v_next
    from public.reel_queue q where 'dropped' not in (q.ig, q.youtube);
  foreach s in array stagings loop
    select * into v_row from public.reel_queue q where q.staging = s for update;
    if not found then raise exception 'reel_queue_go: % is not on the list', s; end if;
    if v_row.due_at is not null or v_row.done_at is not null then raise exception 'reel_queue_go: % already has its time', s; end if;
    if v_row.video_url is null then raise exception 'reel_queue_go: % has no files yet', s; end if;
    update public.reel_queue q set due_at = v_next where q.id = v_row.id;
    v_out := v_out || jsonb_build_object('post_no', v_row.post_no, 'slug', v_row.slug, 'goes_out', private.reel_ist(v_next));
    v_next := v_next + private.reel_gap();
  end loop;
  return v_out;
end $$;

create or replace function public.reel_queue_drop(run_date date, post_no int)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare v_row public.reel_queue;
begin
  perform pg_advisory_xact_lock(hashtext('reel_queue'));
  select * into v_row from public.reel_queue q
   where q.run_date = reel_queue_drop.run_date and q.post_no = reel_queue_drop.post_no for update;
  if not found then raise exception 'reel_queue_drop: reel % of % is not on the list', post_no, run_date; end if;
  if v_row.started_at is not null or v_row.done_at is not null then
    raise exception 'reel_queue_drop: reel % of % has started already', post_no, run_date;
  end if;
  update public.reel_queue q set ig = 'dropped', youtube = 'dropped', done_at = now(), video_url = null, cover_url = null where q.id = v_row.id;
  return 'dropped';
end $$;

create or replace function public.reel_queue_list(days int default 3)
returns jsonb
language sql
stable
security definer
set search_path = ''
as $$
  select coalesce(jsonb_agg(jsonb_build_object(
           'run_date', q.run_date, 'post_no', q.post_no, 'slug', q.slug, 'goes_out', private.reel_ist(coalesce(q.started_at, q.due_at)),
           'instagram', q.ig, 'instagram_link', p.permalink, 'instagram_note', q.ig_note,
           'youtube', q.youtube, 'youtube_link', 'https://youtube.com/shorts/' || q.yt_video, 'youtube_note', q.yt_note)
         order by q.due_at, q.id), '[]')
    from public.reel_queue q left join public.instagram_posts p on p.staging = q.staging
   where q.done_at is null or q.done_at > now() - make_interval(days => days)
$$;

-- ── the timer's jobs ────────────────────────────────────────────────────────────────────────────────────────────────
-- an error as a short note, without any link in it (a link can be a key)
create or replace function private.reel_note(e text) returns text language sql immutable set search_path = ''
as $$ select left(regexp_replace(coalesce(e, 'unknown error'), 'https?://\S+', '(link)', 'g'), 300) $$;

create or replace function private.reel_finish() returns void language sql security definer set search_path = ''
as $$
  update public.reel_queue q set done_at = now(), video_url = null, cover_url = null, yt_url = null
   where q.done_at is null and q.ig in ('published', 'failed', 'dropped') and q.youtube in ('public', 'private', 'failed', 'dropped')
$$;

-- Starts the next reel whose time has come, never two within 4 hours 45 minutes: if it's late (the database was off), the rest move too.
create or replace function private.reel_due()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare v_id bigint; v_late interval;
begin
  perform pg_advisory_xact_lock(hashtext('reel_queue'));
  if exists (select 1 from public.reel_queue q where q.started_at > now() - private.reel_gap() + interval '5 minutes') then return; end if;
  select q.id into v_id from public.reel_queue q
   where q.due_at <= now() and q.started_at is null and q.done_at is null order by q.due_at, q.id limit 1;
  if v_id is null then return; end if;
  update public.reel_queue q set started_at = now() where q.id = v_id;
  select now() + private.reel_gap() - min(q.due_at) into v_late from public.reel_queue q
   where q.due_at is not null and q.started_at is null and q.done_at is null;
  if v_late > interval '10 minutes' then
    update public.reel_queue q set due_at = q.due_at + v_late where q.due_at is not null and q.started_at is null and q.done_at is null;
  end if;
end $$;

create or replace function private.reel_instagram()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare q public.reel_queue; v text; s jsonb;
begin
  if not pg_try_advisory_xact_lock(hashtext('reel_instagram')) then return; end if;
  update public.reel_queue x set ig = 'failed', ig_note = concat_ws('; ', x.ig_note, 'not finished 3 hours after it started: check the profile')
   where x.done_at is null and x.ig in ('waiting', 'processing') and x.started_at < now() - interval '3 hours';
  select * into q from public.reel_queue x
   where x.done_at is null and x.started_at is not null and x.ig in ('waiting', 'processing') order by x.started_at limit 1;
  if q.id is not null then
    begin
      if q.ig = 'waiting' then
        v := public.instagram_reserve('outreach', q.run_date, q.post_no, q.slug, q.ig_caption);
        if v = 'dropped' then
          update public.reel_queue x set ig = 'failed', ig_note = 'over today''s limit' where x.id = q.id;
        else
          -- the files were uploaded under the list's own name
          update public.instagram_posts p set staging = q.staging where p.staging = v;
          perform public.instagram_start(q.staging, q.video_url, q.cover_url);
          update public.reel_queue x set ig = 'processing' where x.id = q.id;
        end if;
      else
        s := public.instagram_status(q.staging);
        if s->>'status_code' in ('FINISHED', 'PUBLISHED') then
          perform public.instagram_publish(q.staging);      -- if it is live already, this records that post
          update public.reel_queue x set ig = 'published', ig_note = null where x.id = q.id;
        elsif s->>'status_code' in ('ERROR', 'EXPIRED') then
          v := private.reel_note(coalesce(s->>'status', s->>'status_code'));
          perform public.instagram_mark_failed(q.staging, v);
          update public.reel_queue x set ig = 'failed', ig_note = v where x.id = q.id;
        end if;
      end if;
    exception when others then
      update public.reel_queue x set ig_tries = x.ig_tries + 1, ig_note = private.reel_note(sqlerrm),
             ig = case when x.ig_tries >= 4 then 'failed' else x.ig end where x.id = q.id;
    end;
  end if;
  perform private.reel_finish();
end $$;

-- Sends what YouTube doesn't have yet, 8 MiB at a time, for up to a minute. Null: not all of it is there yet.
create or replace function private.reel_send(q public.reel_queue)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  c_piece constant bigint := 8388608;                        -- a multiple of 256 KiB, as YouTube requires
  v_until timestamptz := clock_timestamp() + interval '60 seconds';
  v_from bigint; v_size bigint; f extensions.http_response; r extensions.http_response; v jsonb;
begin
  -- first ask how much has arrived: an earlier try may have got further than we know
  r := extensions.http(('PUT', q.yt_url, array[extensions.http_header('Content-Range', 'bytes */' || q.bytes)], 'video/mp4', '')::extensions.http_request);
  loop
    if r.status in (200, 201) then
      v := r.content::jsonb;
      return jsonb_build_object('video', v->>'id', 'privacy', v#>>'{status,privacyStatus}');
    end if;
    if r.status <> 308 then raise exception 'YouTube answered the upload with HTTP %: %', r.status, left(coalesce(r.content, ''), 200); end if;
    if clock_timestamp() > v_until then return null; end if;
    select substring(h.value from '^bytes=0-(\d+)$')::bigint + 1 into v_from from unnest(r.headers) h where lower(h.field) = 'range' limit 1;
    v_from := coalesce(v_from, 0);
    v_size := least(c_piece, q.bytes - v_from);
    f := extensions.http(('GET', q.video_url, array[extensions.http_header('Range', 'bytes=' || v_from || '-' || (v_from + v_size - 1))], null, null)::extensions.http_request);
    if f.status not in (200, 206) or octet_length(f.content) is distinct from v_size then
      raise exception 'the stored file answered HTTP % with % bytes, not %', f.status, coalesce(octet_length(f.content), 0), v_size;
    end if;
    r := extensions.http(('PUT', q.yt_url, array[extensions.http_header('Content-Range', 'bytes ' || v_from || '-' || (v_from + v_size - 1) || '/' || q.bytes)],
                          'video/mp4', f.content)::extensions.http_request);
  end loop;
end $$;

create or replace function private.reel_youtube()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare q public.reel_queue; v text; s jsonb;
begin
  if not pg_try_advisory_xact_lock(hashtext('reel_youtube')) then return; end if;
  update public.reel_queue x set youtube = 'failed', yt_note = concat_ws('; ', x.yt_note, 'not finished 3 hours after it started: check the channel')
   where x.done_at is null and x.youtube in ('waiting', 'uploading', 'checking') and x.started_at < now() - interval '3 hours';
  select * into q from public.reel_queue x
   where x.done_at is null and x.started_at is not null and x.youtube in ('waiting', 'uploading', 'checking') order by x.started_at limit 1;
  if q.id is not null then
    begin
      perform set_config('http.timeout_msec', '45000', true);
      if q.youtube = 'waiting' then
        v := public.youtube_start_upload(q.yt, q.bytes, 'outreach', q.run_date, q.post_no);
        update public.reel_queue x set youtube = 'uploading', yt_url = v where x.id = q.id;
      elsif q.youtube = 'uploading' then
        s := private.reel_send(q);
        if s is not null then
          perform public.youtube_queue_add(s->>'video', 'outreach', q.run_date, q.post_no, q.slug, null, q.yt->>'title', null);
          update public.reel_queue x set youtube = 'checking', yt_video = s->>'video', yt_note = null where x.id = q.id;
        end if;
      else
        s := public.youtube_video_state(array[q.yt_video])->0;
        v := coalesce(s->>'rejection_reason', s->>'failure_reason', case when s ? 'missing' then 'it is not on the channel' end);
        if v is not null then
          perform public.youtube_queue_mark(q.yt_video, 'stuck', v);
          update public.reel_queue x set youtube = 'failed', yt_note = 'YouTube: ' || private.reel_note(v) where x.id = q.id;
        elsif s->>'processing_status' = 'succeeded' then
          if s->>'privacy' = 'public' then
            perform public.youtube_queue_mark(q.yt_video, 'public', 'went up public');
            update public.reel_queue x set youtube = 'public', yt_note = null where x.id = q.id;
          else                                               -- it stays on /publish-shorts' waiting list
            update public.reel_queue x set youtube = 'private', yt_note = 'YouTube held it back as private' where x.id = q.id;
          end if;
        end if;
      end if;
    exception when others then
      update public.reel_queue x set yt_tries = x.yt_tries + 1, yt_note = private.reel_note(sqlerrm),
             youtube = case when x.yt_tries >= 4 then 'failed' else x.youtube end where x.id = q.id;
    end;
  end if;
  perform private.reel_finish();
end $$;

-- ── Storage: a reel on the list keeps its files until it's done, and then they can be deleted ───────────────────────
create or replace function ig_gate.slot_open(object_name text)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select object_name ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(\.(mp4|jpg)|-(0[1-9]|10)\.jpg)$'
     and case when exists (select 1 from public.reel_queue q where q.staging = left(object_name, 36))
              then exists (select 1 from public.reel_queue q where q.staging = left(object_name, 36)
                              and (q.done_at is not null or (q.due_at is null and q.added_at > now() - interval '2 hours')))
              else exists (select 1 from public.instagram_posts p
                            where p.staging = left(object_name, 36) and p.status in ('reserved', 'processing')
                              and p.reserved_at > now() - interval '2 hours') end
$$;

create or replace function public.instagram_staging_leftovers()
returns jsonb
language sql
security definer
set search_path = ''
as $$
  select coalesce(jsonb_agg(o.name order by o.name), '[]') from storage.objects o
   where o.bucket_id = 'ig-staging' and not ig_gate.slot_open(o.name)
     and not exists (select 1 from public.reel_queue q where q.staging = left(o.name, 36) and q.due_at is not null and q.done_at is null)
$$;

create or replace function public.reel_queue_clean()
returns jsonb
language sql
stable
security definer
set search_path = ''
as $$
  select coalesce(jsonb_agg(q.staging order by q.id), '[]') from public.reel_queue q
   where q.done_at is not null
     and exists (select 1 from storage.objects o where o.bucket_id = 'ig-staging' and o.name in (q.staging || '.mp4', q.staging || '.jpg'))
$$;

-- ── who may run them ────────────────────────────────────────────────────────────────────────────────────────────────
do $$
declare f regprocedure;
begin
  for f in select p.oid::regprocedure from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            where p.proname like 'reel\_%' and n.nspname in ('public', 'private') and p.prokind = 'f' loop
    execute format('revoke all on function %s from public, anon, authenticated', f);
    if f::text like 'reel\_queue\_%' or f::text like 'public.reel\_queue\_%' then execute format('grant execute on function %s to service_role', f); end if;
  end loop;
end $$;

-- ── the timer ───────────────────────────────────────────────────────────────────────────────────────────────────────
do $$ begin
  if not exists (select 1 from pg_namespace where nspname = 'cron') then create extension pg_cron with schema pg_catalog; end if;
end $$;
select cron.schedule('reels-due', '*/2 * * * *', 'select private.reel_due()');
select cron.schedule('reels-instagram', '*/2 * * * *', 'select private.reel_instagram()');
select cron.schedule('reels-youtube', '*/2 * * * *', 'select private.reel_youtube()');
select cron.schedule('reels-tidy', '17 3 * * *', $$delete from cron.job_run_details where end_time < now() - interval '3 days'$$);
