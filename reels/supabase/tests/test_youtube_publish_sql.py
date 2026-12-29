"""youtube_publish.sql against a throwaway local Postgres, with stubs.sql standing in for the http extension, Vault and
youtube_uploads(). Skipped when no Postgres binaries are installed. Never touches the real database."""
import glob
import json
import os
import shutil
import subprocess
import tempfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SQL = os.path.join(HERE, '..', 'youtube_publish.sql')
STUBS = os.path.join(HERE, 'stubs.sql')
BINS = sorted(glob.glob('/usr/lib/postgresql/*/bin'))

VID = 'abcdefghijk'          # 11-character YouTube ids
VID2 = 'bcdefghijkl'
VID3 = 'cdefghijklm'


def lit(s):
    """A dollar-quoted SQL literal."""
    assert '$q$' not in s
    return '$q$' + s + '$q$'


class DB:
    def __init__(self, sock):
        self.sock = sock

    def run(self, sql, check=True):
        p = subprocess.run(['psql', '-X', '-A', '-t', '-q', '-v', 'ON_ERROR_STOP=1', '-h', self.sock, '-U', 'postgres',
                            '-d', 'postgres', '-c', sql], capture_output=True, text=True)
        if check and p.returncode:
            raise AssertionError(p.stderr)
        return p

    def one(self, sql):
        return self.run(sql).stdout.strip()

    def json(self, sql):
        out = self.one(sql)
        return json.loads(out) if out else None

    def err(self, sql):
        p = self.run(sql, check=False)
        assert p.returncode != 0, 'expected an error, got: ' + p.stdout
        return p.stderr

    def respond(self, status, headers=None, content=''):
        hs = ', '.join(f"extensions.http_header({lit(k)}, {lit(v)})" for k, v in (headers or {}).items())
        arr = f"array[{hs}]::extensions.http_header[]" if hs else "array[]::extensions.http_header[]"
        self.run(f"insert into stub.responses (resp) values "
                 f"(row({status}, 'application/json', {arr}, {lit(content)})::extensions.http_response)")

    def requests(self):
        return int(self.one("select count(*) from stub.requests"))

    def last_request(self):
        row = self.json("select json_build_object('method', (req).method, 'uri', (req).uri, 'content', (req).content, "
                        "'headers', (select json_object_agg(h.field, h.value) from unnest((req).headers) h)) "
                        "from stub.requests order by id desc limit 1")
        return Req(row)

    def uploads(self, videos):
        self.run("delete from stub.uploads")
        self.run(f"insert into stub.uploads values ({lit(json.dumps({'videos': videos}))}::jsonb)")

    def reset(self):
        self.run("truncate stub.requests, stub.responses, stub.uploads, public.youtube_publish_queue, "
                 "public.teaching_posts restart identity")


class Req:
    def __init__(self, row):
        self.method, self.uri, self.content = row['method'], row['uri'], row['content']
        self.headers = row['headers'] or {}

    def header(self, name):
        return next((v for k, v in self.headers.items() if k.lower() == name.lower()), None)


@pytest.fixture(scope='module')
def cluster():
    if not BINS or not shutil.which('psql'):
        pytest.skip('no local Postgres')
    bin_ = BINS[-1]
    tmp = tempfile.mkdtemp(prefix='ytpub-')
    data, sock = os.path.join(tmp, 'data'), os.path.join(tmp, 'sock')
    os.makedirs(sock)
    as_pg = ['runuser', '-u', 'postgres', '--'] if os.geteuid() == 0 else []
    if as_pg:
        shutil.chown(tmp, 'postgres'); shutil.chown(sock, 'postgres')
    subprocess.run(as_pg + [f'{bin_}/initdb', '-D', data, '-U', 'postgres', '-A', 'trust'], check=True,
                   capture_output=True)
    subprocess.run(as_pg + [f'{bin_}/pg_ctl', '-D', data, '-w', '-l', os.path.join(tmp, 'log'),
                            '-o', f"-k {sock} -c listen_addresses=''", 'start'], check=True, capture_output=True)
    db = DB(sock)
    try:
        for f in (STUBS, SQL):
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


