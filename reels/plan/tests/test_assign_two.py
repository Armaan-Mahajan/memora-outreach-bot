"""history.py: a day is one story reel and one education reel (Armaan, 30 December 2026). The bot picks among three topics for each."""
import json, subprocess, sys
from pathlib import Path
import pytest
HERE = Path(__file__).parent; TOOL = HERE.parent / 'history.py'; REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
DAY = '2027-01-10'
def T(slug, subject='Physics', **more): return {'subject': subject, 'topic': slug.replace('-', ' '), 'slug': slug, 'level': 'both', 'reel': True, 'prefer': 'line', 'claim': 'c', **more}
ASK = dict(ask='Why is that?')
LIST = [T('ship', people=True), T('sled', people=True), T('dice', 'Math', people=True), T('rust', 'Chemistry', people=True), T('horn', 'Math'), T('salts', 'Chemistry'),
        T('sky', **ASK), T('zero', 'Math', **ASK), T('soap', 'Chemistry', **ASK), T('rails', people=True, twins=['wheels'], **ASK), T('wheels', twins=['rails'], **ASK), T('pi', 'Math', **ASK)]
USED = lambda topic, day, status='approved', **more: {'run_date': day, 'topic': topic, 'status': status, **more}


def run(tmp, reels=(), topics=LIST, date=DAY, code=0, extra=()):
    (tmp / 'reels.json').write_text(json.dumps(list(reels))); (tmp / 'topics.json').write_text(json.dumps({'topics': topics}))
    p = subprocess.run([sys.executable, str(TOOL), 'assign', '--reels', str(tmp / 'reels.json'), '--topics', str(tmp / 'topics.json'), '--date', date, *extra], capture_output=True, text=True); assert p.returncode == code, p.stderr
    return json.loads(p.stdout)


names = lambda r: [t['slug'] for t in r['choices']]


def test_a_day_is_a_story_and_an_education_reel(tmp_path):
    a = run(tmp_path); assert [(r['reel_no'], r['kind'], r['slug_prefix']) for r in a['reels']] == [(1, 'story', 'r1-'), (2, 'education', 'r2-')] and a['post_order'] == [1, 2] and not a['problems']
    assert len({r['track'] for r in a['reels']}) == 2



def test_both_kinds_get_every_song(tmp_path):
    """four songs and two reels a day: taken in a fixed order, a story would only ever have the same two"""
    import datetime as dt; rows, day, had = [], dt.date(2027, 1, 10), {'story': [], 'education': []}
    for _ in range(12):
        a = run(tmp_path, reels=rows, date=str(day))['reels']; assert a[0]['track'] != a[1]['track']
        for r in a: had[r['kind']].append(r['track']); rows.append(USED(f'{r["kind"]}-{day}', str(day), 'sent', reel_no=r['reel_no'], track=r['track']))
        day += dt.timedelta(1)
    songs = set(json.loads((REPO / 'reels/sound/tracks/tracks.json').read_text())); both = list(zip(*had.values()))
    assert all(set(h[i:i + 4]) == songs for h in had.values() for i in range(0, 12, 4)) and not any(set(a) & set(b) for a, b in zip(both, both[1:])), had


def test_three_topics_to_choose_from(tmp_path):
    story, edu = run(tmp_path)['reels']; assert len(story['choices']) == len(edu['choices']) == 3
    assert {t['subject'] for t in story['choices']} == {t['subject'] for t in edu['choices']} == {'Math', 'Physics', 'Chemistry'}
    by = {t['slug']: t for t in LIST}; assert all(by[s].get('people') for s in names(story)) and all(t['ask'] for t in edu['choices'])


def test_an_education_reel_needs_a_question(tmp_path):
    a = run(tmp_path, topics=[t for t in LIST if not t.get('ask')], code=1); assert not a['reels'][1]['choices'] and any('education' in p and 'ask' in p for p in a['problems'])


@pytest.mark.parametrize('date', [f'2027-01-{d:02}' for d in range(10, 16)])
def test_the_two_never_offer_the_same_thing(tmp_path, date):
    a, b = (set(names(r)) for r in run(tmp_path, date=date)['reels']); assert not a & b and not ({'rails', 'wheels'} <= a | b)


def test_what_was_made_is_not_offered_again(tmp_path):
    a = run(tmp_path, reels=[USED('ship', '2027-01-01'), USED('rails', '2026-12-20'), USED('zero', '2027-01-05', 'rejected')]); every = {s for r in a['reels'] for s in names(r)}; assert not every & {'ship', 'rails', 'wheels', 'zero'}


def test_topics_from_popular_videos_are_offered_first(tmp_path):
    new = [T('sauna', research='2027-01-03', **ASK), T('comet', research='2027-01-03')]; a = run(tmp_path, topics=LIST + new); s, e = a['reels']; assert names(s)[0] == 'comet' and names(e)[0] == 'sauna'


def test_how_the_last_reels_were_told(tmp_path):
    a = run(tmp_path, reels=[USED('x', '2027-01-02', format_summary='[story] told: Two cooks blame each other in letters | Rockets, 30 shots', hook='h')]); r = a['recent'][0]; assert r['told'] == 'Two cooks blame each other in letters' and r['shape'] == 'story'


