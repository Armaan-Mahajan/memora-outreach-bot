-- Applied by Armaan on 2026-12-23 in the SQL editor of the memora-outreach project (dtyiuknezuzqohdxicbg), after
-- instagram_publish.sql. Any change is applied by Armaan too. Plan:
-- docs/superpowers/specs/2026-12-23-instagram-weekly-stats-plan.md. Tests:
-- reels/supabase/tests/test_instagram_weekly_stats_sql.py.
--
-- public.instagram_weekly_stats() -> jsonb, for the weekly report; the Instagram counterpart of youtube_weekly_stats().
-- It only reads (GET calls; no table changes) and never returns the token. Any part Instagram refuses holds
-- {"error": "..."} instead, so the rest still comes back.
--   account               {followers, posts} now. No history: the report compares with its own last number
--   posts                 everything on the profile from the last 14 days, newest first: media_id, week ('this' = last 7
--                         days, 'last' = the 7 before), bot (null: posted by hand), kind, title, permalink, published_at,
--                         likes (null: hidden) and, once the token has instagram_manage_insights, insights
--   removed_from_profile  posts we published in those 14 days that are no longer on the profile (null: unknown)
--   insights_available    whether the token has instagram_manage_insights
--   insights_not_read     posts left without insights because the time budget (60 s) ran out
-- Comments are off on every post on purpose, so they are not reported.
begin;

create or replace function private.ig_try_get(path text, tok text)
returns jsonb   -- the answer, or {"error": "..."}; never raises
language plpgsql
security definer
set search_path = ''
as $$
begin
  return private.ig_get(path, tok);
exception when others then
  return jsonb_build_object('error', left(sqlerrm, 300));
end $$;

create or replace function public.instagram_weekly_stats()
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  t0 timestamptz := clock_timestamp();
  since timestamptz := now() - interval '14 days';
  tok text := private.ig_access_token();
  v_ig text := private.ig_user_id(tok);
  prof jsonb;
  perms jsonb;
  has_insights boolean;
  v jsonb;
  item jsonb;
  ins jsonb;
  post jsonb;
  v_after text;
  oldest timestamptz;
  pages int := 0;
  seen text[] := '{}';
  posts jsonb := '[]';
  removed jsonb;
  list_error jsonb;
  not_read int := 0;
  r public.instagram_posts;
  v_kind text;
begin
  prof := private.ig_try_get(v_ig || '?fields=followers_count,media_count', tok);
  perms := private.ig_try_get('me/permissions', tok);
  has_insights := exists (select 1 from jsonb_array_elements(coalesce(perms->'data', '[]'::jsonb)) p
                           where p->>'permission' = 'instagram_manage_insights' and p->>'status' = 'granted');

  <<listing>>
  loop
    v := private.ig_try_get(v_ig || '/media?fields=id,caption,media_type,permalink,timestamp,like_count&limit=50'
           || coalesce('&after=' || replace(replace(replace(v_after, '+', '%2B'), '/', '%2F'), '=', '%3D'), ''), tok);
    if v ? 'error' then list_error := v; exit listing; end if;
    for item in select * from jsonb_array_elements(coalesce(v->'data', '[]'::jsonb)) loop
      oldest := (item->>'timestamp')::timestamptz;
      continue when oldest < since;   -- an old post can sit on top, so look at the whole page
      seen := seen || (item->>'id');
      select * into r from public.instagram_posts p where p.media_id = item->>'id';
      v_kind := coalesce(r.kind, case item->>'media_type' when 'VIDEO' then 'reel' when 'CAROUSEL_ALBUM' then 'carousel'
                                                          else 'image' end);
      post := jsonb_build_object(
        'media_id', item->>'id',
        'week', case when (item->>'timestamp')::timestamptz >= now() - interval '7 days' then 'this' else 'last' end,
        'bot', r.bot, 'kind', v_kind,
        'title', coalesce(r.yt_title, left(split_part(item->>'caption', E'\n', 1), 120), r.slug),
        'permalink', item->>'permalink', 'published_at', item->>'timestamp',
        'likes', (item->>'like_count')::bigint);
      if has_insights then
        if clock_timestamp() - t0 > interval '60 seconds' then
          not_read := not_read + 1;
        else
          ins := private.ig_try_get((item->>'id') || '/insights?metric=views,reach,saved,shares,total_interactions'
                   || case when v_kind = 'reel' then ',ig_reels_avg_watch_time' else '' end, tok);
          if not ins ? 'error' then
            select coalesce(jsonb_object_agg(m->>'name', coalesce(m#>'{total_value,value}', m#>'{values,0,value}')), '{}')
              into ins from jsonb_array_elements(coalesce(ins->'data', '[]'::jsonb)) m;
          end if;
          post := post || jsonb_build_object('insights', ins);
        end if;
      end if;
      posts := posts || jsonb_build_array(post);
    end loop;
    pages := pages + 1;
    v_after := v#>>'{paging,cursors,after}';
    exit listing when oldest < since or v#>>'{paging,next}' is null or v_after is null or v_after !~ '^[A-Za-z0-9_+/=-]+$'
      or length(v_after) > 1024 or pages >= 6;
  end loop;

  if list_error is null then
    select coalesce(jsonb_agg(jsonb_build_object('media_id', p.media_id, 'bot', p.bot, 'kind', p.kind, 'slug', p.slug,
                                                 'published_at', p.published_at) order by p.published_at desc), '[]')
      into removed from public.instagram_posts p
     where p.status = 'published' and p.published_at >= since and p.media_id <> all (seen);
  end if;

  return jsonb_build_object(
    'account', case when prof ? 'error' then prof else jsonb_build_object(
        'followers', (prof->>'followers_count')::bigint, 'posts', (prof->>'media_count')::bigint) end,
    'posts', coalesce(list_error, posts),
    'removed_from_profile', removed,
    'insights_available', has_insights,
    'insights_not_read', not_read,
    'read_at', now());
end $$;

revoke all on function private.ig_try_get(text, text) from public, anon, authenticated;
revoke all on function public.instagram_weekly_stats() from public, anon, authenticated;
grant execute on function public.instagram_weekly_stats() to service_role;

commit;