def start(db, meta, bot='outreach', date='2026-12-20', post=1, size=17638750):
    return f"select public.youtube_start_upload({lit(json.dumps(meta))}::jsonb, {size}, '{bot}', '{date}', {post})"


GOOD = {'title': 'Orbit is falling #shorts #physics', 'description': 'Two lines.\n\nthe-memora.com', 'tags': 'orbits, memora'}


def test_start_upload_sends_fixed_fields_and_returns_location(db):
    db.respond(200, headers={'Location': 'https://www.googleapis.com/upload/youtube/v3/videos?upload_id=XYZ'})
    meta = {'title': "It's 8 km/s #shorts", 'description': 'Line one\nLine two \U0001F642', 'tags': 'orbits, memora',
            'status': {'privacyStatus': 'public'},
            'contentDetails': {'contentRating': {'ytRating': 'ytAgeRestricted'}}}
    url = db.one(start(db, meta))
    assert url.endswith('upload_id=XYZ')
    req = db.last_request()
    assert req.method == 'POST' and 'uploadType=resumable' in req.uri and 'part=snippet,status' in req.uri
    assert req.header('Authorization') == 'Bearer TOKEN'
    assert req.header('X-Upload-Content-Length') == '17638750' and req.header('X-Upload-Content-Type') == 'video/mp4'
    body = json.loads(req.content)
    # containsSyntheticMedia: the runbooks' standing rule, 'altered or synthetic content' = yes (AI voice)
    assert body['status'] == {'privacyStatus': 'public', 'selfDeclaredMadeForKids': False,
                              'containsSyntheticMedia': True}
    assert 'contentDetails' not in body
    assert body['snippet'] == {'title': "It's 8 km/s #shorts", 'description': 'Line one\nLine two \U0001F642',
                               'tags': ['orbits', 'memora'], 'categoryId': '27', 'defaultLanguage': 'en',
                               'defaultAudioLanguage': 'en'}


def test_start_upload_takes_tags_as_a_list_too(db):
    db.respond(200, headers={'location': 'https://www.googleapis.com/upload/youtube/v3/videos?upload_id=Q'})
    db.one(start(db, dict(GOOD, tags=[' orbits ', 'memora', ''])))
    assert json.loads(db.last_request().content)['snippet']['tags'] == ['orbits', 'memora']


@pytest.mark.parametrize('meta, field', [
    (dict(GOOD, title='a <b> title'), 'title'),
    (dict(GOOD, description='see <this>'), 'description'),
    (dict(GOOD, title='x' * 101), 'title'),
    (dict(GOOD, title='  '), 'title'),
    (dict(GOOD, description='y' * 5001), 'description'),
    (dict(GOOD, tags=', '.join(['tag%03d' % i for i in range(80)])), 'tags'),
])
def test_start_upload_refuses_bad_text(db, meta, field):
    assert field in db.err(start(db, meta))
    assert db.requests() == 0


def test_start_upload_refuses_bad_size_and_bot(db):
    assert 'bytes' in db.err(start(db, GOOD, size=0))
    assert 'bot' in db.err(start(db, GOOD, bot='other'))
    assert db.requests() == 0


def test_start_upload_refuses_a_post_already_queued(db):
    db.run(f"select public.youtube_queue_add('{VID}', 'outreach', '2026-12-20', 1, 'r1', null, 'T', null)")
    assert f'already uploaded: {VID}' in db.err(start(db, GOOD))
    assert db.requests() == 0


def test_start_upload_reports_youtube_error(db):
    db.respond(403, content=json.dumps({'error': {'message': 'quotaExceeded'}}))
    e = db.err(start(db, GOOD))
    assert 'HTTP 403' in e and 'quotaExceeded' in e


def test_start_upload_needs_a_location(db):
    db.respond(200)
    assert 'no upload URL' in db.err(start(db, GOOD))


def test_queue_add_is_idempotent_on_video_id(db):
    a = db.json(f"select public.youtube_queue_add('{VID}', 'teaching', '2026-12-20', 2, 'horn', 'gabriels-horn', "
                f"{lit(chr(39) + 's horn')}, '{VID2}')")
    b = db.json(f"select public.youtube_queue_add('{VID}', 'teaching', '2026-12-20', 2, 'horn', 'gabriels-horn', "
                f"'other', null)")
    assert a == b and a['status'] == 'waiting' and a['related_video_id'] == VID2 and a['title'] == "'s horn"
    assert db.one('select count(*) from public.youtube_publish_queue') == '1'


