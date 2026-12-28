"""validate_plan.py: everything about a plan that can be checked before a second of voice is paid for."""
import copy, json, os, subprocess, sys
import pytest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..'), HERE]
from validate_plan import plan_problems, PLACES, main
from test_script_rules import LINES, APP, DATA, said
CFG = json.load(open(os.path.join(HERE, '..', '..', 'config.json')))
SLUG = 'r1-sway-ball'
CAPTURE = {'name': SLUG, 'start_url': '/flashcards', 'steps': [{'do': 'type', 'text': 'tuned mass dampers'}, {'do': 'click', 'target': {'css': 'button'}, 'as': 'generate'}, {'do': 'wait', 'for': {'text': 'Ready'}, 'mark': 'results_open'}, {'do': 'pause', 'ms': 900}]}


def full(kind='line', **kw):
    lines = LINES if kind == 'line' else APP; ids = list(lines)
    p = {'slug': SLUG, 'kind': kind, 'shape': 'build-up', 'track': 'Orbit', 'topic': {'slug': 'tuned-damper', 'topic': 'Tuned mass dampers', 'subject': 'Physics', 'level': 'upper'}, 'hook': 'Built to *sway*', 'payoff': 'answer', 'terms': {},
         'vo': {'voice': 'Jack John', 'tone': 'curious', 'lines': [{'id': k, 'text': t} for k, t in lines.items()]},
         'shots': [{'id': f's{i}', 'on': k, 'place': 'city' if i % 2 else 'hall'} for i, k in enumerate(ids[:-1])],
         'sounds': [{'play': 'gust', 'on': 'claim', 'word': 'wind'}, {'play': 'creak', 'shot': 's1', 'after': .3}, {'play': 'thud', 'on': 'ball'}, {'play': 'swish', 'on': 'pull', 'word': 'swings'}],
         'cover': {'shot': 's0', 'at': .6, 'alt': 'A tall glass tower at dusk, leaning a little to one side in the wind.'}, 'carousel': [{'shot': k, 'at': .5, 'title': t, 'text': 'The top of the tower moves a little when a strong wind pushes against it.', 'alt': f'The tower with the steel ball inside it: {t}.'} for k, t in (('s1', 'The top of it'), ('s2', 'A heavy steel ball'), ('s5', 'The way back'))]
         + [{'shot': 's8', 'at': .8, 'title': 'What to remember', 'recap': ['A tall tower moves in the wind', 'A heavy ball inside it stays behind', 'Its pull brings the tower back'], 'alt': 'The tower at night with the ball lit up inside it, and three lines to remember.'}]}
    if kind == 'app': p['app'] = {'feature': 'flashcards', 'on': 'you', 'from': 'click:generate-0.4', 'to': 'results_open+2'}
    p.update(kw); return copy.deepcopy(p)


def folder(tmp, p, data=DATA, capture=CAPTURE):
    d = tmp / SLUG; d.mkdir(exist_ok=True); (d / 'plan.json').write_text(json.dumps(p)); (d / 'compute.py').write_text('pass\n'); (d / 'data.json').write_text(json.dumps(data)); (d / 'scene.ts').write_text('export const scene = {};\n')
    if p.get('kind') == 'app':
        (d / 'capture.json').write_text(json.dumps(capture)); (d / 'content').mkdir(exist_ok=True); (d / 'content/flashcards.json').write_text('{}')
    return d


def check(tmp, p, **k): return plan_problems(p, str(folder(tmp, p, **k)), CFG)


@pytest.mark.parametrize('kind', ['line', 'app'])
def test_good_plans_pass(tmp_path, kind, capsys):
    assert check(tmp_path, full(kind)) == []; main([str(tmp_path / SLUG), os.path.join(HERE, '..', '..', 'config.json')]); assert 'plan ok' in capsys.readouterr().out


def test_the_voice_is_jack_john(tmp_path):
    assert [(v['name'], v['id']) for v in CFG['voices']] == [('Jack John', '7EzWGsX10sAS4c9m9cPf')]
    p = full(); p['vo']['voice'] = 'Clyde'; assert said(check(tmp_path, p), 'vo.voice', 'Jack John')


def test_script_and_phrases_are_checked_too(tmp_path):
    p = full(); p['vo']['lines'][2]['text'] = 'Same tower, same wind.'; assert said(check(tmp_path, p), 'echo')
    p = full(); p['vo']['lines'][2]['text'] = "It's not just a tower, and the wind would slowly crack it."; assert said(check(tmp_path, p), 'contrast')
    p = full(); p['vo']['tone'] = 'deadpan'; assert said(check(tmp_path, p), 'vo.tone')


