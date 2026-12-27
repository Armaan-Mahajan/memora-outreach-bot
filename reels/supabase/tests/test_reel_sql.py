"""reel_sql.py's statements, run as printed on the real table's shape in a throwaway Postgres: before and after Armaan has run
2026-12-one-bot.sql, so a run works either way. And the runbook's own SELECTs, whose rows history.py reads."""
import json, os, re, subprocess, sys
from pathlib import Path
import pytest
from test_instagram_publish_sql import IG_SQL, ONE_BOT_SQL, STUBS, YT_SQL, make_cluster, reserve
HERE = Path(__file__).parent; PLAN = HERE.parents[1] / 'plan'; RUNBOOK = HERE.parents[1] / 'REELS-RUNBOOK.md'
TABLE = """drop table if exists public.outreach_reels; create table public.outreach_reels (id uuid primary key default gen_random_uuid(), run_date date not null, reel_no smallint not null check (reel_no between 1 and 9),
  file_name text not null, slug text not null, reel_type text not null constraint outreach_reels_reel_type_check check (reel_type = any (array['agent','quiz','flashcards','autopilot','overview','adaptive'])),
  topic text, topic_subject text, topic_level text, voice text, hook text, format_summary text, vo_text text not null, seconds numeric, status text not null default 'sent' check (status in ('sent','approved','rejected')),
  caption text, hashtags text[] not null default '{}', decided_at timestamptz, created_at timestamptz not null default now(), platforms jsonb check (platforms is null or jsonb_typeof(platforms) = 'object'),
  timeline jsonb check (timeline is null or jsonb_typeof(timeline) = 'object'), unique (run_date, reel_no));
alter table public.teaching_posts add column if not exists title text, add column if not exists shape text, add column if not exists subject text, add column if not exists level text, add column if not exists created_at timestamptz default now();
alter table public.outreach_drafts add column if not exists created_at timestamptz default now();"""
D = '2031-02-03'; TAGS = ['#physics', '#studytok', '#space', '#learn', '#memora']


def row(n, kind, feature=None, **more):
    return {'n': n, 'reel': f'r{n}-x', 'kind': kind, 'feature': feature, 'shape': 'puzzle', 'track': 'Orbit', 'topic': {'slug': f'topic-{n}', 'topic': 'T', 'subject': 'Physics', 'level': 'upper'}, 'hook': "It's $1 — \"free\" 🚀",
            'voice': 'Jack John', 'tone': 'conversational', 'seconds': 36.5, 'words': 100, 'shots': 12, 'files': {'reel': f'{D}-reel {n}.mp4'}, 'ok': True, 'script': "Don't look down. $rp$ It's 90 % — no; more.",
            'alt_text': ['A cover.', 'Slide “two”.', 'The end.'], 'timeline': {'kind': kind, 'feature': feature, 'track': 'Orbit', 'shape': 'puzzle', 'seconds': 36.5, 'lines': [{'id': 'hook', 'at': .1, 'dur': 2., 'text': "Don't."}], 'scenes': []}, **more}


SUMMARY = {'date': D, 'reels': [row(1, 'line'), row(2, 'app', 'course'), row(3, 'line'), row(4, 'app', 'quiz')]}


def said(n, **more):
    return {'reel_no': n, 'instagram': {'cover_title': 'T', 'caption': "It's falling.\n\nLink in bio. 🚀", 'hashtags': TAGS}, 'carousel': {'caption': 'Swipe for the reason.\n\nLink in bio.', 'hashtags': TAGS},
            'youtube': {'title': 'T #shorts', 'description': 'D', 'hashtags': ['#a', '#b', '#memora'], 'tags': ['a', 'memora']}, **more}


@pytest.fixture(scope='module', params=['as it is today', 'after the change'])
def db(request):
    for c in make_cluster((STUBS, YT_SQL, IG_SQL)):
        c.run(TABLE); c.changed = request.param == 'after the change'
        if c.changed: assert subprocess.run(['psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1', '-h', c.sock, '-U', 'postgres', '-d', 'postgres', '-f', ONE_BOT_SQL], capture_output=True).returncode == 0
        yield c


def tool(tmp, *a):
    (tmp / 'summary.json').write_text(json.dumps(SUMMARY)); p = subprocess.run([sys.executable, str(PLAN / 'reel_sql.py'), *map(str, a)], capture_output=True, text=True); return p


def sent(db, tmp): p = tool(tmp, 'sent', tmp / 'summary.json'); assert p.returncode == 0 and p.stdout.isascii() and '\\' not in p.stdout, p.stderr; db.run('truncate public.outreach_reels; ' + p.stdout)
def judged(tmp, V, summary='summary.json'): (tmp / 'v.json').write_text(json.dumps(V)); return tool(tmp, 'verdict', D, tmp / 'v.json', tmp / summary)


def test_every_reel_is_recorded_whatever_the_table_takes(db, tmp_path):
    sent(db, tmp_path); got = db.json("select json_agg(to_jsonb(r) order by reel_no) from public.outreach_reels r"); assert [g['reel_type'] for g in got] == (['line', 'course', 'line', 'quiz'] if db.changed else ['overview', 'agent', 'overview', 'quiz'])
    g = got[0]; assert (g['hook'], g['vo_text'], float(g['seconds']), g['status'], g['file_name'], g['topic'], g['format_summary'][:8]) == (SUMMARY['reels'][0]['hook'], SUMMARY['reels'][0]['script'], 36.5, 'sent', f'{D}-reel 1.mp4', 'topic-1', '[puzzle]')
    assert [x['timeline'] for x in got] == [r['timeline'] for r in SUMMARY['reels']]