def test_queue_add_refuses_bad_ids(db):
    assert 'video id' in db.err("select public.youtube_queue_add('nope', 'outreach', '2026-12-20', 1, 's', null, 'T', null)")
    assert 'video id' in db.err(f"select public.youtube_queue_add('{VID}', 'outreach', '2026-12-20', 1, 's', null, 'T', 'x;y')")


def test_video_state_maps_fields(db):
    item = {'id': VID, 'snippet': {'title': 'T'},
            'status': {'uploadStatus': 'processed', 'privacyStatus': 'private', 'rejectionReason': None,
                       'madeForKids': False},
            'processingDetails': {'processingStatus': 'succeeded'}, 'contentDetails': {'licensedContent': False}}
    db.respond(200, content=json.dumps({'items': [item]}))
    out = db.json(f"select public.youtube_video_state(array['{VID}', '{VID2}'])")
    uri = db.last_request().uri
    assert 'part=snippet,status,processingDetails,contentDetails' in uri and f'id={VID},{VID2}' in uri
    assert out[0] == {'video': VID, 'title': 'T', 'upload_status': 'processed', 'failure_reason': None,
                      'rejection_reason': None, 'processing_status': 'succeeded', 'privacy': 'private',
                      'licensed': False, 'made_for_kids': False}
    assert out[1] == {'video': VID2, 'missing': True}


def test_video_state_refuses_bad_ids(db):
    assert 'video id' in db.err("select public.youtube_video_state(array['abc&part=x'])")
    assert db.requests() == 0


def up(v, privacy, dur, when, title='t'):
    return {'video': v, 'title': title, 'published': when, 'duration': dur, 'privacy': privacy}


def test_latest_public_short_skips_private_long_and_excluded(db):
    db.uploads([up('ppppppppppp', 'private', 'PT40S', '2026-12-19T10:00:00Z'),
                up('lllllllllll', 'public', 'PT4M', '2026-12-19T09:00:00Z'),
                up(VID, 'public', 'PT30S', '2026-12-19T08:00:00Z'),
                up(VID2, 'public', 'PT45S', '2026-12-18T08:00:00Z', 'the one'),
                up(VID3, 'public', 'PT1M10S', '2026-12-17T08:00:00Z')])
    assert db.json(f"select public.youtube_latest_public_short('{VID}')") == \
        {'video': VID2, 'title': 'the one', 'published': '2026-12-18T08:00:00Z'}


def test_latest_public_short_counts_three_minutes_as_a_short(db):
    db.uploads([up(VID3, 'public', 'PT3M', '2026-12-19T08:00:00Z'), up(VID2, 'public', 'PT3M1S', '2026-12-20T08:00:00Z')])
    assert db.json(f"select public.youtube_latest_public_short('{VID}')")['video'] == VID3


def test_latest_public_short_is_null_when_none(db):
    db.uploads([up(VID, 'public', 'PT30S', '2026-12-19T08:00:00Z')])
    assert db.json(f"select public.youtube_latest_public_short('{VID}')") is None


def test_series_previous_prefers_queue_then_recorded_title(db):
    db.uploads([up(VID3, 'public', 'PT50S', '2026-12-10T08:00:00Z', 'Koch #shorts #maths')])
    db.run("insert into public.teaching_posts (run_date, post_no, slug, topic_slug, status, platforms) values "
           "('2026-12-09', 1, 'koch-snowflake', 'koch-snowflake', 'approved', "
           "'{\"youtube\": {\"title\": \"Koch #shorts #maths\"}}')")
    assert db.one("select public.youtube_series_previous('koch-snowflake')") == VID3
    db.run(f"select public.youtube_queue_add('{VID}', 'teaching', '2026-12-21', 1, 'koch-snowflake', 'koch-snowflake', 'K', null)")
    assert db.one("select public.youtube_series_previous('koch-snowflake')") == VID
    assert db.one("select public.youtube_series_previous('gabriels-horn')") == ''
    assert db.one("select public.youtube_series_previous(null)") == ''