def test_a_second_run_counts_on(tmp_path): assert [r['reel_no'] for r in run(tmp_path, reels=[USED('q', DAY, 'sent', reel_no=1), USED('w', DAY, 'sent', reel_no=2)])['reels']] == [3, 4]
def test_one_kind_alone(tmp_path): assert [r['kind'] for r in run(tmp_path, extra=['--kinds', 'education'])['reels']] == ['education']


def plan_for(r, **k): return {'slug': r['slug_prefix'] + 'x', 'kind': r['kind'], 'track': r['track'], 'topic': {'slug': r['choices'][1]['slug']}, 'hook': 'A ship with a nose', 'told': 'A bet at sea that goes wrong twice for both of them', 'vo': {'lines': [{'id': 'a', 'text': '[excited] Nobody ever saw this coming today.'}]}, **k}
def check(tmp, a, p):
    (tmp / 'p').mkdir(exist_ok=True); (tmp / 'p/plan.json').write_text(json.dumps(p)); (tmp / 'a.json').write_text(json.dumps(a)); r = subprocess.run([sys.executable, str(TOOL), 'check-plan', str(tmp / 'p'), str(tmp / 'a.json')], capture_output=True, text=True); return r.returncode, r.stdout


def test_a_plan_takes_one_of_the_three(tmp_path):
    a = run(tmp_path); r = a['reels'][0]; assert check(tmp_path, a, plan_for(r)) [0] == 0
    code, out = check(tmp_path, a, plan_for(r, topic={'slug': 'pi'})); assert code == 1 and r['choices'][0]['slug'] in out
    for k, v, says in (('kind', 'line', 'story'), ('track', 'nothing', r['track'])): code, out = check(tmp_path, a, plan_for(r, **{k: v})); assert code == 1 and says in out


def test_no_two_reels_in_a_month_are_told_the_same_way(tmp_path):
    row = lambda day: USED('x', day, 'sent', format_summary='[story] told: A bet at sea that goes wrong for both | Rockets, 30 shots', vo_text='something else entirely')
    a = run(tmp_path, reels=[row('2027-01-01')]); code, out = check(tmp_path, a, plan_for(a['reels'][0])); assert code == 1 and 'told' in out
    a = run(tmp_path, reels=[row('2026-11-01')]); assert check(tmp_path, a, plan_for(a['reels'][0]))[0] == 0


def test_a_new_rival_every_time(tmp_path):
    a = run(tmp_path, reels=[USED('x', '2027-01-01', 'sent', vo_text='The captain laughs. "Never on my ship!"')]); code, out = check(tmp_path, a, plan_for(a['reels'][0], cast={'hero': {}, 'captain': {}})); assert code == 1 and 'captain' in out


def test_the_real_list_lasts(tmp_path):
    L = json.loads((REPO / 'topics.json').read_text())['topics']; R = [t for t in L if t.get('reel')]; assert sum(bool(t.get('ask')) for t in R) >= 150 and all(t['ask'].endswith('?') and len(t['ask'].split()) >= 4 for t in R if t.get('ask'))
    import datetime as dt; rows, day = [], dt.date(2027, 1, 10)
    for i in range(60):                                      # two months, always the first choice, everything approved
        a = run(tmp_path, reels=rows, topics=L, date=str(day)); assert all(len(r['choices']) == 3 for r in a['reels']), day
        rows += [USED(r['choices'][i % 3]['slug'], str(day), reel_no=r['reel_no'], track=r['track']) for r in a['reels']]; day += dt.timedelta(1)
    assert len({r['topic'] for r in rows}) == 120


def test_questions_from_a_lesson_come_after_those_people_wonder_about(tmp_path):
    """'questions which no one really knows the answer to but maybe thought to question' (Armaan, 30 December 2026)"""
    topics = [T(f'lesson{i}', s, lesson=True, **ASK) for i, s in enumerate(('Physics', 'Math', 'Chemistry'))] + [T(f'wonder{i}', 'Physics', **ASK) for i in range(2)] + [t for t in LIST if not t.get('ask')]
    got = names(run(tmp_path, topics=topics)['reels'][1]); assert set(got[:2]) == {'wonder0', 'wonder1'} and got[2].startswith('lesson')


def test_an_education_reel_gets_what_can_be_built(tmp_path):
    """blocks, shapes and equations, as in the quadratic formula reel (Armaan, 30 December 2026: "use that only"); what popular videos show still goes first"""
    topics = [T(f'wonder{i}', s, **ASK) for i, s in enumerate(('Physics', 'Math', 'Chemistry'))] + [T('built', 'Math', build=True, lesson=True, **ASK), T('new', 'Physics', research='2027-01-09', **ASK)] + [t for t in LIST if not t.get('ask')]
    assert names(run(tmp_path, topics=topics)['reels'][1])[:2] == ['new', 'built']


def test_what_the_examples_show_is_not_made_again(tmp_path):
    offered = lambda slug: slug in {s for r in run(tmp_path, topics=LIST + [T(slug, people=True, research='2027-01-09', **ASK)])['reels'] for s in names(r)}
    assert offered('some-other-train') and not offered('quadratic-formula-derivation')