@pytest.mark.parametrize('change,words', [({'slug': 'r2-other'}, ['folder']), ({'track': 'Thunder'}, ['track', 'Eclipse']), ({'hook': 'Is it built to sway?'}, ['hook', 'question']), ({'hook': 'A skyscraper that is built to move in the wind on purpose'}, ['hook', '42']), ({'hook': ''}, ['hook']),
                                          ({'topic': {'topic': 'x'}}, ['topic']), ({'cover': {'shot': 'nope'}}, ['cover', 'nope']), ({'cover': {'shot': 's0', 'at': 3}}, ['cover', '0 to 1']), ({'cover': {'shot': 's0', 'word': 'banana'}}, ['cover', 'banana'])])
def test_the_small_print(tmp_path, change, words): assert said(check(tmp_path, full(**change)), *words)


def shots(**changes):
    s = full()['shots']
    for k, v in changes.items(): i = int(k[1:]); s[i] = {**s[i], **v}
    return {'shots': s}


@pytest.mark.parametrize('change,words', [(shots(s0={'on': 'top'}), ['first shot', 'claim']), (shots(s0={'word': 'move'}), ['first shot', 'word']), (shots(s3={'on': 'nowhere'}), ['s3', 'nowhere']), (shots(s3={'word': 'banana'}), ['s3', 'banana', 'giant']), (shots(s3={'word': 'steel', 'n': 2}), ['s3', '1 time']),
                                          (shots(s3={'on': 'wind', 'word': 'left'}), ['s4', 'order']), (shots(s3={'on': 'end'}), ['s3', 'end card']), (shots(s3={'place': 'moon'}), ['s3', 'moon', 'space']), (shots(s3={'id': 's2'}), ['same id']), (shots(s3={'id': 'my shot'}), ['my shot']),
                                          ({'shots': [{**s, 'place': 'city'} for s in full()['shots']]}, ['two different places']), ({'shots': full()['shots'][:6]}, ['8']), (shots(s8={'on': 'you', 'word': 'damper'}), ['answer', 'picture of its own'])])
def test_shots_hang_on_the_script(tmp_path, change, words): assert said(check(tmp_path, full(**change)), *words), check(tmp_path, full(**change))


def test_a_picture_does_not_stay_too_long(tmp_path):
    s = full()['shots']; extra = [{'id': 'a', 'on': 'claim', 'word': 'built', 'place': 'bay'}, {'id': 'b', 'on': 'answer', 'word': 'moves', 'place': 'bay'}]; few = [s[0], extra[0], *s[1:3], *s[5:], extra[1]]      # no new picture from "stiff" to "wind"
    p = check(tmp_path, full(shots=few)); assert said(p, 's2', 'words') and len(p) == 1
    a = full('app'); a['shots'] = [x for x in s if x['id'] != 's8'] + [s[8]]; assert check(tmp_path, a) == []


@pytest.mark.parametrize('sound,words', [({'play': 'kazoo', 'on': 'ball'}, ['kazoo', 'thud']), ({'play': 'thud'}, ['on', 'shot']), ({'play': 'thud', 'on': 'ball', 'word': 'banana'}, ['banana']), ({'play': 'thud', 'shot': 's99'}, ['s99']), ({'play': 'thud', 'on': 'ball', 'volume': 3}, ['volume'])])
def test_sounds_hang_on_the_script(tmp_path, sound, words): p = full(); p['sounds'][2] = sound; assert said(check(tmp_path, p), 'sound 3', *words)


@pytest.mark.parametrize('sound,ok', [({'play': 'whoosh', 'shot': 's3'}, False), ({'play': 'gust', 'on': 'ball'}, False), ({'play': 'swish', 'on': 'ball', 'word': 'so'}, False), ({'play': 'swish', 'on': 'ball', 'word': 'hang'}, True), ({'play': 'whoosh', 'shot': 's2'}, True), ({'play': 'wind', 'shot': 's0'}, True), ({'play': 'thud', 'shot': 's3'}, True)])
def test_air_moves_only_when_the_place_changes(tmp_path, sound, ok):
    p = full(); p['shots'][3]['place'] = p['shots'][2]['place']; p['sounds'][2] = sound; r = check(tmp_path, p); assert (r == []) if ok else said(r, 'sound 3', 'same place'), r


def test_pictures_make_sounds(tmp_path): assert said(check(tmp_path, full(sounds=[])), 'sounds', '4')


