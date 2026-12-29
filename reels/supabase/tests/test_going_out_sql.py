"""going_out.sql against a throwaway local Postgres: approved reels go out one every 4 hours 45 minutes, by the database itself. stubs.sql
answers for Instagram, YouTube, Storage and the timer. Skipped when no Postgres binaries are installed."""
import json
import os
import subprocess
import sys

import pytest

from test_instagram_publish_sql import ACCOUNTS, BASE, CAPTION, GRAPH, IG, IG_SQL, QUOTA_OK, approve, make_cluster
from test_youtube_publish_sql import SQL as YT_SQL, STUBS, VID, lit

HERE = os.path.dirname(os.path.abspath(__file__))
GO_SQL = os.path.join(HERE, '..', 'going_out.sql')
DAY = '2027-01-10'
UP = 'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&upload_id=abc'
META = {'title': 'A coin "dances" #shorts', 'description': 'Why.', 'tags': 'physics, coin'}
MIB8 = 8 * 1024 * 1024
RUN = {'due': 'select private.reel_due()', 'ig': 'select private.reel_instagram()', 'yt': 'select private.reel_youtube()'}


@pytest.fixture(scope='module')
def cluster():
    yield from make_cluster((STUBS, YT_SQL, IG_SQL, GO_SQL))


@pytest.fixture
def db(cluster):
    cluster.reset(); cluster.run('truncate public.reel_queue restart identity')
    return cluster


def add(db, no=1, size=1000, date=DAY, ok=True):
    if ok: approve(db, date=date, no=no)
    return db.one(f"select public.reel_queue_add('{date}', {no}, 'slug-{no}', {size}, {lit(CAPTION)}, {lit(json.dumps(META))}::jsonb)")


def files(s, cover=True): return f"select public.reel_queue_files('{s}', '{BASE}{s}.mp4?token=abc', " + (f"'{BASE}{s}.jpg?token=def')" if cover else 'null)')
def go(*s): return 'select public.reel_queue_go(array[' + ','.join(f"'{x}'" for x in s) + '])'
def ready(db, *nos, **k):
    ss = [add(db, n, **k) for n in nos]
    for s in ss: db.run(files(s))
    return ss, db.json(go(*ss))
def row(db, s): return db.json(f"select to_jsonb(q) from public.reel_queue q where staging = '{s}'")
def answer(db, *rs):
    for status, body, *h in rs:
        hs = ','.join(f"extensions.http_header('{k}', '{v}')" for k, v in (h[0] if h else {}).items())
        db.run(f"insert into stub.responses (resp) values (row({status}, 'application/json', array[{hs}]::extensions.http_header[], {lit(body)})::extensions.http_response)")
def tick(db, *what):
    for w in what: db.run(RUN[w])
def requests(db): return db.json("select coalesce(json_agg(json_build_object('method', (req).method, 'uri', (req).uri, 'size', octet_length((req).content), 'headers', (req).headers) order by id), '[]') from stub.requests")
def hours(db, s): return round(float(db.one(f"select extract(epoch from due_at - now()) / 3600 from public.reel_queue where staging = '{s}'")), 2)
IG_START = [(200, ACCOUNTS), (200, QUOTA_OK), (200, '{"id": "C1"}')]
IG_DONE = [(200, '{"status_code": "FINISHED"}')] * 2 + [(200, '{"id": "M1"}'), (200, '{"permalink": "https://www.instagram.com/reel/x/"}')]
def state(privacy='public', processing='succeeded', **status): return json.dumps({'items': [{'id': VID, 'snippet': {'title': 'T'}, 'status': {'uploadStatus': 'processed', 'privacyStatus': privacy, **status}, 'processingDetails': {'processingStatus': processing}, 'contentDetails': {'licensedContent': False}}]})
def video(privacy='public'): return json.dumps({'id': VID, 'status': {'privacyStatus': privacy}})


# ── the list and its times ─────────────────────────────────────────────────────────────────────────────────────────────
def test_reels_go_out_four_hours_45_apart_in_the_order_given(db):
    (a, b, c), said = ready(db, 1, 2, 4)
    assert [hours(db, s) for s in (a, b, c)] == [0, 4.75, 9.5] and [x['post_no'] for x in said] == [1, 2, 4] and 'IST' in said[0]['goes_out']


def test_five_reels_fit_in_a_day(db):
    """Armaan, 29 December 2026: 4h45, so that a full day doesn't start later than the one before"""
    assert db.one("select 5 * private.reel_gap() < interval '24 hours'") == 't'


