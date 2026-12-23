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
    from teach_rules import FEATURES, SHAPES
    w = json.load(open(os.path.join(HERE, '..', '..', 'steering.json')))['weights']
    assert {d: list(v) for d, v in w.items()} == {'type': list(FEATURES), 'shape': list(SHAPES)}
