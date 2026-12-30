"""two_kinds.py: a story and an education reel explain something for real, never give it away at the start, and have no template."""
import copy, json, shutil, sys
from pathlib import Path
import pytest
HERE = Path(__file__).parent; REELS = HERE.parents[1]; sys.path[:0] = [str(HERE.parent), str(HERE)]
from two_kinds import RULES, sent, thinking_problems
from validate_plan import plan_problems
CFG = json.loads((REELS / 'config.json').read_text()); EX = {'story': REELS / 'examples/r1-clown-nose', 'education': REELS / 'examples/r2-missing-corner'}
said = lambda P, *w: any(all(x in p for x in w) for p in P)
KINDS = list(EX)


def check(tmp, kind, change=None, think=None):
    d = tmp / EX[kind].name; shutil.copytree(EX[kind], d, dirs_exist_ok=True); p = json.loads((d / 'plan.json').read_text())
    if change: change(p)
    if think: (d / 'thinking.md').write_text(think((d / 'thinking.md').read_text()))
    return plan_problems(p, str(d), CFG)


def line(p, i, text): p['vo']['lines'][i]['text'] = text


@pytest.mark.parametrize('kind', KINDS)
def test_the_examples_pass(tmp_path, kind): assert check(tmp_path, kind) == []


def test_a_month_of_them_fits_the_credits(): assert sum(N['chars'] for N in RULES.values()) * .54 * 31 < 30000


@pytest.mark.parametrize('kind', KINDS)
def test_directions_are_paid_for_too(tmp_path, kind):
    P = check(tmp_path, kind, lambda p: [line(p, i, '[mysterious] ' + l['text'].split('] ')[-1] + ' And the people there were watching it all along.') for i, l in enumerate(p['vo']['lines'])]); assert said(P, 'characters', str(RULES[kind]['chars']))


@pytest.mark.parametrize('kind', KINDS)
def test_it_has_to_explain_something(tmp_path, kind):
    assert said(check(tmp_path, kind, lambda p: p.pop('explain')), 'explain is missing')
    assert said(check(tmp_path, kind, lambda p: p['explain'].update(lines=p['explain']['lines'][:1])), 'explain.lines', 'tell it on')
    assert said(check(tmp_path, kind, lambda p: p['explain'].update(question='The bulb.')), 'explain.question')
    assert said(check(tmp_path, kind, lambda p: p['explain'].update(secret=['a kazoo'])), 'explain.secret', 'kazoo')


@pytest.mark.parametrize('kind', KINDS)
def test_the_answer_is_not_given_away(tmp_path, kind):
    word = lambda p: p['explain']['secret'][0]
    assert said(check(tmp_path, kind, lambda p: line(p, 0, f'This is really all about {word(p)} and nothing else.')), 'line 1', 'gives the answer away')
    assert said(check(tmp_path, kind, lambda p: p.update(hook=f'It is the {word(p)}')), 'hook', 'gives the answer away')


def test_the_answer_is_found_in_any_form(tmp_path): assert said(check(tmp_path, 'education', lambda p: line(p, 0, 'Two full squares are standing on this bench today.')), 'gives the answer away')
def test_line_1_and_the_cover_may_ask(tmp_path): assert check(tmp_path, 'education', lambda p: (line(p, 0, 'Where does the quadratic formula get its missing *corner*?'), p.update(hook='Who took the *corner*?'))) == []


@pytest.mark.parametrize('kind', KINDS)
def test_there_is_no_template(tmp_path, kind):
    """nobody has to bet, speak, shout or be against anybody, and one place is enough"""
    def calm(p):
        for l in p['vo']['lines']: l['text'] = l['text'].replace('"', ''); l.pop('says', None)
        if kind == 'story': p['cast'] = {'hero': {'wants': 'to find out why it works'}}
        for s in p['shots']: s['place'] = 'day'
        p['sounds'] = [s for s in p['sounds'] if s['play'] not in ('whoosh', 'swish', 'gust', 'wind', 'rise', 'swell')] + [{'play': 'tick', 'shot': p['shots'][1]['id']}] * 12
    assert not [x for x in check(tmp_path, kind, calm) if 'very short' not in x and 'echo' not in x and 'under 4 words' not in x and 'average' not in x and 'exclamation' not in x]


@pytest.mark.parametrize('text, words', [("If you used Memora, you'd know that this is a wave.", ['sells']), ('To learn more, sign up today.', ['sells']), ('Even the Memora ship is laughing at him now.', ['names Memora']), ('It takes 731 people to push this thing.', ['731', 'compute.py']), ('No glue, no nails.', ['echo'])])
def test_what_the_voice_never_says(tmp_path, text, words): assert said(check(tmp_path, 'story', lambda p: line(p, 6, text)), *words)