@pytest.mark.parametrize('app,words', [({'on': 'nope'}, ['app.on', 'nope']), ({'on': 'claim'}, ['app', 'line 1']), ({'feature': 'agent'}, ['app.feature', 'course']), ({'from': 'click:nothing'}, ['app.from', 'click:nothing', 'click:generate']), ({'to': 'about here'}, ['app.to', 'about here']), ({'lines': ['answer']}, ['app.lines', 'one line']), ({'on': 'answer'}, ['answer', 'its own picture']), ({'from': 'rec_start+1'}, ['app.from', 'click:generate']), ({'to': 'click:generate+3'}, ['app.to', 'results_open'])])
def test_the_app_window(tmp_path, app, words): p = full('app'); p['app'].update(app); assert said(check(tmp_path, p), *words)


def test_an_app_reel_brings_a_recording_and_content(tmp_path):
    p = full('app'); d = folder(tmp_path, p); (d / 'capture.json').unlink(); assert said(plan_problems(p, str(d), CFG), 'capture.json')
    d = folder(tmp_path, p); (d / 'content/flashcards.json').unlink(); assert said(plan_problems(p, str(d), CFG), 'content/flashcards.json')
    del p['app']; assert said(plan_problems(p, str(d), CFG), 'app')
    assert said(check(tmp_path, full(app={'on': 'you'})), 'line reel', 'app')


def test_the_numbers_are_worked_out(tmp_path):
    p = full(); d = folder(tmp_path, p); (d / 'data.json').unlink(); assert said(plan_problems(p, str(d), CFG), 'data.json')
    d = folder(tmp_path, p); (d / 'compute.py').unlink(); assert said(plan_problems(p, str(d), CFG), 'compute.py')
    d = folder(tmp_path, p); (d / 'scene.ts').unlink(); assert said(plan_problems(p, str(d), CFG), 'scene.ts')


def test_place_names_are_read_from_the_kit(): assert {'desk', 'lab', 'space', 'deep', 'city'} <= set(PLACES) and len(PLACES) == 13


def test_the_command(tmp_path):
    p = full(track='Thunder'); d = folder(tmp_path, p); r = subprocess.run([sys.executable, os.path.join(HERE, '..', 'validate_plan.py'), str(d), os.path.join(HERE, '..', '..', 'config.json')], capture_output=True, text=True)
    assert r.returncode == 1 and 'PLAN INVALID' in r.stdout and 'Thunder' in r.stdout


def slides(i=None, **change):
    c = full()['carousel']
    if i is None: return {'carousel': change['carousel']}
    c[i] = {k: v for k, v in {**c[i], **change}.items() if v is not None}; return {'carousel': c}


LONG = 'A sentence about the tower that goes on. ' * 4
@pytest.mark.parametrize('change,words', [({'carousel': full()['carousel'][1:]}, ['3 slides', '4 to 7']), ({'carousel': full()['carousel'][:1] * 5 + full()['carousel']}, ['9 slides', '4 to 7']), ({'carousel': None}, ['carousel', '4 to 7']), (slides(0, shot='s99'), ['slide 1', 's99']), (slides(1, at=3), ['slide 2', '0 to 1']),
                                          (slides(1, at=None, word='banana'), ['slide 2', 'banana']), (slides(0, title='x' * 43), ['slide 1', '43', '42']), (slides(0, title=None), ['slide 1', 'title']), (slides(2, text=LONG), ['slide 3', '150']), (slides(2, text=None), ['slide 3', 'text']), (slides(2, text='Moves a lot'), ['slide 3', 'sentence']),
                                          (slides(0, alt=None), ['slide 1', 'alt']), (slides(0, alt='A tower'), ['slide 1', 'alt']), ({'cover': {'shot': 's0', 'at': .6}}, ['cover', 'alt']), (slides(3, recap=None, text='A tall tower moves in the wind.'), ['last slide', 'recap']), (slides(3, recap=['One thing', 'Two']), ['recap', '3 short lines']),
                                          (slides(3, recap=['A' * 70, 'b', 'c']), ['recap', '60']), (slides(0, recap=['a', 'b', 'c'], text=None), ['slide 1', 'recap']), (slides(0, text='It weighs as much as nine hundred cars.'), ['slide 1', '900', 'data.json']), (slides(0, text='Hurry, because this tower moves in the wind.'), ['slide 1', 'pressure']),
                                          (slides(0, text="It's not just a tower, it moves in the wind."), ['slide 1', 'contrast']), (slides(0, tilte='x'), ['slide 1', 'tilte'])])
def test_the_carousel(tmp_path, change, words): assert said(check(tmp_path, full(**change)), *words), check(tmp_path, full(**change))


def test_two_slides_do_not_show_the_same_moment(tmp_path):
    assert said(check(tmp_path, full(**slides(1, shot='s1'))), 'slides 1 and 2', 'same picture'); assert said(check(tmp_path, full(**slides(1, shot='s0', at=.6))), 'cover', 'slide 2', 'same picture')