def test_the_next_days_reels_wait_for_the_ones_before(db):
    ready(db, 1, 2); (c, d), _ = ready(db, 1, 3, date='2027-01-11'); assert [hours(db, s) for s in (c, d)] == [9.5, 14.25]


def test_only_approved_reels_with_their_files_get_a_time(db):
    assert 'not approved' in db.err(f"select public.reel_queue_add('{DAY}', 1, 's', 10, 'c', '{{\"title\": \"T\"}}'::jsonb)")
    s = add(db, 2); assert 'files' in db.err(go(s)) and row(db, s)['due_at'] is None
    assert 'signed URL' in db.err(f"select public.reel_queue_files('{s}', 'https://evil.example/{s}.mp4?token=a', null)")
    db.run(files(s, cover=False)); db.run(go(s)); assert 'already' in db.err(go(s)) and 'already on the list' in db.err(f"select public.reel_queue_add('{DAY}', 2, 's', 10, {lit(CAPTION)}, {lit(json.dumps(META))}::jsonb)")


def test_adding_again_before_it_has_a_time_keeps_one_entry(db):
    s = add(db); assert add(db, ok=False, size=2000) == s and row(db, s)['bytes'] == 2000


def test_bad_texts_are_refused_while_armaan_is_still_there(db):
    approve(db, date=DAY)
    for cap, meta in (('', META), (CAPTION, {**META, 'title': ''}), (CAPTION, {**META, 'title': 'x' * 101}), (CAPTION, {**META, 'description': 'a < b'})):
        db.err(f"select public.reel_queue_add('{DAY}', 1, 's', 10, {lit(cap)}, {lit(json.dumps(meta))}::jsonb)")
    assert 'bytes' in db.err(f"select public.reel_queue_add('{DAY}', 1, 's', 60000000, {lit(CAPTION)}, {lit(json.dumps(META))}::jsonb)")


def test_a_reel_can_be_taken_out_until_it_starts(db):
    (a, b, c), _ = ready(db, 1, 2, 3); db.run(f"select public.reel_queue_drop('{DAY}', 3)"); assert row(db, c)['ig'] == row(db, c)['youtube'] == 'dropped' and row(db, c)['done_at']
    again = add(db, 3, ok=False); assert again != c and row(db, again)['ig'] == 'waiting' and not row(db, again)['done_at'], 'back with another text'
    (d,), _ = ready(db, 4); assert hours(db, d) == 9.5, 'a dropped one holds no place'
    tick(db, 'due'); assert 'started' in db.err(f"select public.reel_queue_drop('{DAY}', 1)")


def test_nothing_happens_before_its_time(db):
    ss, _ = ready(db, 1); db.run("update public.reel_queue set due_at = now() + interval '1 minute'"); tick(db, 'due', 'ig', 'yt'); assert requests(db) == [] and row(db, ss[0])['started_at'] is None


def test_after_a_break_they_still_keep_their_distance(db):
    """the database was off, or paused: not all the late ones at once"""
    (a, b, c), _ = ready(db, 1, 2, 3); db.run("update public.reel_queue set due_at = due_at - interval '12 hours'"); tick(db, 'due', 'due')
    assert row(db, a)['started_at'] and not row(db, b)['started_at'] and [hours(db, s) for s in (b, c)] == [4.75, 9.5]


# ── Instagram ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_instagram_posts_the_stored_reel(db):
    (s,), _ = ready(db, 1); tick(db, 'due'); answer(db, *IG_START); tick(db, 'ig'); assert row(db, s)['ig'] == 'processing' and db.row(s)['container_id'] == 'C1'
    answer(db, (200, '{"status_code": "IN_PROGRESS"}')); tick(db, 'ig'); assert row(db, s)['ig'] == 'processing' and row(db, s)['ig_tries'] == 0
    answer(db, *IG_DONE); tick(db, 'ig'); assert row(db, s)['ig'] == 'published' and db.row(s)['media_id'] == 'M1'
    n = len(requests(db)); tick(db, 'ig'); assert len(requests(db)) == n, 'posted once'


def test_instagram_tries_again_after_an_error_and_then_gives_up(db):
    (s,), _ = ready(db, 1); tick(db, 'due')
    for i in range(5): answer(db, (500, '{"error": {"message": "try later https://x.example/secret?token=1"}}')); tick(db, 'ig')
    r = row(db, s); assert r['ig'] == 'failed' and 'try later' in r['ig_note'] and 'token' not in r['ig_note'] and db.row(s) is None