def test_recording_again_replaces_and_forgets_the_verdict(db, tmp_path):
    sent(db, tmp_path); db.run(judged(tmp_path, {'approved': [said(1)], 'rejected': [2, 3, 4]}).stdout); db.run(tool(tmp_path, 'sent', tmp_path / 'summary.json').stdout)
    assert db.json("select json_agg(json_build_array(status, caption, platforms)) from public.outreach_reels") == [['sent', None, None]] * 4


def test_the_verdict_holds_every_text(db, tmp_path):
    sent(db, tmp_path); p = judged(tmp_path, {'approved': [said(1), said(2, carousel=None)], 'rejected': [3, 4]}); assert p.returncode == 0 and p.stdout.isascii(), p.stderr; db.run(p.stdout)
    a, b, c, _ = db.json("select json_agg(to_jsonb(r) order by reel_no) from public.outreach_reels r"); assert (a['status'], a['caption'], a['hashtags']) == ('approved', said(1)['instagram']['caption'], TAGS) and a['decided_at']
    assert a['platforms'] == {'instagram': {**said(1)['instagram'], 'carousel': {**said(1)['carousel'], 'alt_text': SUMMARY['reels'][0]['alt_text']}}, 'youtube': said(1)['youtube']}
    assert b['status'] == 'approved' and 'carousel' not in b['platforms']['instagram'] and (c['status'], c['caption'], c['platforms']) == ('rejected', None, None)


def test_the_approved_carousel_can_be_reserved_once_the_change_is_in(db, tmp_path):
    sent(db, tmp_path); db.run(judged(tmp_path, {'approved': [said(1), said(2, carousel=None)], 'rejected': [3, 4]}).stdout); q = lambda n: reserve(date=D, no=n, kind='carousel')
    assert db.one(reserve(date=D, no=1)) and 'not approved as a carousel' in db.err(q(2)) and len(db.one(q(1))) == 36; db.run('truncate public.instagram_posts')


@pytest.mark.parametrize('change, says', [({'carousel': 'gone'}, 'or null'), ({'carousel': {'caption': "It's falling.\n\nOther.", 'hashtags': TAGS}}, 'same line'), ({'carousel': {'caption': 'x', 'hashtags': TAGS[:4]}}, 'exactly 5'),
                                          ({'instagram': {**said(1)['instagram'], 'hashtags': TAGS[::-1]}}, '#memora'), ({'youtube': {}}, 'youtube.title'), ({'instagram': {}}, 'caption')])
def test_a_verdict_with_something_missing_is_not_printed(tmp_path, change, says):
    v = {**said(1), **change}
    if v['carousel'] == 'gone': del v['carousel']
    p = judged(tmp_path, {'approved': [v]}); assert p.returncode and not p.stdout and says in p.stderr


def test_without_the_summary_the_carousel_has_no_alt_texts(tmp_path):
    p = judged(tmp_path, {'approved': [said(1)]}, 'gone.json'); assert p.returncode == 0 and 'no alt texts' in p.stderr and 'alt_text' not in p.stdout


def test_the_runbooks_own_selects_feed_the_picker(db, tmp_path):
    """stage 3 as the bot does it: the three SELECTs as they stand in the runbook, their answers saved, history.py assign on them"""
    book = RUNBOOK.read_text(encoding='utf-8'); stage = book[book.index('### 3. Today'):book.index('### 4. ')]; selects = re.findall(r'```sql\n(.*?);\n```', stage, re.S); names = re.findall(r'as `~/reels-run/history/(\w+)\.json`', stage)
    assert len(selects) == 3 and names == ['reels', 'teaching', 'drafts']; sent(db, tmp_path); topics = json.loads((PLAN.parents[1] / 'topics.json').read_text())['topics']; reel = [t for t in topics if t.get('reel')]; first = reel[0]
    db.run(f"update public.outreach_reels set run_date = current_date, topic = '{first['slug']}' where reel_no = 1; insert into public.outreach_reels (run_date, reel_no, file_name, slug, reel_type, topic, vo_text, status, created_at) values (current_date - 200, 9, 'x.mp4', 'old', 'agent', 'old-one', 'An old script', 'rejected', now() - interval '200 days')")
    try:
        for q, n in zip(selects, names):
            rows = db.json(f'select coalesce(json_agg(t), \'[]\'::json) from ({q}) t'); (tmp_path / f'{n}.json').write_text(json.dumps(rows))
        got = {r['slug']: r for r in json.loads((tmp_path / 'reels.json').read_text())}; assert got['r1-x']['vo_text'] == SUMMARY['reels'][0]['script'] and got['r1-x']['track'] == 'Orbit' and got['old']['vo_text'] is None
        a = [sys.executable, str(PLAN / 'history.py'), 'assign', *(x for n in names for x in (f'--{n}', str(tmp_path / f'{n}.json'))), '--topics', str(PLAN.parents[1] / 'topics.json'), '--date', '2031-02-04']
        p = subprocess.run(a, capture_output=True, text=True); assert p.returncode == 0, p.stderr + p.stdout[-600:]; day = json.loads(p.stdout)
        assert [r['kind'] for r in day['reels']] == ['line', 'app', 'line', 'app'] and len({r['topic']['slug'] for r in day['reels']}) == 4 and not day['problems']; assert day['recent']
    finally: db.run('truncate public.outreach_reels')
