"""teach_rules.py: the plan rules for teach reels (REELS-RUNBOOK.md "The reel")."""
import copy, json, os, subprocess, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from teach_rules import teach_problems, spoken_numbers, numbers_in

S = lambda t: f'{t} on screen'
BASE = {
    'slug': 'r1-orbit-falling', 'feature': 'course', 'shape': 'build-up', 'seconds': [38, 45],
    'topic': {'topic': 'Orbits', 'subject': 'Physics', 'level': 'upper'},
    'kicker': 'Orbits', 'title': 'Orbit is *falling*', 'subtitle': 'you just keep missing the ground', 'reveal': 'Falling, *forever*',
    'timeline': [{'id': 'hook', 'kind': 'scene', 'dur': 3.5}, {'id': 'ask', 'kind': 'footage', 'from': 'rec_start', 'to': 'results_open', 'max': 8},
                 {'id': 'turn', 'kind': 'footage', 'from': 'results_open', 'to': 'rec_end'}, {'id': 'teach', 'kind': 'scene', 'dur': 'fit'},
                 {'id': 'outro', 'kind': 'scene', 'dur': 3}],
    'vo': {'voice': 'Clyde', 'tone': 'matter-of-fact', 'lines': [
        {'id': 'hook', 'text': 'Astronauts in orbit are falling the whole time.', 'at': 'seg:hook+0.3', 'shows': S('station')},
        {'id': 'ask', 'text': 'So I asked Memora to teach me orbits.', 'at': 'seg:ask+0.2', 'shows': S('the prompt')},
        {'id': 'turn', 'text': "Now that I've learnt it from Memora, let me take you through it.", 'at': 'seg:turn', 'shows': S('lesson')},
        {'id': 'throw', 'text': 'Throw a ball sideways and it curves down to the ground.', 'at': 'seg:teach', 'shows': S('ball')},
        {'id': 'fast', 'text': 'At eight kilometres a second, the ground curves away as fast as the ball falls.', 'at': 'next', 'shows': S('curve')},
        {'id': 'payoff', 'text': 'So the astronauts are falling. They just keep missing.', 'at': 'next', 'shows': S('orbit')}]},
    'thumbnail': {'seg': 'hook', 'at': 0.5}}
CONTENT = '{"lessons": [{"body": "Orbital speed near Earth is about 8 km/s."}]}'


def plan(**kw):
    p = copy.deepcopy(BASE); p.update(kw); return p


def line(p, i, **kw):
    p['vo']['lines'][i].update(kw); return p


def test_base_plan_is_valid():
    assert teach_problems(plan(), CONTENT, None) == []


def test_retired_feature_refused():
    assert any('course | quiz | flashcards' in x for x in teach_problems(plan(feature='agent'), CONTENT, None))


def test_segment_order():
    p = plan(); p['timeline'][1], p['timeline'][2] = p['timeline'][2], p['timeline'][1]
    assert any('hook, ask, turn, teach' in x for x in teach_problems(p, CONTENT, None))


def test_ask_scene_before_footage_allowed():
    p = plan(); p['timeline'].insert(1, {'id': 'ask_card', 'kind': 'scene', 'dur': 1.5})
    assert teach_problems(p, CONTENT, None) == []


def test_question_title_refused():
    assert any('title' in x and 'question' in x for x in teach_problems(plan(title='Is orbit *falling*?'), CONTENT, None))


def test_question_line_one_refused():
    p = line(plan(), 0, text='Are astronauts in orbit falling?')
    assert any('line 1' in x for x in teach_problems(p, CONTENT, None))


def test_no_callback_refused():
    p = line(plan(), 5, text='That is how the station stays up there.')
    assert any('callback' in x for x in teach_problems(p, CONTENT, None))


def test_payoff_line_required():
    p = plan(); p['vo']['lines'][5]['id'] = 'end'
    assert any('"payoff"' in x for x in teach_problems(p, CONTENT, None))


def test_memora_bridge_required():
    p = line(plan(), 1, text='So I looked it up.')
    assert any('Memora' in x for x in teach_problems(p, CONTENT, None))


def test_number_missing_from_content_refused():
    p = line(plan(), 4, text='At nine kilometres a second, the ground curves away as fast as the ball falls.')
    assert any('9' in x and 'content' in x for x in teach_problems(p, CONTENT, None))


def test_number_missing_from_data_refused():
    assert any('data.json' in x for x in teach_problems(plan(), CONTENT, {'speed_km_s': 7.9}))
    assert teach_problems(plan(), CONTENT, {'speed_km_s': 8}) == []


def test_spelled_numbers_normalised():
    assert spoken_numbers('ninety percent of it') >= {90.0}
    assert 0.9 in numbers_in('a share of 0.9') and 90.0 in numbers_in('90%')
    assert spoken_numbers('nought point nine') == {0.9}
    assert spoken_numbers('two hundred and fifty thousand') == {250000.0}
    third = spoken_numbers('a third of it'); assert len(third) == 1 and abs(third.pop() - 1 / 3) < 1e-9
    assert spoken_numbers('no one knows') == set()
    p = line(plan(), 4, text='Ninety percent of the ball falls.')
    assert teach_problems(p, 'Ninety: 0.9 of it', None) == []


def test_seconds_bounds():
    # Armaan, 2026-12-19: outreach reels are 35-45 s (they ran 54-61 s; the shorter ones perform best)
    for bad in ([30, 40], [50, 70], [60, 90]):
        p = [x for x in teach_problems(plan(seconds=bad), CONTENT, None) if 'seconds' in x]
        assert p and '35-45' in p[0], bad
    assert not [x for x in teach_problems(plan(seconds=[36, 44]), CONTENT, None) if 'seconds' in x]


def test_scene_thumbnail_allowed_footage_refused():
    assert teach_problems(plan(thumbnail={'seg': 'teach', 'at': 0.8}), CONTENT, None) == []
    assert any('thumbnail' in x for x in teach_problems(plan(thumbnail={'seg': 'ask', 'at': 0.8}), CONTENT, None))


def test_title_block_required():
    p = plan(); del p['kicker']
    assert any('kicker' in x for x in teach_problems(p, CONTENT, None))
    p = plan(); del p['title']
    assert any('title' in x for x in teach_problems(p, CONTENT, None))


def test_line_ids_required():
    p = plan(); del p['vo']['lines'][3]['id']
    assert any('id' in x for x in teach_problems(p, CONTENT, None))


def test_validate_plan_refuses_old_format(tmp_path):
    d = tmp_path / 'r1-old-reel'; d.mkdir()
    json.dump({**plan(slug='r1-old-reel', feature='autopilot')}, open(d / 'plan.json', 'w'))
    cfg = os.path.join(os.path.dirname(__file__), '..', '..', 'config.json')
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), '..', 'validate_plan.py'), str(d), cfg], capture_output=True, text=True)
    assert r.returncode == 1 and 'course | quiz | flashcards' in r.stdout
