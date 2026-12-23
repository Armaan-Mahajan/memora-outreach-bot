-- PROPOSED, not applied: Armaan runs it in the SQL editor of the memora-outreach project (dtyiuknezuzqohdxicbg), on top
-- of the instagram_publish.sql applied on 2026-12-22. The same function is in instagram_publish.sql; a test keeps the two
-- identical (reels/supabase/tests/test_instagram_publish_sql.py).
--
-- What it does: carousel and image posts carry alt text, the description that is read out to people who can't see the
-- picture. It replaces one function, private.ig_photo_containers, the one that hands Instagram the images. No table,
-- setting or permission changes. Running it twice is harmless. Until it runs, posts go up as before, without alt text.
--
-- The texts are already in the database by then: the bots store them with each post, in outreach_drafts.content_json or
-- teaching_posts.platforms. A post never fails over its alt text: if the texts don't match the images, or Instagram
-- refuses them, the post goes up without and the reason is in instagram_posts.note.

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

  -- Alt text, from where each bot keeps its texts: the outreach draft's content, or the learning bot's verdict. It is
  -- extra: text that doesn't fit the images, or that Instagram refuses, is left out and noted, and the post still goes up.
  if v_row.draft_id is not null then
    select d.content_json->'alt_text' into v_alt from public.outreach_drafts d where d.id = v_row.draft_id;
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