def test_a_reel_instagram_refuses_is_failed_with_its_words(db):
    (s,), _ = ready(db, 1); tick(db, 'due'); answer(db, *IG_START); tick(db, 'ig'); answer(db, (200, '{"status_code": "ERROR", "status": "Error: bad video"}')); tick(db, 'ig')
    assert row(db, s)['ig'] == 'failed' and 'bad video' in row(db, s)['ig_note'] and db.row(s)['status'] == 'failed'


# ── YouTube ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_youtube_gets_the_whole_file_as_a_public_short(db):
    (s,), _ = ready(db, 1, size=MIB8 + 5); tick(db, 'due'); answer(db, (200, '', {'Location': UP})); tick(db, 'yt'); assert row(db, s)['youtube'] == 'uploading' and row(db, s)['yt_url'] == UP
    assert db.one("select (req).content::jsonb#>>'{status,privacyStatus}' from stub.requests where (req).method = 'POST'") == 'public'
    db.run('truncate stub.requests'); answer(db, (308, '')); db.run(f"insert into stub.responses (resp) values (row(206, 'video/mp4', null, repeat('x', {MIB8}))::extensions.http_response)")
    answer(db, (308, '', {'Range': f'bytes=0-{MIB8 - 1}'}), (206, 'xxxxx'), (201, video())); tick(db, 'yt')
    r = requests(db); got = [(x['method'], x['size'], next(h['value'] for h in x['headers'] if h['field'] in ('Range', 'Content-Range'))) for x in r]
    assert got == [('PUT', 0, f'bytes */{MIB8 + 5}'), ('GET', None, f'bytes=0-{MIB8 - 1}'), ('PUT', MIB8, f'bytes 0-{MIB8 - 1}/{MIB8 + 5}'), ('GET', None, f'bytes={MIB8}-{MIB8 + 4}'), ('PUT', 5, f'bytes {MIB8}-{MIB8 + 4}/{MIB8 + 5}')]
    assert not any('TOKEN' in json.dumps(x) for x in r), 'the key is not needed for the pieces'
    assert row(db, s)['youtube'] == 'checking' and row(db, s)['yt_video'] == VID and db.one('select status from public.youtube_publish_queue') == 'waiting'
    answer(db, (200, state(processing='processing'))); tick(db, 'yt'); assert row(db, s)['youtube'] == 'checking'
    answer(db, (200, state())); tick(db, 'yt'); assert row(db, s)['youtube'] == 'public' and db.one("select status || ' ' || note from public.youtube_publish_queue") == 'public went up public'


def test_an_upload_that_was_cut_off_goes_on_and_is_never_started_twice(db):
    (s,), _ = ready(db, 1); tick(db, 'due'); answer(db, (200, '', {'Location': UP})); tick(db, 'yt')
    answer(db, (308, '', {'Range': 'bytes=0-399'}), (206, 'short')); tick(db, 'yt'); r = row(db, s); assert r['youtube'] == 'uploading' and r['yt_tries'] == 1 and r['yt_url'] == UP
    db.run('truncate stub.responses')
    answer(db, (200, video())); tick(db, 'yt'); assert row(db, s)['yt_video'] == VID, 'YouTube had it all: recorded, not sent again'
    assert db.one("select count(*) from stub.requests where (req).method = 'POST'") == '1'


def test_a_short_youtube_holds_back_stays_on_the_waiting_list(db):
    (s,), _ = ready(db, 1); tick(db, 'due'); answer(db, (200, '', {'Location': UP}), (200, video('private')), (200, state('private'))); tick(db, 'yt', 'yt', 'yt')
    assert row(db, s)['youtube'] == 'private' and db.one('select status from public.youtube_publish_queue') == 'waiting'


def test_a_short_youtube_rejects_is_said(db):
    (s,), _ = ready(db, 1); tick(db, 'due'); answer(db, (200, '', {'Location': UP}), (200, video()), (200, state(rejectionReason='duplicate'))); tick(db, 'yt', 'yt', 'yt')
    assert row(db, s)['youtube'] == 'failed' and 'duplicate' in row(db, s)['yt_note'] and db.one('select status from public.youtube_publish_queue') == 'stuck'


def test_one_side_failing_does_not_stop_the_other_and_three_hours_is_the_end(db):
    (s,), _ = ready(db, 1); tick(db, 'due'); answer(db, *IG_START, *IG_DONE); tick(db, 'ig', 'ig'); assert row(db, s)['done_at'] is None
    db.run("update public.reel_queue set started_at = now() - interval '181 minutes'"); n = len(requests(db)); tick(db, 'yt'); r = row(db, s)
    assert len(requests(db)) == n and r['youtube'] == 'failed' and '3 hours' in r['yt_note'] and r['ig'] == 'published' and r['done_at'] and r['video_url'] is None and r['yt_url'] is None