def test_who_speaks_is_somebody(tmp_path):
    assert said(check(tmp_path, 'story', lambda p: p['vo']['lines'][2].pop('says')), 'says'); assert said(check(tmp_path, 'story', lambda p: p['cast']['captain'].pop('flaw')), 'cast.captain', 'flaw')
    assert said(check(tmp_path, 'story', lambda p: line(p, 2, '[shouting] "That is impossible!"')), 'anybody'); assert said(check(tmp_path, 'story', lambda p: p.pop('cast')), 'cast')


def test_an_education_reel_has_no_people(tmp_path):
    assert said(check(tmp_path, 'education', lambda p: line(p, 2, '"Watch these two paper cups go."')), 'no people'); assert said(check(tmp_path, 'education', lambda p: p.update(cast={'hero': {'wants': 'to know'}})), 'no people')
    assert said(check(tmp_path, 'education', lambda p: line(p, 0, 'The quadratic formula that everybody learns by heart at school comes from one missing *corner*.')), '12 at most', 'title')


def test_directions_for_the_voice(tmp_path):
    assert said(check(tmp_path, 'story', lambda p: line(p, 1, '[like a pirate] The captain is so shocked that his *mustache* falls off.')), 'like a pirate', 'deadpan'); assert said(check(tmp_path, 'story', lambda p: p['vo'].update(tone='warm')), 'tone')
    assert said(check(tmp_path, 'story', lambda p: line(p, 1, 'The captain is so shocked [amused] that his *mustache* falls off.')), 'start of the line'); assert not said(check(tmp_path, 'story', lambda p: line(p, 1, 'The captain is so shocked [short pause] that his *mustache* falls off.')), 'line'), 'a pause may stand inside a line'


def test_how_it_is_told_and_where_the_name_stands(tmp_path):
    assert said(check(tmp_path, 'story', lambda p: p.pop('told')), 'told'); assert said(check(tmp_path, 'story', lambda p: p.pop('sign')), 'sign', 'Memora'); assert said(check(tmp_path, 'story', lambda p: p.update(sign={'shot': 'zebra', 'on': 'the ship'})), 'sign')
    d = tmp_path / 'x'; d.mkdir(); q = check(d, 'story', lambda p: None); assert q == []; [f.write_text(f.read_text().replace('Memora', 'Somebody').replace('memora', 'somebody').replace('MEMORA', 'SOMEBODY')) for f in (d / 'r1-clown-nose').glob('*.ts')]
    assert said(plan_problems(json.loads((d / 'r1-clown-nose/plan.json').read_text()), str(d / 'r1-clown-nose'), CFG), 'sign', 'scene file')


def test_shots_go_on_to_the_end(tmp_path):
    assert said(check(tmp_path, 'story', lambda p: p.update(shots=p['shots'][:-2])), 'at most: cut'); assert said(check(tmp_path, 'education', lambda p: p.update(shots=p['shots'][:4], cover={**p['cover'], 'shot': p['shots'][0]['id']}, sounds=[])), '4 shots')


# ── thinking ──
def test_nothing_is_voiced_before_the_thinking(tmp_path):
    d = tmp_path / 'q'; shutil.copytree(EX['story'], d / EX['story'].name); (d / EX['story'].name / 'thinking.md').unlink(); assert said(plan_problems(json.loads((d / EX['story'].name / 'plan.json').read_text()), str(d / EX['story'].name), CFG), 'thinking.md is missing')


def test_thinking_is_more_than_headings(tmp_path):
    kind = 'education'; import re
    assert said(check(tmp_path, kind, think=lambda t: t.replace('## Heard once', '## Heard')), '"## Heard once" is missing')
    assert said(check(tmp_path, kind, think=lambda t: re.sub(r'(?s)### [^\n]+\n.*?(?=### )', '', t, count=2)), 'directions', '4')
    def twice(t): a = re.search(r'(?s)### [^\n]+\n(.*?)(?=### )', t); return t.replace(a[0], a[0] + '### another\n' + a[1], 1)
    assert said(check(tmp_path, kind, think=twice), 'same idea twice')
    def same(t): a = re.search(r'(?s)## Draft 1\n(.*?)(?=\n## )', t)[1]; return re.sub(r'(?s)(## Draft 2\n).*?(?=\n## )', lambda m: m[1] + a, t)
    assert said(check(tmp_path, kind, think=same), 'draft 2 is draft 1')
    assert said(check(tmp_path, kind, think=lambda t: re.sub(r'(?s)(## Heard once\n).*', r'\1It was about some blocks on a table, and they were very nice to look at, and there was a lot of light at the end of it all.', t)), 'did not arrive')
