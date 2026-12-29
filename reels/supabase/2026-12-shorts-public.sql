-- For Armaan to run once in the SQL editor of the memora-outreach project (dtyiuknezuzqohdxicbg), on top of the applied
-- youtube_publish.sql. It edits two functions in place, and leaves exactly what youtube_publish.sql has (a test keeps it so:
-- reels/supabase/tests/test_youtube_publish_sql.py).
--
-- What it does: an approved Short is public from the moment it is uploaded, instead of private until /publish-shorts; and a
-- Short marked public again keeps the time it first went out. Running it twice is harmless.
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
