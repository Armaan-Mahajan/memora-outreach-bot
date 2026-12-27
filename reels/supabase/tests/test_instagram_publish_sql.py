"""instagram_publish.sql against a throwaway local Postgres, with stubs.sql standing in for the http extension, Vault,
Storage and youtube_uploads(). Skipped when no Postgres binaries are installed. Never touches the real database."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

from test_youtube_publish_sql import BINS, DB, SQL as YT_SQL, STUBS, lit

HERE = os.path.dirname(os.path.abspath(__file__))
IG_SQL = os.path.join(HERE, '..', 'instagram_publish.sql')

IG = '17841463764450413'
GRAPH = 'https://graph.facebook.com/v27.0'
BASE = 'https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/sign/ig-staging/'
VID, VID2, VID3 = 'abcdefghijk', 'bcdefghijkl', 'cdefghijklm'
ACCOUNTS = json.dumps({'data': [{'id': '999', 'username': 'someone_else'}, {'id': IG, 'username': 'get_memora'}]})
QUOTA_OK = json.dumps({'data': [{'quota_usage': 0, 'config': {'quota_total': 100, 'quota_duration': 86400}}]})
CAPTION = "It's 8 km/s \u26a1\n\n\"Falling\" sideways.\n\nLink in bio.\n\n#physics #memora"


class IGDB(DB):
    def reset(self):
        self.run("truncate stub.requests, stub.responses, stub.uploads, public.youtube_publish_queue, "
                 "public.teaching_posts, public.outreach_reels, public.outreach_drafts, public.instagram_posts, storage.objects, "
                 "private.ig_account restart identity")

    def all_requests(self):
        return self.json("select coalesce(json_agg(json_build_object('method', (req).method, 'uri', (req).uri, "
                         "'content', (req).content) order by id), '[]') from stub.requests")

    def row(self, staging):
        return self.json(f"select to_jsonb(p) from public.instagram_posts p where staging = '{staging}'")


V1_SQL = os.path.join(HERE, 'instagram_publish_v1.sql')


@pytest.fixture(scope='module')
def cluster():
    yield from make_cluster((STUBS, YT_SQL, IG_SQL))


def make_cluster(files):
    if not BINS or not shutil.which('psql'):
        pytest.skip('no local Postgres')
    bin_ = BINS[-1]
    tmp = tempfile.mkdtemp(prefix='igpub-')
    data, sock = os.path.join(tmp, 'data'), os.path.join(tmp, 'sock')
    os.makedirs(sock)
    as_pg = ['runuser', '-u', 'postgres', '--'] if os.geteuid() == 0 else []
    if as_pg:
        shutil.chown(tmp, 'postgres'); shutil.chown(sock, 'postgres')
    subprocess.run(as_pg + [f'{bin_}/initdb', '-D', data, '-U', 'postgres', '-A', 'trust'], check=True,
                   capture_output=True)
    subprocess.run(as_pg + [f'{bin_}/pg_ctl', '-D', data, '-w', '-l', os.path.join(tmp, 'log'),
                            '-o', f"-k {sock} -c listen_addresses=''", 'start'], check=True, capture_output=True)
    db = IGDB(sock)
    try:
        for f in files:
            p = subprocess.run(['psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1', '-h', sock, '-U', 'postgres', '-d',
                                'postgres', '-f', f], capture_output=True, text=True)
            assert p.returncode == 0, f + ': ' + p.stderr
        yield db
    finally:
        subprocess.run(as_pg + [f'{bin_}/pg_ctl', '-D', data, '-m', 'immediate', 'stop'], capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)


@pytest.fixture
def db(cluster):
    cluster.reset()
    return cluster


def approve(db, bot='outreach', date='2026-12-21', no=1, status='approved', title=None, caption=None, ig=None,
            posted_as=('reel',)):
    plat = {}
    if title:
        plat['youtube'] = {'title': title}
    if ig:
        plat['instagram'] = ig
    cap = lit(caption) if caption is not None else 'null'
    if bot == 'outreach':
        db.run(f"insert into public.outreach_reels (run_date, reel_no, slug, status, caption, hashtags, platforms) "
               f"values ('{date}', {no}, 'slug-{no}', '{status}', {cap}, array['#physics','#shorts','#memora'], "
               f"{lit(json.dumps(plat))}::jsonb)")
    else:
        pa = "array[" + ", ".join(f"'{k}'" for k in posted_as) + "]::text[]"
        db.run(f"insert into public.teaching_posts (run_date, post_no, slug, topic_slug, status, caption, hashtags, "
               f"platforms, posted_as) values ('{date}', {no}, 'slug-{no}', 'topic-{no}', '{status}', {cap}, "
               f"array['#maths','#memora'], {lit(json.dumps(plat))}::jsonb, {pa})")


def reserve(bot='outreach', date='2026-12-21', no=1, caption=CAPTION, video=None, kind=None):
    b = f"'{bot}'" if bot else 'null'
    d = f"'{date}'" if date else 'null'
    n = str(no) if no else 'null'
    v = f"'{video}'" if video else 'null'
    k = f", '{kind}'" if kind else ''
    return f"select public.instagram_reserve({b}, {d}, {n}, 'slug-{no}', {lit(caption)}, {v}{k})"


def urls(staging, cover=True):
    v = f"{BASE}{staging}.mp4?token=abc"
    c = f"'{BASE}{staging}.jpg?token=def'" if cover else 'null'
    return f"select public.instagram_start('{staging}', '{v}', {c})"


def started(db, cover=True):
    """An approved outreach reel, reserved and started; returns its staging name."""
    approve(db)
    s = db.one(reserve())
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=QUOTA_OK)
    db.respond(200, content=json.dumps({'id': 'C1'}))
    assert db.one(urls(s, cover)) == 'C1'
    return s


# ── reserve ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_reserve_requires_approved_row(db):
    approve(db, status='sent')
    assert 'not approved' in db.err(reserve())
    assert 'not approved' in db.err(reserve(no=2))       # no row at all
    db.run("update public.outreach_reels set status = 'approved'")
    s = db.one(reserve())
    assert len(s) == 36 and s.count('-') == 4
    assert db.row(s)['status'] == 'reserved'
    approve(db, bot='teaching', status='rejected')
    assert 'not approved' in db.err(reserve(bot='teaching'))
    assert db.requests() == 0


def test_reserve_backlog_needs_waiting_row(db):
    assert 'backlog' in db.err(reserve(bot=None, date=None, no=None, video=VID))
    db.uploads([{'video': VID, 'title': 'Old one #shorts', 'privacy': 'public', 'duration': 'PT40S',
                 'published': '2026-12-05T10:00:00Z'}])
    assert db.one('select public.instagram_backlog_fill()') == '1'
    s = db.one(reserve(bot=None, date=None, no=None, video=VID))
    assert len(s) == 36 and db.row(s)['status'] == 'reserved' and db.row(s)['caption'] == CAPTION


def test_reserve_refuses_published(db):
    approve(db)
    s = db.one(reserve())
    db.run(f"update public.instagram_posts set status = 'published', permalink = 'https://www.instagram.com/reel/X/' "
           f"where staging = '{s}'")
    assert 'already posted: https://www.instagram.com/reel/X/' in db.err(reserve())


def test_reserve_refuses_processing(db):
    approve(db)
    s = db.one(reserve())
    db.run(f"update public.instagram_posts set status = 'processing' where staging = '{s}'")
    assert 'check the profile' in db.err(reserve())


def test_reserve_after_failed_gives_new_staging(db):
    approve(db)
    s = db.one(reserve())
    db.run(f"update public.instagram_posts set status = 'failed', container_id = 'C0' where staging = '{s}'")
    s2 = db.one(reserve())
    assert s2 != s
    row = db.row(s2)
    assert row['status'] == 'reserved' and row['container_id'] is None
    assert db.one('select count(*) from public.instagram_posts') == '1'


@pytest.mark.parametrize('caption, word', [
    ('x' * 2201, '2,200'),
    (' '.join('#t%d' % i for i in range(31)), 'hashtags'),
    ('a <b> c', '<'),
    ('   ', 'caption'),
])
def test_reserve_validates_caption(db, caption, word):
    approve(db)
    assert word in db.err(reserve(caption=caption))


def test_reserve_keeps_caption_byte_for_byte(db):
    approve(db)
    s = db.one(reserve())
    assert db.row(s)['caption'] == CAPTION


# ── start ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_start_sends_fixed_fields(db):
    s = started(db)
    reqs = db.all_requests()
    assert reqs[0]['method'] == 'GET' and reqs[0]['uri'].startswith(GRAPH + '/me/assigned_instagram_accounts')
    assert reqs[1]['method'] == 'GET' and reqs[1]['uri'].startswith(f'{GRAPH}/{IG}/content_publishing_limit')
    last = db.last_request()
    assert last.method == 'POST' and last.uri == f'{GRAPH}/{IG}/media'
    assert last.header('Authorization') == 'Bearer TOKEN-IG'
    body = json.loads(last.content)
    assert body == {'media_type': 'REELS', 'share_to_feed': True, 'is_ai_generated': True, 'caption': CAPTION,
                    'video_url': f'{BASE}{s}.mp4?token=abc', 'cover_url': f'{BASE}{s}.jpg?token=def'}
    row = db.row(s)
    assert row['status'] == 'processing' and row['container_id'] == 'C1'


def test_start_without_cover_and_account_cached(db):
    s = started(db, cover=False)
    assert 'cover_url' not in json.loads(db.last_request().content)
    # a second post doesn't look the account up again
    approve(db, no=2)
    s2 = db.one(reserve(no=2))
    db.respond(200, content=QUOTA_OK)
    db.respond(200, content=json.dumps({'id': 'C2'}))
    assert db.one(urls(s2)) == 'C2'
    assert sum('assigned_instagram_accounts' in r['uri'] for r in db.all_requests()) == 1


@pytest.mark.parametrize('video', [
    'https://evil.example.com/x.mp4',
    BASE + 'other-name.mp4?token=abc',
    BASE.replace('https', 'http') + '{s}.mp4?token=abc',
    BASE + '{s}.jpg?token=abc',
])
def test_start_refuses_foreign_url(db, video):
    approve(db)
    s = db.one(reserve())
    assert 'video_url' in db.err(f"select public.instagram_start('{s}', '{video.format(s=s)}', null)")
    assert 'cover_url' in db.err(f"select public.instagram_start('{s}', '{BASE}{s}.mp4?token=a', "
                                 f"'https://evil.example.com/c.jpg')")
    assert db.requests() == 0
    assert db.row(s)['status'] == 'reserved'


def test_start_refuses_at_quota(db):
    approve(db)
    s = db.one(reserve())
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=json.dumps({'data': [{'quota_usage': 100, 'config': {'quota_total': 100}}]}))
    assert 'quota' in db.err(urls(s))
    assert not any(r['uri'].endswith('/media') for r in db.all_requests())


def test_start_refuses_unreserved(db):
    s = started(db)
    assert 'reserved' in db.err(urls(s))


def test_start_reports_graph_error(db):
    approve(db)
    s = db.one(reserve())
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=QUOTA_OK)
    db.respond(400, content=json.dumps({'error': {'message': 'Invalid parameter'}}))
    e = db.err(urls(s))
    assert 'instagram: 400 Invalid parameter' in e
    assert db.row(s)['status'] == 'reserved'


# ── status / publish / fail ─────────────────────────────────────────────────────────────────────────────────────────
def test_status_reads_container(db):
    s = started(db)
    db.respond(200, content=json.dumps({'status_code': 'IN_PROGRESS', 'status': 'In Progress: 50%', 'id': 'C1'}))
    assert db.json(f"select public.instagram_status('{s}')") == {'status_code': 'IN_PROGRESS',
                                                                  'status': 'In Progress: 50%'}
    assert db.last_request().uri.startswith(f'{GRAPH}/C1?fields=status_code')


def test_publish_refuses_unless_finished(db):
    s = started(db)
    db.respond(200, content=json.dumps({'status_code': 'IN_PROGRESS', 'id': 'C1'}))
    assert 'FINISHED' in db.err(f"select public.instagram_publish('{s}')")
    assert db.row(s)['status'] == 'processing'
    assert not any('media_publish' in r['uri'] for r in db.all_requests())


def test_publish_marks_published(db):
    s = started(db)
    db.respond(200, content=json.dumps({'status_code': 'FINISHED', 'id': 'C1'}))
    db.respond(200, content=json.dumps({'id': 'M1'}))
    db.respond(200, content=json.dumps({'permalink': 'https://www.instagram.com/reel/ABC/', 'id': 'M1'}))
    db.respond(200, content=json.dumps({'success': True}))
    out = db.json(f"select public.instagram_publish('{s}')")
    assert out == {'media_id': 'M1', 'permalink': 'https://www.instagram.com/reel/ABC/', 'comments_off': True}
    reqs = db.all_requests()
    pub = next(r for r in reqs if 'media_publish' in r['uri'])
    assert pub['method'] == 'POST' and pub['uri'] == f'{GRAPH}/{IG}/media_publish'
    assert json.loads(pub['content']) == {'creation_id': 'C1'}
    assert reqs[-2]['uri'].startswith(f'{GRAPH}/M1?fields=permalink')
    assert reqs[-1]['method'] == 'POST' and reqs[-1]['uri'] == f'{GRAPH}/M1'
    assert json.loads(reqs[-1]['content']) == {'comment_enabled': False}
    row = db.row(s)
    assert row['status'] == 'published' and row['published_at'] and row['media_id'] == 'M1'
    assert row['comments_off'] is True
    assert 'already posted' in db.err(f"select public.instagram_publish('{s}')")


def test_publish_keeps_published_when_permalink_read_fails(db):
    s = started(db)
    db.respond(200, content=json.dumps({'status_code': 'FINISHED', 'id': 'C1'}))
    db.respond(200, content=json.dumps({'id': 'M1'}))
    db.respond(500, content=json.dumps({'error': {'message': 'oops'}}))
    db.respond(200, content=json.dumps({'success': True}))
    out = db.json(f"select public.instagram_publish('{s}')")
    assert out == {'media_id': 'M1', 'permalink': None, 'comments_off': True}
    assert db.row(s)['status'] == 'published'


def test_publish_keeps_published_when_comments_cant_be_turned_off(db):
    s = started(db)
    db.respond(200, content=json.dumps({'status_code': 'FINISHED', 'id': 'C1'}))
    db.respond(200, content=json.dumps({'id': 'M1'}))
    db.respond(200, content=json.dumps({'permalink': 'https://www.instagram.com/reel/ABC/'}))
    db.respond(403, content=json.dumps({'error': {'message': '(#200) Requires instagram_manage_comments'}}))
    out = db.json(f"select public.instagram_publish('{s}')")
    assert out == {'media_id': 'M1', 'permalink': 'https://www.instagram.com/reel/ABC/', 'comments_off': False}
    row = db.row(s)
    assert row['status'] == 'published' and row['comments_off'] is False
    assert 'instagram_manage_comments' in row['note']


def test_publish_keeps_published_when_the_comments_call_errors(db):
    s = started(db)
    db.respond(200, content=json.dumps({'status_code': 'FINISHED', 'id': 'C1'}))
    db.respond(200, content=json.dumps({'id': 'M1'}))
    db.respond(200, content=json.dumps({'permalink': 'https://www.instagram.com/reel/ABC/'}))
    # no answer queued: the stubbed http() raises, as a dropped connection would
    out = db.json(f"select public.instagram_publish('{s}')")
    assert out['comments_off'] is False and db.row(s)['status'] == 'published'


def media_list(*items):
    return json.dumps({'data': [{'id': i, 'caption': c, 'timestamp': t} for i, c, t in items]})


def later(db, minutes=1):
    """A Graph API timestamp that many minutes after now."""
    return db.one(f"select to_char((now() + interval '{minutes} minutes') at time zone 'UTC', "
                  "'YYYY-MM-DD\"T\"HH24:MI:SS\"+0000\"')")


def test_every_instagram_call_gets_45_seconds(db):
    """The http extension gives up after 5 s by itself; on 2026-12-22 that cut off two publishes and a carousel."""
    s = started(db)
    db.respond(200, content=json.dumps({'status_code': 'FINISHED', 'id': 'C1'}))
    db.respond(200, content=json.dumps({'id': 'M1'}))
    db.respond(200, content=json.dumps({'permalink': 'https://www.instagram.com/reel/ABC/'}))
    db.respond(200, content=json.dumps({'success': True}))
    db.json(f"select public.instagram_publish('{s}')")
    assert db.requests() == 7
    assert db.json("select json_agg(distinct coalesce(timeout_msec, 'default')) from stub.requests") == ['45000']


def test_publish_records_a_post_that_went_live_before_the_answer_came(db):
    s = started(db)
    db.respond(200, content=json.dumps({'status_code': 'PUBLISHED', 'id': 'C1'}))
    # newest first; Instagram may change the caption's white space
    db.respond(200, content=media_list(('M9', 'Another post #memora', later(db, 2)),
                                       ('M1', CAPTION.replace('\n\n', '\n') + ' ', later(db)),
                                       ('M0', CAPTION, '2026-12-01T10:00:00+0000')))
    db.respond(200, content=json.dumps({'permalink': 'https://www.instagram.com/reel/ABC/'}))
    db.respond(200, content=json.dumps({'success': True}))
    out = db.json(f"select public.instagram_publish('{s}')")
    assert out == {'media_id': 'M1', 'permalink': 'https://www.instagram.com/reel/ABC/', 'comments_off': True}
    row = db.row(s)
    assert row['status'] == 'published' and row['media_id'] == 'M1' and row['comments_off'] is True
    assert not any('media_publish' in r['uri'] for r in db.all_requests())   # never posted a second time


def test_publish_does_not_guess_when_the_live_post_is_not_found(db):
    s = started(db)
    db.run("insert into public.instagram_posts (bot, run_date, post_no, status, media_id) "
           "values ('teaching', '2026-12-21', 9, 'published', 'M5')")
    db.respond(200, content=json.dumps({'status_code': 'PUBLISHED', 'id': 'C1'}))
    db.respond(200, content=media_list(('M5', CAPTION, later(db)),                      # another row's post
                                       ('M0', CAPTION, '2026-12-01T10:00:00+0000')))    # older than the reservation
    assert 'is live' in db.err(f"select public.instagram_publish('{s}')")
    assert db.row(s)['status'] == 'processing'
    assert not any('media_publish' in r['uri'] for r in db.all_requests())


def test_mark_failed(db):
    s = started(db)
    out = db.json(f"select public.instagram_mark_failed('{s}', 'container ERROR')")
    assert out['status'] == 'failed' and out['note'] == 'container ERROR'
    db.run(f"update public.instagram_posts set status = 'published' where staging = '{s}'")
    assert 'published' in db.err(f"select public.instagram_mark_failed('{s}', 'x')")


# ── backlog ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_backlog_fill_and_next(db):
    db.uploads([
        {'video': VID, 'title': 'Newer one #shorts', 'privacy': 'public', 'duration': 'PT45S',
         'published': '2026-12-10T10:00:00Z'},
        {'video': VID2, 'title': 'Older one #shorts #maths', 'privacy': 'public', 'duration': 'PT1M10S',
         'published': '2026-12-04T10:00:00Z'},
        {'video': VID3, 'title': 'Long one', 'privacy': 'public', 'duration': 'PT5M', 'published': '2026-12-03T10:00:00Z'},
        {'video': 'dddddddddd1', 'title': 'Private', 'privacy': 'private', 'duration': 'PT30S',
         'published': '2026-12-02T10:00:00Z'},
    ])
    approve(db, bot='teaching', date='2026-12-04', no=2, title='Older one #shorts #maths', caption='Old caption',
            ig={'caption': 'IG caption \u2728\n\nLink in bio.', 'hashtags': ['#maths', '#shorts', '#memora']})
    assert db.one('select public.instagram_backlog_fill()') == '2'
    assert db.one('select public.instagram_backlog_fill()') == '0'
    nxt = db.json('select public.instagram_backlog_next(1)')
    assert nxt == [{'youtube_video_id': VID2, 'title': 'Older one #shorts #maths', 'published': '2026-12-04T10:00:00+00:00',
                    'bot': 'teaching', 'slug': 'slug-2', 'caption': 'IG caption \u2728\n\nLink in bio.\n\n#maths #memora'}]
    both = db.json('select public.instagram_backlog_next(5)')
    assert [x['youtube_video_id'] for x in both] == [VID2, VID]
    assert both[1]['bot'] is None and both[1]['caption'] is None


def test_backlog_fill_skips_posts_already_on_instagram(db):
    # today's reel was posted by the bot (no video id known); once its Short goes public it must not be posted again
    s = started(db)
    db.run(f"update public.instagram_posts set status = 'published' where staging = '{s}'")
    db.run(f"select public.youtube_queue_add('{VID}', 'outreach', '2026-12-21', 1, 'slug-1', null, 'T #shorts', null)")
    db.uploads([{'video': VID, 'title': 'T #shorts', 'privacy': 'public', 'duration': 'PT40S',
                 'published': '2026-12-21T18:00:00Z'}])
    assert db.one('select public.instagram_backlog_fill()') == '0'
    assert db.row(s)['youtube_video_id'] == VID
    assert db.json('select public.instagram_backlog_next(5)') == []


def test_backlog_fill_leaves_failed_posts_failed(db):
    s = started(db)
    db.run(f"select public.instagram_mark_failed('{s}', 'ERROR')")
    db.run(f"select public.youtube_queue_add('{VID}', 'outreach', '2026-12-21', 1, 'slug-1', null, 'T', null)")
    db.uploads([{'video': VID, 'title': 'T', 'privacy': 'public', 'duration': 'PT40S',
                 'published': '2026-12-21T18:00:00Z'}])
    assert db.one('select public.instagram_backlog_fill()') == '0'
    assert db.row(s)['status'] == 'failed'


def test_staging_leftovers(db):
    approve(db)
    s = db.one(reserve())
    db.run(f"insert into storage.objects (bucket_id, name) values ('ig-staging', '{s}.mp4'), "
           f"('ig-staging', '00000000-0000-0000-0000-000000000000.mp4')")
    assert db.json('select public.instagram_staging_leftovers()') == ['00000000-0000-0000-0000-000000000000.mp4']


# ── storage access for the publishable key ──────────────────────────────────────────────────────────────────────────
def test_slot_open_rules(db):
    approve(db)
    s = db.one(reserve())
    open_ = lambda name: db.one(f"select ig_gate.slot_open('{name}')") == 't'
    assert open_(f'{s}.mp4') and open_(f'{s}.jpg')
    assert not open_(f'{s}.png') and not open_(f'x{s}.mp4') and not open_('00000000-0000-0000-0000-000000000000.mp4')
    assert not open_(f'folder/{s}.mp4')
    db.run(f"update public.instagram_posts set status = 'processing' where staging = '{s}'")
    assert open_(f'{s}.mp4')
    for st in ('published', 'failed'):
        db.run(f"update public.instagram_posts set status = '{st}' where staging = '{s}'")
        assert not open_(f'{s}.mp4')
    db.run(f"update public.instagram_posts set status = 'reserved', reserved_at = now() - interval '3 hours' "
           f"where staging = '{s}'")
    assert not open_(f'{s}.mp4')


def test_anon_cannot_touch_closed_objects(db):
    approve(db)
    s = db.one(reserve())
    db.run("insert into storage.objects (bucket_id, name) values ('ig-staging', 'other.mp4')")
    as_anon = "set role anon; "
    assert 'row-level security' in db.err(as_anon + "insert into storage.objects (bucket_id, name) values "
                                                    "('ig-staging', '11111111-1111-1111-1111-111111111111.mp4')")
    assert db.one(as_anon + "select count(*) from storage.objects") == '0'
    db.run(as_anon + f"insert into storage.objects (bucket_id, name) values ('ig-staging', '{s}.mp4')")
    assert db.one(as_anon + "select count(*) from storage.objects") == '1'
    db.run(as_anon + "delete from storage.objects where name = 'other.mp4'")
    assert db.one("select count(*) from storage.objects where name = 'other.mp4'") == '1'
    db.run(as_anon + f"delete from storage.objects where name = '{s}.mp4'")
    assert db.one(f"select count(*) from storage.objects where name = '{s}.mp4'") == '0'
    assert 'permission denied' in db.err(as_anon + "select count(*) from public.instagram_posts")


def test_bucket_takes_covers(db):
    assert db.one("select allowed_mime_types from storage.buckets where id = 'ig-staging'") == '{video/mp4,image/jpeg}'


# ── secrets and grants ──────────────────────────────────────────────────────────────────────────────────────────────
def test_token_never_returned(db):
    s = started(db)
    db.respond(200, content=json.dumps({'status_code': 'FINISHED'}))
    out = db.one(f"select public.instagram_status('{s}')")
    db.respond(401, content=json.dumps({'error': {'message': 'Bad token'}}))
    e = db.err(f"select public.instagram_publish('{s}')")
    rows = db.one("select json_agg(p) from public.instagram_posts p")
    for text in (out, e, rows, s):
        assert 'TOKEN-IG' not in text


def test_only_service_role_executes(db):
    fns = db.one("select string_agg(p.oid::regprocedure::text, '|') from pg_proc p join pg_namespace n on "
                 "n.oid = p.pronamespace where (n.nspname = 'public' and p.proname like 'instagram\\_%') "
                 "or (n.nspname = 'private' and p.proname like 'ig\\_%')").split('|')
    assert len(fns) >= 11
    for f in fns:
        assert db.one(f"select has_function_privilege('anon', '{f}', 'EXECUTE')") == 'f', f
        assert db.one(f"select has_function_privilege('authenticated', '{f}', 'EXECUTE')") == 'f', f
        if f.startswith('instagram_') or f.startswith('public.instagram_'):
            assert db.one(f"select has_function_privilege('service_role', '{f}', 'EXECUTE')") == 't', f
    assert db.one("select has_function_privilege('anon', 'ig_gate.slot_open(text)', 'EXECUTE')") == 't'
    assert db.one("select has_schema_privilege('anon', 'private', 'USAGE')") == 'f'


def test_account_cache_has_rls(db):
    assert db.one("select relrowsecurity from pg_class where oid = 'private.ig_account'::regclass") == 't'


# ── carousels and single images (learning bot) ──────────────────────────────────────────────────────────────────────
def photo_urls(staging, n):
    return [f"{BASE}{staging}-{i:02d}.jpg?token=t{i}" for i in range(1, n + 1)]


def start_photos(staging, urls):
    return ("select public.instagram_start_photos('" + staging + "', array[" +
            ", ".join(lit(u) for u in urls) + "]::text[])")


def test_reserve_photo_kinds_need_that_approval(db):
    approve(db, bot='teaching', posted_as=('reel',))
    assert 'not approved as a carousel' in db.err(reserve(bot='teaching', kind='carousel'))
    assert 'not approved as an image' in db.err(reserve(bot='teaching', kind='image'))
    db.run("update public.teaching_posts set posted_as = array['reel','carousel']")
    s = db.one(reserve(bot='teaching', kind='carousel'))
    assert db.row(s)['kind'] == 'carousel'
    approve(db, bot='outreach')
    assert 'not approved as a carousel' in db.err(reserve(bot='outreach', kind='carousel'))
    assert 'drafts' in db.err(reserve(bot='outreach', kind='image'))
    assert 'kind' in db.err(reserve(bot='teaching', kind='story'))


def test_reel_and_carousel_of_one_post_are_separate(db):
    approve(db, bot='teaching', posted_as=('reel', 'carousel'))
    r = db.one(reserve(bot='teaching'))
    c = db.one(reserve(bot='teaching', kind='carousel'))
    assert r != c and db.row(r)['kind'] == 'reel' and db.row(c)['kind'] == 'carousel'
    db.run(f"update public.instagram_posts set status = 'published', permalink = 'https://www.instagram.com/p/C/' "
           f"where staging = '{c}'")
    assert 'already posted' in db.err(reserve(bot='teaching', kind='carousel'))
    assert len(db.one(reserve(bot='teaching'))) == 36      # the reel is still free to post


def reel_with_carousel(db, carousel, status='approved', no=1):
    approve(db, no=no, status=status)
    db.run(f"update public.outreach_reels set platforms = {lit(json.dumps({'instagram': {'caption': 'c', 'carousel': carousel}}))}::jsonb where reel_no = {no}")


def test_an_outreach_reel_goes_out_with_its_carousel(db):
    """one bot (December 2026): a carousel is drawn from each reel, and approved with it"""
    reel_with_carousel(db, {'caption': 'Its own caption', 'alt_text': ALTS}); r, c = db.one(reserve()), db.one(reserve(kind='carousel', caption='Its own caption'))
    assert r != c and (db.row(c)['kind'], db.row(c)['bot'], db.row(c)['caption']) == ('carousel', 'outreach', 'Its own caption')
    assert db.one(f"select ig_gate.slot_open('{c}-01.jpg')") == 't' and db.one(f"select ig_gate.slot_open('{c}-10.jpg')") == 't'
    photo_answers(db, 'K1', 'K2', 'K3', 'P1')
    assert db.one(start_photos(c, photo_urls(c, 3))) == 'P1'
    posts = photo_posts(db); assert [b.get('alt_text') for b in posts] == [*ALTS, None] and posts[-1]['media_type'] == 'CAROUSEL' and posts[-1]['caption'] == 'Its own caption'
    assert db.row(r)['status'] == 'reserved' and db.row(c)['status'] == 'processing' and db.row(c)['note'] is None


@pytest.mark.parametrize('carousel, status, says', [(None, 'approved', 'not approved as a carousel'), ({'caption': ' '}, 'approved', 'not approved as a carousel'),
                                                    ({'caption': 'Fine'}, 'sent', 'not approved'), ({'caption': 'Fine'}, 'rejected', 'not approved')])
def test_a_carousel_nobody_approved_stays_down(db, carousel, status, says):
    reel_with_carousel(db, carousel, status); assert says in db.err(reserve(kind='carousel'))


def test_alt_text_is_that_of_the_same_reel_and_bot(db):
    """a learning bot post and an outreach reel of one day and number each keep their own"""
    approve(db, bot='teaching', posted_as=('carousel',), ig={'alt_text': {'carousel': ['Theirs one.', 'Theirs two.']}}); reel_with_carousel(db, {'caption': 'x', 'alt_text': ['Ours one.', 'Ours two.']})
    for bot, first in (('outreach', 'Ours one.'), ('teaching', 'Theirs one.')):
        db.run('truncate stub.requests, private.ig_account'); c = db.one(reserve(bot=bot, kind='carousel')); photo_answers(db, 'K1', 'K2', 'P1'); db.one(start_photos(c, photo_urls(c, 2)))
        assert photo_posts(db)[0]['alt_text'] == first


def test_start_photos_single_image(db):
    approve(db, bot='teaching', posted_as=('image',))
    s = db.one(reserve(bot='teaching', kind='image'))
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=QUOTA_OK)
    db.respond(200, content=json.dumps({'id': 'I1'}))
    assert db.one(start_photos(s, photo_urls(s, 1))) == 'I1'
    last = db.last_request()
    assert last.method == 'POST' and last.uri == f'{GRAPH}/{IG}/media'
    assert json.loads(last.content) == {'image_url': photo_urls(s, 1)[0], 'caption': CAPTION}
    row = db.row(s)
    assert row['status'] == 'processing' and row['container_id'] == 'I1'


def test_start_photos_carousel(db):
    approve(db, bot='teaching', posted_as=('carousel',))
    s = db.one(reserve(bot='teaching', kind='carousel'))
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=QUOTA_OK)
    for i in range(1, 4):
        db.respond(200, content=json.dumps({'id': f'K{i}'}))
    db.respond(200, content=json.dumps({'id': 'P1'}))
    assert db.one(start_photos(s, photo_urls(s, 3))) == 'P1'
    posts = [r for r in db.all_requests() if r['method'] == 'POST']
    assert [json.loads(r['content']) for r in posts[:3]] == [
        {'image_url': u, 'is_carousel_item': True} for u in photo_urls(s, 3)]
    assert json.loads(posts[3]['content']) == {'media_type': 'CAROUSEL', 'children': 'K1,K2,K3', 'caption': CAPTION}
    assert all(r['uri'] == f'{GRAPH}/{IG}/media' for r in posts)
    assert db.row(s)['container_id'] == 'P1'
    # then the same status / publish as a reel
    db.respond(200, content=json.dumps({'status_code': 'FINISHED'}))
    db.respond(200, content=json.dumps({'id': 'M9'}))
    db.respond(200, content=json.dumps({'permalink': 'https://www.instagram.com/p/XYZ/'}))
    db.respond(200, content=json.dumps({'success': True}))
    assert db.json(f"select public.instagram_publish('{s}')") == {
        'media_id': 'M9', 'permalink': 'https://www.instagram.com/p/XYZ/', 'comments_off': True}


@pytest.mark.parametrize('kind, n, mangle', [
    ('image', 2, None), ('carousel', 1, None), ('carousel', 11, None),
    ('carousel', 3, 'swap'), ('carousel', 3, 'foreign'), ('carousel', 3, 'png'),
])
def test_start_photos_refuses_bad_urls(db, kind, n, mangle):
    approve(db, bot='teaching', posted_as=(kind,))
    s = db.one(reserve(bot='teaching', kind=kind))
    urls = photo_urls(s, n)
    if mangle == 'swap':
        urls[0], urls[1] = urls[1], urls[0]
    elif mangle == 'foreign':
        urls[2] = 'https://evil.example.com/x.jpg'
    elif mangle == 'png':
        urls[1] = urls[1].replace('.jpg?', '.png?')
    assert 'image_url' in db.err(start_photos(s, urls))
    assert db.requests() == 0 and db.row(s)['status'] == 'reserved'


def test_start_photos_refuses_at_quota(db):
    approve(db, bot='teaching', posted_as=('carousel',))
    s = db.one(reserve(bot='teaching', kind='carousel'))
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=json.dumps({'data': [{'quota_usage': 100, 'config': {'quota_total': 100}}]}))
    assert 'quota' in db.err(start_photos(s, photo_urls(s, 3)))
    assert not any(r['method'] == 'POST' for r in db.all_requests())


def test_each_start_takes_only_its_kind(db):
    approve(db, bot='teaching', posted_as=('reel', 'carousel'))
    r = db.one(reserve(bot='teaching'))
    c = db.one(reserve(bot='teaching', kind='carousel'))
    assert 'carousel' in db.err(urls(c))
    assert 'reel' in db.err(start_photos(r, photo_urls(r, 3)))
    assert db.requests() == 0


def test_slot_open_photo_names(db):
    approve(db, bot='teaching', posted_as=('carousel',))
    s = db.one(reserve(bot='teaching', kind='carousel'))
    open_ = lambda name: db.one(f"select ig_gate.slot_open('{name}')") == 't'
    assert all(open_(f'{s}-{i:02d}.jpg') for i in range(1, 11))
    for bad in ('-00.jpg', '-11.jpg', '-1.jpg', '-01.png', '-01.jpg.mp4'):
        assert not open_(s + bad), bad


def test_backlog_ignores_photo_posts(db):
    approve(db, bot='teaching', date='2026-12-04', no=2, title='Old one #shorts', posted_as=('reel', 'carousel'))
    c = db.one(reserve(bot='teaching', date='2026-12-04', no=2, kind='carousel'))
    db.run(f"update public.instagram_posts set status = 'published' where staging = '{c}'")
    db.uploads([{'video': VID, 'title': 'Old one #shorts', 'privacy': 'public', 'duration': 'PT40S',
                 'published': '2026-12-04T10:00:00Z'}])
    # the carousel being live says nothing about the reel: the Short still goes on the backlog
    assert db.one('select public.instagram_backlog_fill()') == '1'
    assert db.row(c)['youtube_video_id'] is None


def test_upgrades_the_applied_first_version_in_place():
    """Armaan applied the reels-only version on 2026-12-21; the current file runs on top of it, keeps its rows, and can
    then be run again."""
    gen = make_cluster((STUBS, YT_SQL, V1_SQL))
    db = next(gen)
    try:
        db.__class__ = IGDB
        approve(db)
        old = db.one("select public.instagram_reserve('outreach', '2026-12-21', 1, 'slug-1', 'Old caption #memora', null)")
        for _ in range(2):
            p = subprocess.run(['psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1', '-h', db.sock, '-U', 'postgres', '-d',
                                'postgres', '-f', IG_SQL], capture_output=True, text=True)
            assert p.returncode == 0, p.stderr
        row = db.row(old)
        assert row['kind'] == 'reel' and row['status'] == 'reserved' and row['caption'] == 'Old caption #memora'
        assert db.one("select count(*) from pg_proc where proname = 'instagram_reserve'") == '1'
        assert db.one("select count(*) from pg_constraint where conname = 'instagram_posts_bot_run_date_post_no_key'") == '0'
        approve(db, bot='teaching', posted_as=('reel', 'carousel'))
        assert len(db.one(reserve(bot='teaching', kind='carousel'))) == 36
        assert len(db.one(reserve(bot='teaching'))) == 36
        assert db.one("select count(*) from information_schema.columns where table_name = 'instagram_posts' "
                      "and column_name = 'draft_id'") == '1'
        db.run("update public.instagram_posts set status = 'dropped' where staging = '" + old + "'")
    finally:
        gen.close()


def test_comments_off_all_sweeps_every_post_on_the_account(db):
    approve(db)
    s = db.one(reserve())
    db.run(f"update public.instagram_posts set status = 'published', media_id = 'M4' where staging = '{s}'")
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=json.dumps({
        'data': [{'id': 'M1', 'is_comment_enabled': True}, {'id': 'M2', 'is_comment_enabled': True},
                 {'id': 'M3', 'is_comment_enabled': False}],
        'paging': {'cursors': {'after': 'QVF+/='}, 'next': 'https://graph.facebook.com/v27.0/next'}}))
    db.respond(200, content=json.dumps({'success': True}))
    db.respond(400, content=json.dumps({'error': {'message': 'Unsupported post request'}}))
    db.respond(200, content=json.dumps({'data': [{'id': 'M4', 'is_comment_enabled': True}],
                                        'paging': {'cursors': {'after': 'ZZ'}}}))
    db.respond(200, content=json.dumps({'success': True}))
    out = db.json("select public.instagram_comments_off_all()")
    assert out['turned_off'] == 2 and out['already_off'] == 1 and out['failed'] == 1
    assert 'Unsupported post request' in out['error']
    reqs = db.all_requests()
    gets = [r['uri'] for r in reqs if r['method'] == 'GET' and '/media?' in r['uri']]
    assert gets == [f'{GRAPH}/{IG}/media?fields=id,is_comment_enabled&limit=50',
                    f'{GRAPH}/{IG}/media?fields=id,is_comment_enabled&limit=50&after=QVF%2B%2F%3D']
    posts = [r for r in reqs if r['method'] == 'POST']
    assert [r['uri'] for r in posts] == [f'{GRAPH}/M1', f'{GRAPH}/M2', f'{GRAPH}/M4']
    assert all(json.loads(r['content']) == {'comment_enabled': False} for r in posts)
    assert db.row(s)['comments_off'] is True


def test_comments_off_all_refuses_a_strange_cursor(db):
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=json.dumps({'data': [], 'paging': {'cursors': {'after': 'a&b=c'}, 'next': 'x'}}))
    out = db.json("select public.instagram_comments_off_all()")
    assert out['turned_off'] == 0 and out['failed'] == 0
    assert len([r for r in db.all_requests() if '/media?' in r['uri']]) == 1


# ── the 12-a-day limit and outreach image posts (docs/superpowers/specs/2026-12-21-outreach-one-run-design.md) ──────
TODAY_IST = "(date_trunc('day', now() at time zone 'Asia/Kolkata') at time zone 'Asia/Kolkata')"
PUB = 'https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/public/outreach-assets/'
TAGS = ['#a', '#b', '#c', '#d', '#memora']


def fill_today(db, n, status='published', at='now()', bot='teaching', start=100):
    for i in range(n):
        db.run(f"insert into public.instagram_posts (bot, run_date, post_no, slug, kind, status, reserved_at) "
               f"values ('{bot}', '2026-12-20', {start + i}, 's', 'reel', '{status}', {at})")


def draft(db, fmt='single_image', status='approved', urls=None, caption='Cards that rebuild themselves.'):
    if urls is None:
        urls = [PUB + 'single_image/x/card.jpg'] if fmt == 'single_image' else [PUB + f'slideshow/x/0{i}.jpg' for i in (1, 2, 3)]
    arr = 'array[' + ', '.join(lit(u) for u in urls) + ']::text[]' if urls else "'{}'::text[]"
    tags = 'array[' + ', '.join(lit(t) for t in TAGS) + ']::text[]'
    return db.one(f"insert into public.outreach_drafts (format, status, caption, hashtags, asset_urls) values "
                  f"({lit(fmt)}, {lit(status)}, {lit(caption)}, {tags}, {arr}) returning id")


def reserve_draft(d, date='2026-12-21', no=1):
    return f"select public.instagram_reserve_draft('{d}', '{date}', {no})"


def test_limit_drops_the_thirteenth(db):
    fill_today(db, 12)
    approve(db)
    assert db.one(reserve()) == 'dropped'
    row = db.json("select to_jsonb(p) from public.instagram_posts p where bot = 'outreach'")
    assert row['status'] == 'dropped' and "over today's limit of 12" in row['note'] and row['staging'] is None
    assert "dropped: over today's limit" in db.err(reserve())
    assert db.all_requests() == []


def test_limit_counts_reserved_processing_published_today_only(db):
    fill_today(db, 10)
    fill_today(db, 1, status='processing', start=200)
    fill_today(db, 1, status='failed', start=300)
    fill_today(db, 1, status='dropped', start=400)
    fill_today(db, 1, status='reserved', at="now() - interval '3 hours'", start=500)
    approve(db)
    assert len(db.one(reserve())) == 36          # 11 count: the 12th fits
    approve(db, no=2)
    assert db.one(reserve(no=2)) == 'dropped'    # the 12th reservation itself counts


def test_limit_uses_the_ist_day(db):
    fill_today(db, 12, at=f"{TODAY_IST} - interval '10 minutes'")
    approve(db)
    assert len(db.one(reserve())) == 36
    fill_today(db, 11, at=f"{TODAY_IST} + interval '10 minutes'", start=600)
    approve(db, no=2)
    assert db.one(reserve(no=2)) == 'dropped'


def test_limit_is_shared_by_bots_and_backlog(db):
    fill_today(db, 12)
    approve(db)
    assert db.one(reserve()) == 'dropped'
    db.run(f"insert into public.instagram_posts (youtube_video_id, yt_title, status) values ('{VID}', 'Old one', 'waiting')")
    assert db.one(reserve(bot=None, date=None, no=None, video=VID)) == 'no room today'
    assert db.one(f"select status from public.instagram_posts where youtube_video_id = '{VID}'") == 'waiting'
    d = draft(db)
    assert db.one(reserve_draft(d)) == 'dropped'


def test_reserve_takes_the_lock(db):
    for fn in ('instagram_reserve', 'instagram_reserve_draft'):
        assert 'pg_advisory_xact_lock' in db.one(f"select pg_get_functiondef('public.{fn}'::regproc)"), fn


def test_reserve_draft(db):
    d = draft(db)
    s = db.one(reserve_draft(d))
    row = db.row(s)
    assert row['kind'] == 'image' and row['draft_id'] == d and row['bot'] == 'outreach' and row['post_no'] == 1
    assert row['caption'] == 'Cards that rebuild themselves.\n\n#a #b #c #d #memora'
    c = draft(db, fmt='slideshow')
    assert db.row(db.one(reserve_draft(c, no=2)))['kind'] == 'carousel'
    for status in ('pending', 'rejected', 'posted'):
        assert 'not approved' in db.err(reserve_draft(draft(db, status=status), no=3)), status
    assert 'reel' in db.err(reserve_draft(draft(db, fmt='reel'), no=4))
    assert 'no such draft' in db.err(reserve_draft('00000000-0000-0000-0000-000000000000', no=5))
    db.run(f"update public.instagram_posts set status = 'published', permalink = 'https://www.instagram.com/p/Q/' "
           f"where staging = '{s}'")
    assert 'already posted' in db.err(reserve_draft(d))


def test_start_draft_posts_the_draft_images(db):
    c = draft(db, fmt='slideshow')
    s = db.one(reserve_draft(c))
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=QUOTA_OK)
    for i in range(1, 4):
        db.respond(200, content=json.dumps({'id': f'K{i}'}))
    db.respond(200, content=json.dumps({'id': 'P1'}))
    assert db.one(f"select public.instagram_start_draft('{s}')") == 'P1'
    posts = [json.loads(r['content']) for r in db.all_requests() if r['method'] == 'POST']
    assert posts[:3] == [{'image_url': PUB + f'slideshow/x/0{i}.jpg', 'is_carousel_item': True} for i in (1, 2, 3)]
    assert posts[3] == {'media_type': 'CAROUSEL', 'children': 'K1,K2,K3', 'caption': db.row(s)['caption']}
    assert db.row(s)['status'] == 'processing'
    db.reset()
    d = draft(db)
    s = db.one(reserve_draft(d))
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=QUOTA_OK)
    db.respond(200, content=json.dumps({'id': 'P2'}))
    assert db.one(f"select public.instagram_start_draft('{s}')") == 'P2'
    posts = [json.loads(r['content']) for r in db.all_requests() if r['method'] == 'POST']
    assert posts == [{'image_url': PUB + 'single_image/x/card.jpg', 'caption': db.row(s)['caption']}]
    assert all('is_ai_generated' not in (r['content'] or '') for r in db.all_requests())


@pytest.mark.parametrize('fmt, urls', [
    ('single_image', [BASE + 'x-01.jpg?token=t']),
    ('single_image', ['https://evil.example.com/storage/v1/object/public/outreach-assets/x.jpg']),
    ('single_image', [PUB + 'single_image/x/card.png']),
    ('single_image', [PUB + 'a.jpg', PUB + 'b.jpg']),
    ('slideshow', [PUB + 'a.jpg']),
    ('slideshow', [PUB + f'{i}.jpg' for i in range(11)]),
    ('slideshow', [PUB + 'a.jpg', PUB + 'b c.jpg']),
])
def test_start_draft_refuses_foreign_or_wrong_count_urls(db, fmt, urls):
    s = db.one(reserve_draft(draft(db, fmt=fmt, urls=urls)))
    assert 'instagram_start_draft' in db.err(f"select public.instagram_start_draft('{s}')")
    assert db.all_requests() == []
    assert db.row(s)['status'] == 'reserved'


def test_draft_posts_only_start_through_their_draft(db):
    s = db.one(reserve_draft(draft(db, fmt='slideshow')))
    assert 'instagram_start_draft' in db.err(start_photos(s, photo_urls(s, 3)))
    approve(db)
    r = db.one(reserve())
    assert 'not an outreach image post' in db.err(f"select public.instagram_start_draft('{r}')")


def test_publish_marks_the_draft_posted(db):
    for permalink_ok in (True, False):
        db.reset()
        d = draft(db)
        s = db.one(reserve_draft(d))
        db.respond(200, content=ACCOUNTS)
        db.respond(200, content=QUOTA_OK)
        db.respond(200, content=json.dumps({'id': 'P2'}))
        db.one(f"select public.instagram_start_draft('{s}')")
        db.respond(200, content=json.dumps({'status_code': 'FINISHED'}))
        db.respond(200, content=json.dumps({'id': 'M5'}))
        if permalink_ok:
            db.respond(200, content=json.dumps({'permalink': 'https://www.instagram.com/p/D/'}))
        else:
            db.respond(500, content='{}')
        db.respond(200, content=json.dumps({'success': True}))
        assert db.json(f"select public.instagram_publish('{s}')")['media_id'] == 'M5'
        assert db.one(f"select status from public.outreach_drafts where id = '{d}'") == 'posted'


# ── alt text: from the outreach draft's content_json, the outreach reel's verdict, or the learning bot's verdict ─────────
ONE_BOT_SQL = os.path.join(HERE, '..', '2026-12-one-bot.sql')
ALTS = ['A blue triangle with a gold edge. "Start here."', 'The same triangle with a bump on each side.', 'Memora logo.']


def draft_with_alt(db, alt, fmt='slideshow'):
    d = draft(db, fmt=fmt)
    db.run(f"update public.outreach_drafts set content_json = {lit(json.dumps({'headline': 'x', 'alt_text': alt}))}::jsonb "
           f"where id = '{d}'")
    return db.one(reserve_draft(d))


def photo_answers(db, *answers):
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=QUOTA_OK)
    for a in answers:
        db.respond(*a) if isinstance(a, tuple) else db.respond(200, content=json.dumps({'id': a}))


def photo_posts(db):
    return [json.loads(r['content']) for r in db.all_requests() if r['method'] == 'POST']


def test_each_outreach_slide_gets_its_alt_text(db):
    s = draft_with_alt(db, ALTS)
    photo_answers(db, 'K1', 'K2', 'K3', 'P1')
    assert db.one(f"select public.instagram_start_draft('{s}')") == 'P1'
    posts = photo_posts(db)
    assert posts[:3] == [{'image_url': PUB + f'slideshow/x/0{i}.jpg', 'is_carousel_item': True, 'alt_text': ALTS[i - 1]}
                         for i in (1, 2, 3)]
    assert 'alt_text' not in posts[3]            # Instagram takes it on the slides, not on the carousel around them
    assert db.row(s)['note'] is None


def test_an_outreach_image_gets_its_alt_text(db):
    s = draft_with_alt(db, ['  A card. "Cards that rebuild themselves."\n'], fmt='single_image')
    photo_answers(db, 'P2')
    assert db.one(f"select public.instagram_start_draft('{s}')") == 'P2'
    assert photo_posts(db) == [{'image_url': PUB + 'single_image/x/card.jpg', 'caption': db.row(s)['caption'],
                                'alt_text': 'A card. "Cards that rebuild themselves."'}]


def test_the_learning_bots_alt_text_comes_from_its_verdict(db):
    approve(db, bot='teaching', posted_as=('reel', 'carousel', 'image'),
            ig={'caption': 'c', 'alt_text': {'carousel': ALTS, 'image': ['One picture.']}})
    approve(db, bot='teaching', no=2, posted_as=('image',), ig={'alt_text': {'image': ['Another post.']}})
    c = db.one(reserve(bot='teaching', kind='carousel'))
    photo_answers(db, 'K1', 'K2', 'K3', 'P1')
    assert db.one(start_photos(c, photo_urls(c, 3))) == 'P1'
    assert [b.get('alt_text') for b in photo_posts(db)] == [*ALTS, None]
    i = db.one(reserve(bot='teaching', kind='image'))
    db.respond(200, content=QUOTA_OK)            # the account id is remembered from the carousel
    db.respond(200, content=json.dumps({'id': 'I1'}))
    assert db.one(start_photos(i, photo_urls(i, 1))) == 'I1'
    assert photo_posts(db)[-1] == {'image_url': photo_urls(i, 1)[0], 'caption': CAPTION, 'alt_text': 'One picture.'}


@pytest.mark.parametrize('alt', [ALTS[:2], [*ALTS, 'One too many.'], [ALTS[0], '  ', ALTS[2]], [ALTS[0], 'x' * 1001, ALTS[2]],
                                 [ALTS[0], None, ALTS[2]], [ALTS[0], 7, ALTS[2]], 'one text', {'1': 'a'}, []])
def test_alt_text_that_does_not_fit_never_stops_a_post(db, alt):
    s = draft_with_alt(db, alt)
    photo_answers(db, 'K1', 'K2', 'K3', 'P1')
    assert db.one(f"select public.instagram_start_draft('{s}')") == 'P1'
    assert all('alt_text' not in b for b in photo_posts(db)) and len(photo_posts(db)) == 4
    assert db.row(s)['note'].startswith('posted without alt text: ')


@pytest.mark.parametrize('alt', [None, 'missing'])
def test_a_draft_from_before_alt_text_posts_as_it_always_did(db, alt):
    s = draft_with_alt(db, None) if alt is None else db.one(reserve_draft(draft(db, fmt='slideshow')))
    photo_answers(db, 'K1', 'K2', 'K3', 'P1')
    assert db.one(f"select public.instagram_start_draft('{s}')") == 'P1'
    assert all('alt_text' not in b for b in photo_posts(db)) and db.row(s)['note'] is None


REFUSED = (400, json.dumps({'error': {'message': 'Invalid parameter alt_text'}}))


def test_a_photo_refused_with_alt_text_is_asked_for_again_without(db):
    """Alt text can't be tried on Instagram without posting, so a refusal must cost the alt text, never the post."""
    s = draft_with_alt(db, ALTS)
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=QUOTA_OK)
    db.respond(REFUSED[0], content=REFUSED[1])
    for i in ('K1', 'K2', 'K3', 'P1'):
        db.respond(200, content=json.dumps({'id': i}))
    assert db.one(f"select public.instagram_start_draft('{s}')") == 'P1'
    posts = photo_posts(db)
    assert [b.get('alt_text') for b in posts] == [ALTS[0], None, None, None, None]     # not offered again for the rest
    assert posts[0]['image_url'] == posts[1]['image_url'] and posts[-1]['children'] == 'K1,K2,K3'
    row = db.row(s)
    assert row['status'] == 'processing' and 'Invalid parameter alt_text' in row['note']