def test_with_youtube_off_a_reel_goes_to_instagram_only(db):
    """what reel_queue.py prints while the switch in config.json is off"""
    s = add(db, 1); db.run(files(s)); out = subprocess.run([sys.executable, os.path.join(HERE, '..', '..', 'plan', 'reel_queue.py'), 'go-sql', s], capture_output=True, text=True, env={**os.environ, 'REELS_YOUTUBE': 'off'}).stdout
    assert 'left out' in out; db.run(out); tick(db, 'due', 'yt'); assert requests(db) == [] and row(db, s)['due_at']
    answer(db, *IG_START, *IG_DONE); tick(db, 'ig', 'ig', 'yt'); r = row(db, s); assert r['ig'] == 'published' and r['done_at'] and 'left out' in r['yt_note'] and db.one('select count(*) from public.youtube_publish_queue') == '0'
    (n,), _ = ready(db, 1, date='2027-01-11'); assert hours(db, n) == 4.75, 'the next one keeps its distance'


# ── files, and who may do what ─────────────────────────────────────────────────────────────────────────────────────────


def slot(db, s): return db.one(f"select ig_gate.slot_open('{s}.mp4')") == 't'
def test_waiting_files_are_kept_and_finished_ones_can_be_deleted(db):
    s = add(db); db.run(f"insert into storage.objects (bucket_id, name) values ('ig-staging', '{s}.mp4')"); left = 'select public.instagram_staging_leftovers()'; clean = 'select public.reel_queue_clean()'
    assert slot(db, s) and db.json(clean) == []
    db.run(files(s)); db.run(go(s)); db.run("update public.reel_queue set added_at = now() - interval '9 hours'"); assert not slot(db, s) and db.json(left) == [] and db.json(clean) == []
    db.run("update public.reel_queue set done_at = now()"); assert slot(db, s) and db.json(clean) == [s]
    db.run('truncate public.reel_queue'); assert db.json(left) == [s + '.mp4'], 'nobody waits for it'


def test_the_list_says_what_went_out_without_any_link_that_works_as_a_key(db):
    (a, b), _ = ready(db, 1, 2); tick(db, 'due'); answer(db, *IG_START, *IG_DONE); tick(db, 'ig', 'ig'); l = db.json('select public.reel_queue_list()')
    assert [x['post_no'] for x in l] == [1, 2] and l[0]['instagram'] == 'published' and l[0]['instagram_link'] == 'https://www.instagram.com/reel/x/' and l[1]['instagram'] == 'waiting' and 'token' not in json.dumps(l)


def test_only_the_service_role_may_use_it(db):
    assert db.one("select count(*) from pg_proc p where p.proname like 'reel\\_%' and (has_function_privilege('anon', p.oid, 'execute') or has_function_privilege('authenticated', p.oid, 'execute'))") == '0'
    assert db.one("select count(*) from pg_proc p where p.proname like 'reel\\_queue\\_%' and not has_function_privilege('service_role', p.oid, 'execute')") == '0'
    assert db.one("select has_table_privilege('anon', 'public.reel_queue', 'select')::text || relrowsecurity::text from pg_class where oid = 'public.reel_queue'::regclass") == 'falsetrue'


def test_the_timer_runs_each_part_on_its_own(db):
    """each its own transaction: an error in one can't undo another"""
    jobs = dict(db.json('select json_agg(json_build_array(jobname, command)) from cron.job')); assert {'reels-due', 'reels-instagram', 'reels-youtube'} <= set(jobs) and all(c.count(';') <= 1 for c in jobs.values())


def test_running_the_file_on_the_version_before_it_makes_shorts_public(db):
    dump = "select json_agg(pg_get_functiondef(p.oid) || coalesce(p.proacl::text, '') order by p.proname) from pg_proc p where p.proname in ('youtube_start_upload', 'youtube_queue_mark')"
    now = db.json(dump); change = open(GO_SQL, encoding='utf-8').read(); db.run(change); assert db.json(dump) == now, 'running it twice is harmless'
    for f in now:
        d = f[:f.rindex('$function$') + len('$function$')]
        for a, b in (("'privacyStatus', 'public'", "'privacyStatus', 'private'"), ('public at once since 2026-12-29', 'private until /publish-shorts'), ("then coalesce(q.published_at, now()) else", 'then now() else')): d = d.replace(a, b)
        db.run(d)
    assert db.json(dump) != now; db.run(change); assert db.json(dump) == now
