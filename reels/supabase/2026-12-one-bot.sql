-- For Armaan to run once in the SQL editor of the memora-outreach project (dtyiuknezuzqohdxicbg), on top of the
-- instagram_publish.sql applied on 2026-12-22 and 2026-12-24. The two functions are the same as in instagram_publish.sql; a test
-- keeps them so (reels/supabase/tests/test_instagram_publish_sql.py).
--
-- What it does: the bot may post the carousel made from each approved reel (until now it could post only reels and single
-- images), with its alt text, and the reels' table takes the new kinds by name. Nothing already posted changes, and no
-- permission does. Running it twice is harmless.
begin;

alter table public.outreach_reels drop constraint if exists outreach_reels_reel_type_check;
alter table public.outreach_reels add constraint outreach_reels_reel_type_check
  check (reel_type in ('course', 'quiz', 'flashcards', 'line', 'agent', 'autopilot', 'overview', 'adaptive'));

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

commit;
