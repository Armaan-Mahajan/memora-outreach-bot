"""history.py assign for teach reels: features rotate, subjects differ, only "reel" topics, never a posted or learning-bot topic."""
import json, os, subprocess, sys

HERE = os.path.dirname(__file__)
TOOL = os.path.join(HERE, '..', 'history.py')
TOPICS = {'topics': [
    {'subject': 'Physics', 'topic': 'Orbits', 'slug': 'orbits', 'archetype': 'micro-lesson', 'level': 'upper', 'reel': True, 'teaching': ['newtons-cannon']},
    {'subject': 'Physics', 'topic': 'Levers', 'slug': 'levers', 'archetype': 'micro-lesson', 'level': 'younger', 'reel': True},
    {'subject': 'Math', 'topic': 'Slope', 'slug': 'slope', 'archetype': 'micro-lesson', 'level': 'younger', 'reel': True},
    {'subject': 'Math', 'topic': 'Not a reel', 'slug': 'not-a-reel', 'archetype': 'micro-lesson', 'level': 'upper'},
    {'subject': 'Chemistry', 'topic': 'Moles', 'slug': 'moles', 'archetype': 'micro-lesson', 'level': 'upper', 'reel': True},
    {'subject': 'Biology', 'topic': 'Cells', 'slug': 'cells', 'archetype': 'micro-lesson', 'level': 'upper', 'reel': True}]}


def assign(tmp_path, reels=(), skip=None, n=2, date='2026-12-14'):
    t = tmp_path / 'topics.json'; json.dump(TOPICS, open(t, 'w'))
    r = tmp_path / 'reels.json'; json.dump(list(reels), open(r, 'w'))
    cmd = [sys.executable, TOOL, 'assign', '--reels', str(r), '--topics', str(t), '--date', date] + ([] if n is None else ['--n', str(n)])
    if skip is not None:
        s = tmp_path / 'skip.json'; json.dump(skip, open(s, 'w')); cmd += ['--skip-topics', str(s)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)['reels']


def test_two_reels_differ_in_feature_and_subject(tmp_path):
    a, b = assign(tmp_path)
    assert a['type'] != b['type'] and {a['type'], b['type']} <= {'course', 'quiz', 'flashcards'}
    assert a['topic']['subject'] != b['topic']['subject']


def test_features_rotate_least_recent_first(tmp_path):
    reels = [{'run_date': '2026-12-12', 'reel_type': 'course'}, {'run_date': '2026-12-12', 'reel_type': 'quiz'}]
    a, b = assign(tmp_path, reels)
    assert 'flashcards' in (a['type'], b['type'])


def test_only_reel_topics_in_math_physics_chemistry(tmp_path):
    got = {e['topic']['slug'] for _ in range(1) for e in assign(tmp_path, n=3)}
    assert got <= {'orbits', 'levers', 'slope', 'moles'}


def test_posted_topic_never_repeats(tmp_path):
    reels = [{'run_date': '2026-12-10', 'reel_type': 'course', 'topic': 'orbits', 'status': 'approved', 'topic_subject': 'Physics'}]
    assert 'orbits' not in {e['topic']['slug'] for e in assign(tmp_path, reels, n=3)}


def test_learning_bot_topics_skipped(tmp_path):
    # the learning bot posted newtons-cannon (orbits' "teaching" twin) and, by its own slug, "slope"
    got = {e['topic']['slug'] for e in assign(tmp_path, skip=['newtons-cannon', 'slope'], n=2)}
    assert not got & {'orbits', 'slope'}


def test_retired_type_steering_ignored(tmp_path):
    st = os.path.join(HERE, '..', '..', 'steering.json')
    assert all(e['type'] in ('course', 'quiz', 'flashcards') for e in assign(tmp_path))
    assert os.path.exists(st)


