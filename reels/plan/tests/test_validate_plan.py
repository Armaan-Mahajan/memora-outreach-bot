"""validate_plan.py: everything about a plan that can be checked before a second of voice is paid for."""
import copy, json, os, subprocess, sys
import pytest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..'), HERE]
from validate_plan import plan_problems, PLACES, main
from test_script_rules import LINES, APP, MUSIC, DATA, said
CFG = json.load(open(os.path.join(HERE, '..', '..', 'config.json')))
SLUG = 'r1-sway-ball'
CAPTURE = {'name': SLUG, 'start_url': '/flashcards', 'steps': [{'do': 'type', 'text': 'tuned mass dampers'}, {'do': 'click', 'target': {'css': 'button'}, 'as': 'generate'}, {'do': 'wait', 'for': {'text': 'Ready'}, 'mark': 'results_open'}, {'do': 'pause', 'ms': 900}]}


def full(kind='line', **kw):
    lines = {'line': LINES, 'app': APP, 'music': MUSIC}[kind]; ids = list(lines)
    p = {'slug': SLUG, 'kind': kind, 'shape': 'build-up', 'track': 'Orbit', 'topic': {'slug': 'tuned-damper', 'topic': 'Tuned mass dampers', 'subject': 'Physics', 'level': 'upper'}, 'hook': 'Built to *sway*', 'payoff': 'answer', 'terms': {},
         'vo': {'voice': 'Jack John', 'tone': 'curious', 'lines': [{'id': k, 'text': t} for k, t in lines.items()]},
         'shots': [{'id': f's{i}', 'on': k, 'place': 'city' if i % 2 else 'hall'} for i, k in enumerate(ids[:-1])],
         'sounds': [{'play': 'gust', 'on': 'claim', 'word': 'wind'}, {'play': 'creak', 'shot': 's1', 'after': .3}, {'play': 'thud', 'on': 'ball'}, {'play': 'swish', 'on': 'pull', 'word': 'swings'}],
         'cover': {'shot': 's0', 'at': .6, 'alt': 'A tall glass tower at dusk, leaning a little to one side in the wind.'}}
    if kind == 'music': p['shape'] = None; p['vo'] = {'lines': p['vo']['lines']}; del p['sounds']
    if kind == 'app': p['app'] = {'feature': 'flashcards', 'on': 'you', 'from': 'click:generate-0.4', 'to': 'results_open+2'}
    p.update(kw); return copy.deepcopy(p)


def folder(tmp, p, data=DATA, capture=CAPTURE):
    d = tmp / SLUG; d.mkdir(exist_ok=True); (d / 'plan.json').write_text(json.dumps(p)); (d / 'compute.py').write_text('pass\n'); (d / 'data.json').write_text(json.dumps(data)); (d / 'scene.ts').write_text('export const scene = {};\n')
    if p.get('kind') == 'app':
        (d / 'capture.json').write_text(json.dumps(capture)); (d / 'content').mkdir(exist_ok=True); (d / 'content/flashcards.json').write_text('{}')
    return d


def check(tmp, p, **k): return plan_problems(p, str(folder(tmp, p, **k)), CFG)


@pytest.mark.parametrize('kind', ['line', 'app', 'music'])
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


def test_place_names_are_read_from_the_kit(): assert {'desk', 'lab', 'space', 'deep', 'city', 'day', 'inside', 'cut'} <= set(PLACES) and len(PLACES) == 16


def test_the_command(tmp_path):
    p = full(track='Thunder'); d = folder(tmp_path, p); r = subprocess.run([sys.executable, os.path.join(HERE, '..', 'validate_plan.py'), str(d), os.path.join(HERE, '..', '..', 'config.json')], capture_output=True, text=True)
    assert r.returncode == 1 and 'PLAN INVALID' in r.stdout and 'Thunder' in r.stdout


def test_the_cover_says_what_it_shows(tmp_path): assert said(check(tmp_path, full(cover={'shot': 's0', 'at': .6})), 'cover', 'alt')


def test_there_is_no_carousel_any_more(tmp_path):
    """Armaan, 28 December 2026: everything goes into reels"""
    assert said(check(tmp_path, full(carousel=[{'shot': 's0', 'title': 'x'}])), 'carousel', 'reels only')


def test_a_music_reel_has_no_voice_and_no_sounds(tmp_path):
    p = full('music'); p['vo'] |= {'voice': 'Jack John', 'tone': 'curious'}; assert said(check(tmp_path, p), 'vo.voice', 'music'); assert said(check(tmp_path, full('music', sounds=[{'play': 'thud', 'on': 'ball'}])), 'sounds', 'music')
    p = full('music'); p['shots'] = p['shots'][:3]; assert said(check(tmp_path, p), '3 shots', '5 to 14')


@pytest.mark.parametrize('beats, right', [(4, True), (8, True), (5, False), (2, False), (40, False), ('8', False)])
def test_a_line_of_a_music_reel_can_stay_longer(tmp_path, beats, right):
    p = full('music'); p['vo']['lines'][1]['beats'] = beats; q = check(tmp_path, p); assert (q == []) if right else said(q, '"wind"', 'beats')
    p = full(); p['vo']['lines'][1]['beats'] = 8; assert said(check(tmp_path, p), 'beats', 'music')


# ── a story with people ──────────────────────────────────────────────────────────────────────────────────────────────
EXAMPLE = os.path.join(HERE, '..', '..', 'examples', 'r3-ugly-ball')


def ball(tmp, **kw):
    import shutil; d = tmp / 'r3-ugly-ball'; shutil.copytree(EXAMPLE, d, dirs_exist_ok=True); p = json.load(open(d / 'plan.json')); p.update(kw); return plan_problems(p, str(d), CFG)


def test_the_story_armaan_approved_is_a_good_plan(tmp_path): assert ball(tmp_path) == []


def test_a_story_changes_its_picture_all_the_time(tmp_path):
    p = json.load(open(os.path.join(EXAMPLE, 'plan.json'))); gone = lambda *ids: {'shots': [x for x in p['shots'] if x['id'] not in ids], 'sounds': [x for x in p['sounds'] if x.get('shot') not in ids]}
    assert said(ball(tmp_path, **gone('champ', 'ugly')), 'shot "boy"', '9 at most')
    assert said(ball(tmp_path, **gone(*[x['id'] for x in p['shots'] if 'word' in x])), 'shots', '16')
    assert said(ball(tmp_path, sounds=p['sounds'][:6]), 'sounds', '8')


@pytest.mark.parametrize('hush, words', [({'from': {'on': 'nope'}, 'to': {'on': 'hammer'}}, ['hush.from', 'nope']), ({'from': {'on': 'hammer', 'word': 'kazoo'}, 'to': {'on': 'hammer', 'word': 'hitting'}}, ['hush.from', 'kazoo']),
                                         ({'from': {'on': 'hammer'}}, ['hush', 'to']), ({'from': {'on': 'hammer', 'word': 'hitting'}, 'to': {'on': 'hammer'}}, ['hush', 'before'])])
def test_the_silence_before_the_joke_hangs_on_words(tmp_path, hush, words): assert said(ball(tmp_path, hush=hush), *words), ball(tmp_path, hush=hush)


def test_only_a_story_has_a_silence(tmp_path): assert said(check(tmp_path, full(hush={'from': {'on': 'you'}, 'to': {'on': 'answer'}})), 'hush', 'story')
def test_excited_is_for_stories(tmp_path): p = full(); p['vo']['tone'] = 'excited'; assert said(check(tmp_path, p), 'vo.tone')
