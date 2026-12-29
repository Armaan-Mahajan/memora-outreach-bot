-- Local stand-ins for what youtube_publish.sql uses on Supabase, so it can be tested in a throwaway Postgres:
-- the http extension's types and http() (answers from stub.responses, records into stub.requests), the Vault-backed
-- private.yt_access_token() / private.yt_get(), public.youtube_uploads() (answers from stub.uploads) and teaching_posts.
-- Never load this into the real database.
do $$ begin
  if not exists (select 1 from pg_roles where rolname = 'anon') then create role anon nologin; end if;
  if not exists (select 1 from pg_roles where rolname = 'authenticated') then create role authenticated nologin; end if;
  if not exists (select 1 from pg_roles where rolname = 'service_role') then create role service_role nologin; end if;
end $$;

create schema extensions;
create schema private;
create schema stub;

create type extensions.http_header as (field varchar, value varchar);
create type extensions.http_request as (method varchar, uri varchar, headers extensions.http_header[],
                                        content_type varchar, content varchar);
create type extensions.http_response as (status integer, content_type varchar, headers extensions.http_header[],
                                         content varchar);
create function extensions.http_header(field varchar, value varchar) returns extensions.http_header
  language sql as $$ select row(field, value)::extensions.http_header $$;

create table stub.requests (id serial primary key, req extensions.http_request, timeout_msec text);   -- the limit in force
create table stub.responses (id serial primary key, resp extensions.http_response);

create function extensions.http(r extensions.http_request) returns extensions.http_response
language plpgsql as $$
declare x stub.responses;
begin
  insert into stub.requests (req, timeout_msec) values (r, current_setting('http.timeout_msec', true));
  select * into x from stub.responses order by id limit 1;
  if not found then raise exception 'stub: no response queued for % %', r.method, r.uri; end if;
  delete from stub.responses where id = x.id;
  return x.resp;
end $$;

create function private.yt_access_token() returns text language sql as $$ select 'TOKEN' $$;

-- the real private.yt_get, verbatim (2026-12-19), so reads go through the stubbed http()
create function private.yt_get(url text, tok text) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare r extensions.http_response;
begin
  r := extensions.http(('GET', url, array[extensions.http_header('Authorization','Bearer '||tok)], null, null)::extensions.http_request);
  if r.status <> 200 then
    return jsonb_build_object('error', r.status, 'message', (r.content::jsonb)#>>'{error,message}');
  end if;
  return r.content::jsonb;
end $$;

create table stub.uploads (doc jsonb);
create function public.youtube_uploads(since date default current_date - 70) returns jsonb
language sql as $$ select coalesce((select doc from stub.uploads limit 1), '{"videos": []}'::jsonb) $$;

create table public.teaching_posts (
  id bigint generated always as identity primary key,
  run_date date not null, post_no int not null, slug text not null, topic_slug text not null,
  status text not null default 'sent', platforms jsonb, caption text, hashtags text[],
  posted_as text[] not null default '{}', decided_at timestamptz);

-- Instagram (instagram_publish.sql): Vault, Storage and the outreach post table, as much of each as it touches
create schema vault;
create table vault.decrypted_secrets (name text primary key, decrypted_secret text);
insert into vault.decrypted_secrets values ('ig_access_token', 'TOKEN-IG');

-- pg_cron, as much as going_out.sql uses: a job of the same name is replaced
create schema cron;
create table cron.job (jobname text primary key, schedule text, command text);
create table cron.job_run_details (end_time timestamptz);
create function cron.schedule(n text, s text, c text) returns bigint language sql as $$
  insert into cron.job values (n, s, c) on conflict (jobname) do update set schedule = s, command = c returning 1::bigint $$;

create schema storage;
create table storage.buckets (id text primary key, public boolean not null default false, file_size_limit bigint,
                              allowed_mime_types text[]);
insert into storage.buckets values ('ig-staging', false, 52428800, array['video/mp4']);
create table storage.objects (id uuid primary key default gen_random_uuid(), bucket_id text references storage.buckets,
                              name text not null, created_at timestamptz not null default now(), unique (bucket_id, name));
alter table storage.objects enable row level security;
grant usage on schema storage to anon, authenticated, service_role;
grant select, insert, update, delete on storage.objects to anon, authenticated, service_role;

create table public.outreach_drafts (
  id uuid primary key default gen_random_uuid(), format text not null, status text not null default 'pending',
  caption text, hashtags text[] not null default '{}', asset_urls text[] not null default '{}',
  content_json jsonb, feature text, headline text, subhead text, topic text, archetype text, layout text, notes text,
  updated_at timestamptz not null default now());

create table public.outreach_reels (
  id uuid primary key default gen_random_uuid(),
  run_date date not null, reel_no smallint not null, slug text not null, status text not null default 'sent',
  caption text, hashtags text[], platforms jsonb, reel_type text);
