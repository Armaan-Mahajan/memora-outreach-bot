"""instagram_weekly_stats.sql against a throwaway local Postgres (stubs.sql stands in for the http extension and Vault).
It only reads: every Instagram call is a GET, and no table changes. Never touches the real database."""
import json
import os

import pytest

from test_instagram_publish_sql import GRAPH, IG, IG_SQL, HERE, STUBS, YT_SQL, make_cluster

STATS_SQL = os.path.join(HERE, '..', 'instagram_weekly_stats.sql')
CALL = 'select public.instagram_weekly_stats()'


@pytest.fixture(scope='module')
def cluster():
    yield from make_cluster((STUBS, YT_SQL, IG_SQL, STATS_SQL))


@pytest.fixture
def db(cluster):
    cluster.reset()
    cluster.run(f"insert into private.ig_account (id, username) values ('{IG}', 'get_memora')")
    return cluster


def ago(db, days):
    return db.one(f"select to_char((now() - interval '{days} days') at time zone 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS\"+0000\"')")


def row(db, media, days, kind='reel', bot='outreach', no=1):
    db.run(f"insert into public.instagram_posts (bot, run_date, post_no, kind, slug, status, media_id, permalink, published_at) "
           f"values ('{bot}', current_date - {days}, {no}, '{kind}', 'slug-{media}', 'published', '{media}', "
           f"'https://www.instagram.com/p/{media}/', now() - interval '{days} days')")


def media(db, id_, days, likes=3, type_='VIDEO', caption='First line\n\nrest'):
    m = {'id': id_, 'caption': caption, 'media_type': type_, 'timestamp': ago(db, days),
         'permalink': f'https://www.instagram.com/p/{id_}/'}
    if likes is not None:
        m['like_count'] = likes
    return m


def ok(db, x):
    db.respond(200, content=json.dumps(x))


PROFILE = {'followers_count': 42, 'media_count': 9, 'id': IG}
BASIC = {'data': [{'permission': 'instagram_basic', 'status': 'granted'}]}
FULL = {'data': BASIC['data'] + [{'permission': 'instagram_manage_insights', 'status': 'granted'}]}


def test_todays_token_gives_followers_and_likes(db):
    row(db, 'M1', 2); row(db, 'M2', 9, kind='carousel')
    ok(db, PROFILE); ok(db, BASIC)
    ok(db, {'data': [media(db, 'M0', 1, likes=None, type_='IMAGE'), media(db, 'M1', 2, likes=5),
                     media(db, 'M2', 9, likes=7, type_='CAROUSEL_ALBUM'), media(db, 'OLD', 20)]})
    out = db.json(CALL)
    assert out['account'] == {'followers': 42, 'posts': 9}
    assert out['insights_available'] is False
    p = {x['media_id']: x for x in out['posts']}
    assert [x['media_id'] for x in out['posts']] == ['M0', 'M1', 'M2']          # newest first, 14 days
    assert p['M1']['week'] == 'this' and p['M2']['week'] == 'last'
    assert p['M1']['likes'] == 5 and p['M1']['bot'] == 'outreach' and p['M1']['kind'] == 'reel'
    assert p['M2']['kind'] == 'carousel'
    assert p['M0']['bot'] is None and p['M0']['kind'] == 'image' and p['M0']['likes'] is None   # by hand, likes hidden
    assert p['M1']['title'] == 'First line' and 'insights' not in p['M1']
    assert out['removed_from_profile'] == []


def test_insights_are_read_once_the_token_has_them(db):
    row(db, 'M1', 2); row(db, 'M2', 3, kind='image'); row(db, 'M3', 4, kind='carousel')
    ok(db, PROFILE); ok(db, FULL)
    ok(db, {'data': [media(db, 'M1', 2), media(db, 'M2', 3, type_='IMAGE'), media(db, 'M3', 4)]})
    ok(db, {'data': [{'name': 'views', 'values': [{'value': 100}]}, {'name': 'reach', 'total_value': {'value': 80}}]})
    ok(db, {'data': []})
    db.respond(400, content=json.dumps({'error': {'message': 'not ready'}}))
    out = db.json(CALL)
    assert out['insights_available'] is True and out['insights_not_read'] == 0
    p = {x['media_id']: x for x in out['posts']}
    assert p['M1']['insights'] == {'views': 100, 'reach': 80}
    assert p['M2']['insights'] == {} and p['M3']['insights'] == {'error': 'instagram: 400 not ready'}         # one bad post doesn't lose the rest
    uris = [r['uri'] for r in db.all_requests()]     # M3's refused call is rolled back in the stub
    assert 'ig_reels_avg_watch_time' in uris[-2] and uris[-2].startswith(f'{GRAPH}/M1/insights?metric=')
    assert uris[-1].startswith(f'{GRAPH}/M2/insights') and 'ig_reels_avg_watch_time' not in uris[-1]


def test_a_deleted_post_is_listed_as_removed(db):
    row(db, 'GONE', 2)
    ok(db, PROFILE); ok(db, BASIC); ok(db, {'data': []})
    assert [x['media_id'] for x in db.json(CALL)['removed_from_profile']] == ['GONE']


def test_follows_pages_until_14_days_are_covered(db):
    ok(db, PROFILE); ok(db, BASIC)
    ok(db, {'data': [media(db, 'M1', 2)], 'paging': {'cursors': {'after': 'QVF='}, 'next': 'x'}})
    ok(db, {'data': [media(db, 'M2', 20)], 'paging': {'cursors': {'after': 'QVG='}, 'next': 'x'}})
    assert [x['media_id'] for x in db.json(CALL)['posts']] == ['M1']
    assert db.all_requests()[-1]['uri'].endswith('&after=QVF%3D') and db.requests() == 4


def test_an_old_post_on_top_does_not_hide_the_new_ones(db):
    ok(db, PROFILE); ok(db, BASIC)
    ok(db, {'data': [media(db, 'PINNED', 60), media(db, 'M1', 2)]})
    assert [x['media_id'] for x in db.json(CALL)['posts']] == ['M1']


def test_a_blocked_api_is_reported_not_raised(db):
    row(db, 'M1', 2)
    for _ in range(3):
        db.respond(400, content=json.dumps({'error': {'message': 'API access blocked.'}}))
    out = db.json(CALL)
    err = {'error': 'instagram: 400 API access blocked.'}
    assert out['account'] == err and out['posts'] == err and out['insights_available'] is False
    assert out['removed_from_profile'] is None          # unknown, not "all deleted"


def test_only_reads_and_never_returns_the_token(db):
    row(db, 'M1', 2)
    before = db.json('select json_agg(p) from public.instagram_posts p')
    ok(db, PROFILE); ok(db, FULL); ok(db, {'data': [media(db, 'M1', 2)]}); ok(db, {'data': []})
    tok = db.one('select private.ig_access_token()')
    assert tok and tok not in db.one(CALL)
    assert {r['method'] for r in db.all_requests()} == {'GET'}
    assert db.json('select json_agg(p) from public.instagram_posts p') == before


def test_only_service_role_executes(db):
    for f in ('public.instagram_weekly_stats()', 'private.ig_try_get(text, text)'):
        for role in ('anon', 'authenticated'):
            assert db.one(f"select has_function_privilege('{role}', '{f}', 'EXECUTE')") == 'f', f
    assert db.one("select has_function_privilege('service_role', 'public.instagram_weekly_stats()', 'EXECUTE')") == 't'