def test_shapes_are_the_learning_bots(tmp_path):
    from_rules = __import__('teach_rules').SHAPES if sys.path.insert(0, os.path.join(HERE, '..')) is None else None
    for e in assign(tmp_path):
        assert e['shape'] in from_rules and e['shape_alt'] in from_rules


def test_old_agent_reels_count_as_course(tmp_path):
    reels = [{'run_date': '2026-12-13', 'reel_type': 'agent'}, {'run_date': '2026-12-12', 'reel_type': 'quiz'}]
    a, b = assign(tmp_path, reels)
    assert {a['type'], b['type']} == {'quiz', 'flashcards'}


def test_three_reels_are_one_per_feature(tmp_path):
    """--n 3 (a routine may still ask for 3): course, quiz and flashcards, three subjects. The default is 2 (2026-12-19)."""
    t = tmp_path / 'topics.json'; json.dump(TOPICS, open(t, 'w'))
    r = tmp_path / 'reels.json'; json.dump([], open(r, 'w'))
    p = subprocess.run([sys.executable, TOOL, 'assign', '--reels', str(r), '--topics', str(t), '--date', '2026-12-14', '--n', '3'], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    a = json.loads(p.stdout)['reels']
    assert len(a) == 3 and {x['type'] for x in a} == {'course', 'quiz', 'flashcards'}
    assert len({x['topic']['subject'] for x in a}) == 3 and [x['slug_prefix'] for x in a] == ['r1-', 'r2-', 'r3-']


def test_default_is_two_reels(tmp_path):
    # Armaan, 2026-12-19: 2 reels a run, one run a day (was 3 every other day)
    assert len(assign(tmp_path, n=None)) == 2


def test_features_cycle_across_daily_runs(tmp_path):
    # with 2 reels a run, the feature left out today leads tomorrow
    a = assign(tmp_path, date='2026-12-20')
    reels = [{'run_date': '2026-12-20', 'reel_type': e['type']} for e in a]
    b = assign(tmp_path, reels, date='2026-12-21')
    assert ({'course', 'quiz', 'flashcards'} - {e['type'] for e in a}) <= {e['type'] for e in b}


def test_steering_names_are_the_types_and_shapes_in_use():
    """memora-improvement-bot steers exactly the names in steering.json, so a renamed type or shape is renamed there too
    (until 2026-12-23 it still listed the retired types, and most of the weekly weights would have done nothing)."""
    sys.path.insert(0, os.path.join(HERE, '..'))
    from script_rules import FEATURES, SHAPES
    w = json.load(open(os.path.join(HERE, '..', '..', 'steering.json')))['weights']
    assert {d: list(v) for d, v in w.items()} == {'type': list(FEATURES), 'shape': list(SHAPES)}


# ── topics memora-improvement-bot adds from popular videos: the next ones made (Armaan, 2026-12-25) ─────────────────────
def new(slug, subject, level='younger', research='2026-12-13'):
    return {'subject': subject, 'topic': slug, 'slug': slug, 'archetype': 'micro-lesson', 'level': level, 'reel': True, 'research': research}


def assign_with(tmp_path, monkeypatch, extra, reels=(), **kw):   # Biology has no reels, so three new topics leave three subjects
    monkeypatch.setitem(TOPICS, 'topics', TOPICS['topics'] + extra)
    return assign(tmp_path, reels, **kw)


def slugs(got): return [e['topic']['slug'] for e in got]


def test_a_new_topic_goes_first(tmp_path, monkeypatch):
    got = assign_with(tmp_path, monkeypatch, [new('new-one', 'Chemistry')])
    assert [e['topic'].get('research') for e in got] == ['2026-12-13', None] and got[0]['topic']['slug'] == 'new-one'
    assert len({e['topic']['subject'] for e in got}) == 2 and {e['topic']['level'] for e in got} == {'upper', 'younger'}


def test_a_new_topic_goes_first_whatever_its_level_and_subject(tmp_path, monkeypatch):
    for level in ('upper', 'younger', 'both'):
        for subject in ('Physics', 'Math', 'Chemistry'):
            with monkeypatch.context() as m:
                got = assign_with(tmp_path, m, [new('new-one', subject, level)])
            assert slugs(got)[0] == 'new-one' and len({e['topic']['subject'] for e in got}) == 2


def test_new_topics_take_every_reel_until_they_are_used(tmp_path, monkeypatch):
    """they replace whatever was due"""
    extra = [new('new-0', 'Math'), new('new-1', 'Math'), new('new-2', 'Physics', 'upper')]; monkeypatch.setitem(TOPICS, 'topics', TOPICS['topics'] + extra)
    reels, days = [], []
    for k in range(14, 17):
        got = assign(tmp_path, reels, date=f'2026-12-{k}'); days.append([s for s in slugs(got) if s.startswith('new-')])
        reels += [{'run_date': f'2026-12-{k}', 'reel_type': e['type'], 'topic': e['topic']['slug'], 'topic_subject': e['topic']['subject'], 'status': 'approved'} for e in got]
    assert [len(d) for d in days] == [2, 1, 0] and sorted(sum(days, [])) == ['new-0', 'new-1', 'new-2'] and 'new-2' in days[0]      # two subjects while it can


def test_subjects_and_levels_differ_while_the_batch_allows_it(tmp_path, monkeypatch):
    with monkeypatch.context() as m: assert slugs(assign_with(tmp_path, m, [new('new-0', 'Math'), new('new-1', 'Math'), new('new-2', 'Physics')])) == ['new-0', 'new-2']
    got = assign_with(tmp_path, monkeypatch, [new('new-0', 'Math'), new('new-1', 'Chemistry'), new('new-2', 'Physics', 'upper')])
    assert slugs(got) == ['new-2', 'new-0'] and [e['topic']['level'] for e in got] == ['upper', 'younger']


def test_a_new_topic_never_repeats_a_posted_one(tmp_path, monkeypatch):
    posted = [{'run_date': '2026-10-20', 'reel_type': 'course', 'topic': 'new-one', 'status': 'approved', 'topic_subject': 'Chemistry'}]      # 55 days ago
    assert 'new-one' not in slugs(assign_with(tmp_path, monkeypatch, [new('new-one', 'Chemistry')], posted))


def test_two_of_one_subject_both_go_next(tmp_path, monkeypatch):
    assert slugs(assign_with(tmp_path, monkeypatch, [new('new-0', 'Math'), new('new-1', 'Math')])) == ['new-0', 'new-1']


def test_a_newer_batch_goes_before_an_older_one(tmp_path, monkeypatch):
    got = assign_with(tmp_path, monkeypatch, [new('older', 'Physics', research='2026-12-06'), new('newer-0', 'Math'), new('newer-1', 'Math')])
    assert slugs(got) == ['newer-0', 'newer-1']


def test_a_new_topic_once_used_is_ordinary_again(tmp_path, monkeypatch):
    used = [{'run_date': '2026-12-20', 'reel_type': 'course', 'topic': 'new-one', 'status': 'rejected', 'topic_subject': 'Chemistry'}]
    got = assign_with(tmp_path, monkeypatch, [new('new-one', 'Chemistry')], used, date='2027-01-20')
    assert 'new-one' not in {e['topic']['slug'] for e in got}


def test_a_new_topic_the_learning_bot_posted_is_skipped(tmp_path, monkeypatch):
    got = assign_with(tmp_path, monkeypatch, [new('new-one', 'Chemistry')], skip=['new-one'])
    assert 'new-one' not in {e['topic']['slug'] for e in got}


def test_a_mark_that_is_not_a_date_is_ignored(tmp_path, monkeypatch):
    got = assign_with(tmp_path, monkeypatch, [new('odd', 'Chemistry', research='soon'), new('odder', 'Chemistry', research=7)])
    assert len(got) == 2 and not any(e['topic'].get('research') for e in got)
