-- For Armaan to run once in the SQL editor of the memora-outreach project (dtyiuknezuzqohdxicbg), on top of the applied
-- instagram_publish.sql. The two functions are the same as in instagram_publish.sql; a test keeps them so
-- (reels/supabase/tests/test_instagram_publish_sql.py).
--
-- What it does: new Instagram posts keep their comments on, and nothing in here can turn them off any more. Afterwards
--   select public.instagram_comments_on_all();
-- turns them back on for the posts already up. Running it twice is harmless.
begin;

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

drop function if exists public.instagram_comments_off_all();
drop function if exists private.ig_comments_off(text, text);

revoke all on function public.instagram_publish(text) from public, anon, authenticated;
grant execute on function public.instagram_publish(text) to service_role;
revoke all on function public.instagram_comments_on_all(int) from public, anon, authenticated;
grant execute on function public.instagram_comments_on_all(int) to service_role;

commit;