def test_a_photo_refused_both_ways_fails_as_before(db):
    s = draft_with_alt(db, ALTS)
    db.respond(200, content=ACCOUNTS)
    db.respond(200, content=QUOTA_OK)
    db.respond(REFUSED[0], content=REFUSED[1])
    db.respond(400, content=json.dumps({'error': {'message': 'The image could not be fetched'}}))
    assert 'The image could not be fetched' in db.err(f"select public.instagram_start_draft('{s}')")
    assert db.row(s)['status'] == 'reserved' and db.row(s)['note'] is None


def test_what_publish_py_queues_is_what_instagram_gets(db, tmp_path):
    """The bot's own insert, run as printed: quotes, maths signs, line breaks and emoji arrive untouched."""
    alt = ['It\'s a "see-saw", 90° to the left ⚖️. "Push it and it pushes back."', 'Two lines:\nK c = 4 × 2, and −1.', 'x' * 1000]
    (tmp_path / 'c.json').write_text(json.dumps({'headline': 'h', 'caption': 'cap', 'hashtags': TAGS, 'alt_text': alt}))
    p = subprocess.run([sys.executable, os.path.join(HERE, '..', '..', '..', 'pipeline', 'publish.py'), 'insert-sql',
                        '--format', 'slideshow', '--archetype', 'micro-lesson', '--topic', 't', '--content', str(tmp_path / 'c.json'),
                        '--asset-urls', *[PUB + f'slideshow/x/0{i}.jpg' for i in (1, 2, 3)]], capture_output=True, text=True)
    assert p.returncode == 0 and p.stdout.isascii(), p.stderr
    d = db.one(p.stdout.replace('returning id, status, asset_urls;', 'returning id;'))
    db.run(f"update public.outreach_drafts set status = 'approved' where id = '{d}'")
    s = db.one(reserve_draft(d))
    photo_answers(db, 'K1', 'K2', 'K3', 'P1')
    assert db.one(f"select public.instagram_start_draft('{s}')") == 'P1'
    assert [b.get('alt_text') for b in photo_posts(db)] == [*alt, None]


def test_the_file_armaan_runs_is_the_same_as_the_full_one(cluster):
    """Armaan runs 2026-12-one-bot.sql on top of the applied version: it must leave exactly what the full file has."""
    dump = ("select json_agg(pg_get_functiondef(p.oid) || coalesce(p.proacl::text, '') order by p.oid::regprocedure::text) from pg_proc p "
            "join pg_namespace n on n.oid = p.pronamespace where n.nspname in ('public', 'private', 'ig_gate')")
    before = cluster.json(dump)
    for _ in range(2):
        p = subprocess.run(['psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1', '-h', cluster.sock, '-U', 'postgres', '-d',
                            'postgres', '-f', ONE_BOT_SQL], capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
    assert cluster.json(dump) == before
    assert any('ig_photo_containers' in f and 'instagram,carousel,alt_text' in f for f in before)
    kinds = cluster.one("select pg_get_constraintdef(oid) from pg_constraint where conname = 'outreach_reels_reel_type_check'")
    assert all(f"'{k}'" in kinds for k in ('course', 'quiz', 'flashcards', 'line', 'agent', 'overview')), kinds