def test_queue_mark_sets_status_and_time(db):
    db.run(f"select public.youtube_queue_add('{VID}', 'outreach', '2026-12-20', 1, 's', null, 'T', null)")
    row = db.json(f"select public.youtube_queue_mark('{VID}', 'public', {lit(chr(39) + 'done')})")
    assert row['status'] == 'public' and row['note'] == "'done" and row['published_at']
    row = db.json(f"select public.youtube_queue_mark('{VID}', 'stuck', 'checks flagged')")
    assert row['status'] == 'stuck'


def test_marking_a_public_short_again_keeps_the_time_it_went_out(db):
    """/publish-shorts finishes Shorts that are public already: that isn't a second publishing"""
    db.run(f"select public.youtube_queue_add('{VID}', 'outreach', '2026-12-20', 1, 's', null, 'T', null)")
    first = db.json(f"select public.youtube_queue_mark('{VID}', 'public', 'went up public')")
    again = db.json(f"select public.youtube_queue_mark('{VID}', 'public', 'The one before')")
    assert again['published_at'] == first['published_at'] and again['note'] == 'The one before'


def test_queue_mark_rejects_unknown_status_and_unknown_video(db):
    db.run(f"select public.youtube_queue_add('{VID}', 'outreach', '2026-12-20', 1, 's', null, 'T', null)")
    assert 'status' in db.err(f"select public.youtube_queue_mark('{VID}', 'live', null)")
    assert 'not on the waiting list' in db.err(f"select public.youtube_queue_mark('{VID2}', 'public', null)")


FUNCS = ['public.youtube_start_upload(jsonb, bigint, text, date, integer)',
         'public.youtube_queue_add(text, text, date, integer, text, text, text, text)',
         'public.youtube_video_state(text[])', 'public.youtube_latest_public_short(text)',
         'public.youtube_series_previous(text)', 'public.youtube_queue_mark(text, text, text)']


@pytest.mark.parametrize('fn', FUNCS)
def test_functions_are_service_role_only(db, fn):
    for role in ('anon', 'authenticated', 'public'):
        assert db.one(f"select has_function_privilege('{role}', '{fn}', 'execute')") == 'f', role
    assert db.one(f"select has_function_privilege('service_role', '{fn}', 'execute')") == 't'
    assert db.one(f"select prosecdef from pg_proc where oid = '{fn}'::regprocedure") == 't'


def test_queue_table_is_closed_to_anon(db):
    for role in ('anon', 'authenticated'):
        assert db.one(f"select has_table_privilege('{role}', 'public.youtube_publish_queue', 'select')") == 'f'
    assert db.one("select relrowsecurity from pg_class where oid = 'public.youtube_publish_queue'::regclass") == 't'


def test_publish_shorts_never_links_to_a_short_from_the_deleted_channel(db):
    """the channel changed on 29 December 2026: a Short put on the list before that is gone, so it is no Short "posted before" (nor one to finish)"""
    skill = open(os.path.join(HERE, '..', '..', '..', '.claude', 'skills', 'publish-shorts', 'SKILL.md'), encoding='utf-8').read()
    sql = skill.split('## Read the list')[1].split('```sql')[1].split('```')[0].strip().rstrip(';')
    db.run("delete from public.youtube_publish_queue")
    for n, (vid, status, note, at) in enumerate((('oldchannel1', 'public', 'x', '2026-12-28 08:05+00'), ('oldchannel2', 'waiting', None, '2026-12-28 09:05+00'),
                                                 ('newchannel1', 'public', 'went up public', '2026-12-30 08:00+00'), ('newchannel2', 'public', 'went up public', '2026-12-30 12:45+00')), 1):
        db.run(f"insert into public.youtube_publish_queue (video_id, bot, run_date, post_no, slug, title, status, note, queued_at) "
               f"values ({lit(vid)}, 'outreach', '2026-12-{20 + n}', {n}, 's', {lit('T ' + vid)}, {lit(status)}, {lit(note) if note else 'null'}, {lit(at)})")
    rows = db.json(f"select json_agg(l) from ({sql}) l")
    assert [(r['video_id'], r['posted_before']) for r in rows] == [('newchannel1', None), ('newchannel2', 'newchannel1 T newchannel1')]
