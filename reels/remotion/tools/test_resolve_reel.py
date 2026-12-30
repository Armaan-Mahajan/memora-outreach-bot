"""python3 -m pytest reels/remotion/tools/test_resolve_reel.py   (needs numpy, ffmpeg)"""
import json, subprocess, sys, wave
import numpy as np, pytest
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import resolve_reel as RR

TEXT = {'claim': 'This tower is built to *sway*.', 'how': 'On a windy day its top moves a full meter.', 'why': 'A stiff tower would crack instead.', 'inside': 'So near the top hangs a giant steel ball.',
        'weigh': 'It weighs as much as four hundred cars.', 'wind': 'When the wind pushes the tower left, the ball stays behind.', 'pull': 'Then it swings and pulls the tower back.', 'name': 'Engineers call it a *tuned damper*.',
        'you': "If you used Memora, you'd know why it is tuned.", 'end': 'To learn more, sign up today.'}


def take(v, text, speed=2.5, lead=.15, tail=.3, tone='curious'):
    """a made-up take in the folder v, the way voice/tts.mjs leaves one: each line a hum from its first to its last word"""
    man = []
    for i, (k, t) in enumerate(text.items()):
        t = t.replace('*', ''); said = (f'[{tone}] ' if i == 0 and tone else '') + t; words = t.split(); d = len(words) / speed; ch, s, e = list(said), [], []; n = len(said) - len(t)
        for j, c in enumerate(said): a = lead + max(0, j - n) / len(t) * d; s.append(a if j >= n else 0); e.append(a + d / len(t) if j >= n else 0)
        (v / f'line-{i + 1}.json').write_text(json.dumps({'text': t, 'alignment': {'characters': ch, 'character_start_times_seconds': s, 'character_end_times_seconds': e}}))
        x = np.concatenate([np.zeros(int(lead * 44100)), .2 * np.sin(2 * np.pi * 170 * np.arange(int(d * 44100)) / 44100), np.zeros(int(tail * 44100))])
        with wave.open(str(v / f'line-{i + 1}.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((x * 32767).astype('<i2').tobytes())
        man.append({'n': i + 1, 'file': f'line-{i + 1}.wav', 'text': t})
    (v / 'manifest.json').write_text(json.dumps({'lines': man}))


def make(tmp, tone='curious', sfx=True, **plan):
    p, v = tmp / 'plan', tmp / 'voice'; p.mkdir(); v.mkdir(); text = plan.pop('text', TEXT); take(v, text, tone=tone, **{k: plan.pop(k) for k in ('speed', 'lead', 'tail') if k in plan}); ids = list(text)
    P = {'slug': 'made-up-tower', 'kind': 'line', 'track': 'Orbit', 'payoff': 'name', 'hook': 'Built to sway', 'vo': {'tone': tone, 'lines': [{'id': k, 'text': t} for k, t in text.items()]},
         'shots': [{'id': f's_{k}', 'on': k, 'place': 'city'} for k in ids[:-1]], 'sounds': [], 'cover': {'shot': f's_{ids[0]}', 'at': .5}, **plan}
    (p / 'plan.json').write_text(json.dumps(P)); (p / 'scene.ts').write_text('export const scene = {};\n'); (p / 'tower.ts').write_text('export const h = 1;\n'); (p / 'data.json').write_text('{"h": 1}'); (p / 'capture.json').write_text('{}'); return p, v


def go(tmp, cap=None, **k):
    p, v = make(tmp, **k); out = tmp / 'root'; R = RR.resolve(p, v, cap, out); assert json.loads((out / 'src/reels/made-up-tower/resolved.json').read_text()) == json.loads(json.dumps(R)); return R, out


first = lambda l: l['words'][0]['s']
last = lambda l: l['words'][-1]['e']


def test_everything_sits_on_the_beat(tmp_path):
    R, out = go(tmp_path); half = R['beat'] / 2; L = R['lines']; assert abs(first(L[0]) - .15) < .02 and abs(R['beat'] - 60 / 120) < 1e-4
    for a, b in zip(L, L[1:]): assert first(b) - last(a) >= .1
    l = next(l for l in L if l['id'] == 'name'); assert abs(first(l) / half - round(first(l) / half)) * half < .02, 'the answer comes with its hit'
    beat = R['beat']; assert abs(R['end_card'] / beat - round(R['end_card'] / beat)) * beat < .002 and .1 < first(L[-1]) - R['end_card'] < .3
    assert abs(R['dur'] - last(L[-1]) - 1.1) < .02 and 35 <= R['dur'] <= 40
    assert sorted(x.name for x in (out / 'src/reels/made-up-tower').glob('*.*')) == ['data.json', 'resolved.json', 'scene.ts', 'tower.ts']   # what a scene may import, nothing else
    assert all((out / 'src/reels/made-up-tower/vo' / l['file']).exists() for l in L)


def test_a_pause_inside_a_line_is_heard_and_not_shown(tmp_path):
    ids = list(TEXT); k = ids[1]; w = TEXT[k].split(); R, _ = go(tmp_path, text={**TEXT, k: ' '.join([*w[:2], '[short pause]', *w[2:]])}); l = R['lines'][1]
    assert l['text'] == TEXT[k].replace('*', '') and [x['w'] for x in l['words']] == l['text'].split() and all('[' not in x['text'] for x in R['lines'])


def test_cuts_come_with_the_words_never_after_them(tmp_path):
    ids = list(TEXT); shots = [{'id': f's_{k}', 'on': k, 'place': 'city'} for k in ids[:-1]]; shots.insert(4, {'id': 'ball', 'on': 'inside', 'word': 'steel', 'place': 'hall'})
    R, _ = go(tmp_path, shots=shots); half = R['beat'] / 4; S = R['shots']; assert S[0]['at'] == 0 and S[-1]['end'] == R['dur'] and [s['id'] for s in S] == [s['id'] for s in shots] and all(a['end'] == b['at'] for a, b in zip(S, S[1:]))
    for s, q in zip(S[1:], shots[1:]):
        l = next(l for l in R['lines'] if l['id'] == q['on']); w = next(w for w in l['words'] if w['w'].startswith(q.get('word', ''))); assert abs(s['at'] / half - round(s['at'] / half)) * half < .002 and -.034 <= w['s'] - s['at'] < half, s['id']
    assert R['payoff'] == next(s['at'] for s in S if s['id'] == 's_name') and S[1]['place'] == 'city'


@pytest.mark.parametrize('track', ['Orbit', 'Eclipse', 'Monolith', 'Rockets', 'Daybreak'])
def test_the_voice_goes_on_after_a_short_breath(tmp_path, track):
    for i, sp in enumerate((2.3, 2.4, 2.5, 2.6)):
        (tmp_path / str(i)).mkdir(); R, _ = go(tmp_path / str(i), speed=sp, track=track); L = R['lines']; g = [first(b) - last(a) for a, b in zip(L, L[1:-1])]; k = [l['id'] for l in L].index('name') - 1; rest = g[:k] + g[k + 1:]
        assert .23 < min(rest) and max(rest) < .37 and max(rest) - min(rest) < .02, g      # even, whatever the beat
        assert g[k] < .57 and first(L[-1]) - last(L[-2]) < .75


def test_a_long_silence_inside_a_line_is_shortened(tmp_path):
    p, v = make(tmp_path); f = v / 'line-3.wav'; w = wave.open(str(f)); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').copy(); d = len(TEXT['why'].split()) / 2.5; cut = int((.15 + d / 2) * 44100); n = int(.6 * 44100)
    with wave.open(str(f), 'wb') as o: o.setnchannels(1); o.setsampwidth(2); o.setframerate(44100); o.writeframes(np.concatenate([x[:cut], np.zeros(n, '<i2'), x[cut:]]).tobytes())
    j = json.loads((v / 'line-3.json').read_text()); a = j['alignment']
    for k in ('character_start_times_seconds', 'character_end_times_seconds'): a[k] = [t + .6 if t >= .15 + d / 2 else t for t in a[k]]
    (v / 'line-3.json').write_text(json.dumps(j)); R = RR.resolve(p, v, None, tmp_path / 'root'); l = R['lines'][2]; assert abs((last(l) - first(l)) * R['tempo'] - d - .35) < .06, last(l) - first(l)
    y = RR.sound(tmp_path / 'root/src/reels/made-up-tower/vo' / l['file']); e = np.abs(y[:len(y) // 480 * 480].reshape(-1, 480)).max(1) > 300; on = np.flatnonzero(e); assert abs(on[0] * .01 + l['at'] - first(l)) < .03 and abs((on[-1] + 1) * .01 + l['at'] - last(l)) < .03 and .25 < (np.diff(on).max() - 1) * .01 * R['tempo'] < .4


def test_a_take_that_runs_long_or_short(tmp_path):
    long = {**TEXT, **{f'x{i}': 'And one more thing that nobody needs to hear now.' for i in range(3)}}; end = long.pop('end'); long['end'] = end
    (tmp_path / 'a').mkdir(); (tmp_path / 'b').mkdir(); (tmp_path / 'c').mkdir()
    with pytest.raises(SystemExit) as e: go(tmp_path / 'a', text=long)
    assert 'cut about' in str(e.value) and 8 <= int(str(e.value).split('cut about ')[1].split()[0]) <= 30
    with pytest.raises(SystemExit) as e: go(tmp_path / 'b', speed=3.4)
    assert 'add about' in str(e.value)
    R, out = go(tmp_path / 'c', speed=2.2); assert 35 <= R['dur'] <= 40 and 1 < R['tempo'] <= 1.08                            # a little long: played a little faster, not refused
    l = R['lines'][3]; d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(out / 'src/reels/made-up-tower/vo' / l['file'])], capture_output=True, text=True).stdout)
    n = len(TEXT['inside'].split()); assert abs(d - (n / 2.2 + .45) / R['tempo']) < .06 and abs(last(l) - first(l) - n / 2.2 / R['tempo']) < .06


@pytest.mark.parametrize('shots,words', [([{'id': 'a', 'on': 'claim', 'place': 'city'}, {'id': 'b', 'on': 'why', 'word': 'banana', 'place': 'city'}], ['banana', 'stiff']), ([{'id': 'a', 'on': 'claim', 'place': 'city'}, {'id': 'b', 'on': 'nowhere', 'place': 'city'}], ['nowhere', 'claim']),
                                         ([{'id': 'a', 'on': 'claim', 'place': 'city'}, {'id': 'b', 'on': 'why', 'place': 'city'}, {'id': 'c', 'on': 'how', 'place': 'city'}], ['"c"', 'before']), ([{'id': 'a', 'on': 'how', 'place': 'city'}], ['first shot'])])
def test_shots_that_cannot_be_placed_are_named(tmp_path, shots, words):
    with pytest.raises(SystemExit) as e: go(tmp_path, shots=shots)
    assert all(w in str(e.value) for w in words), str(e.value)


def test_key_words_sounds_and_the_cover(tmp_path):
    R, _ = go(tmp_path, sounds=[{'play': 'thud', 'on': 'inside', 'word': 'ball', 'after': .1}, {'play': 'tick', 'shot': 's_weigh', 'after': .5, 'times': 9}])
    L = {l['id']: l for l in R['lines']}; S = {s['id']: s for s in R['shots']}; assert L['claim']['text'] == 'This tower is built to sway.' and [w['w'] for w in L['claim']['words'] if w.get('key')] == ['sway.'] and [w['w'] for w in L['name']['words'] if w.get('key')] == ['tuned', 'damper.']
    ball = next(w for w in L['inside']['words'] if w['w'] == 'ball.'); assert abs(R['sounds'][0]['at'] - ball['s'] - .1) < .002 and abs(R['sounds'][1]['at'] - S['s_weigh']['at'] - .5) < .002 and R['sounds'][1]['times'] == 9 and 'shot' not in R['sounds'][1]
    assert abs(R['cover']['t'] - (S['s_claim']['at'] + S['s_claim']['end']) / 2) < .04 and 'slides' not in R


def capture(tmp, length=22):
    c = tmp / 'cap'; c.mkdir(); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=gray:s=264x172:d={length}:r=30', '-pix_fmt', 'yuv420p', str(c / 'clip.mp4')], check=True)
    (c / 'events.json').write_text(json.dumps({'events': [{'type': 'rec_start', 't': 5}, {'type': 'click', 'target': 'generate', 't': 9}, {'type': 'outline_open', 't': 12}, {'type': 'rec_end', 't': 5 + length}]})); return c


ASK = {'claim': TEXT['claim'], 'how': TEXT['how'], 'you': 'If you ask Memora why, it builds you a whole course.', **{k: t for k, t in TEXT.items() if k not in ('claim', 'how', 'you')}}


@pytest.mark.parametrize('to,long', [('outline_open+1', 4.5), ('outline_open+9', 12.5)])
def test_the_app_window_shows_the_whole_build_during_its_one_line(tmp_path, to, long):
    R, out = go(tmp_path, cap=capture(tmp_path), kind='app', text=ASK, app={'on': 'you', 'from': 'click:generate-0.5', 'to': to}); a = R['app']; L = R['lines']; i = next(i for i, l in enumerate(L) if l['id'] == 'you')
    assert abs(a['at'] - next(s['at'] for s in R['shots'] if s['id'] == 's_you')) < .01 and last(L[i]) - .1 <= a['end'] <= first(L[i + 1]) + .04, 'it is there for the line and gone with it'
    assert abs(a['from'] - 3.5) < .01 and abs(a['to'] - a['from'] - long) < .01 and (out / 'public' / a['clip']).exists()
    done = a['at'] + long / a['rate']; assert .6 < a['end'] - done < 1.1, 'played faster, so that the finished outline still stands for a moment'


@pytest.mark.parametrize('app,words', [({'on': 'you', 'from': 'click:generate', 'to': 'rec_end'}, 'faster'), ({'on': 'you', 'from': 'click:nothing', 'to': 'rec_end'}, 'click:generate'), ({'on': 'you', 'from': 'outline_open', 'to': 'outline_open+0.5'}, 'longer')])
def test_app_windows_that_cannot_work(tmp_path, app, words):
    with pytest.raises(SystemExit) as e: go(tmp_path, cap=capture(tmp_path, 60), kind='app', text=ASK, app=app)
    assert words in str(e.value), str(e.value)


def test_the_onset_is_heard_not_guessed(tmp_path):
    """the timings of a take can be 60 ms off; the pauses and cuts follow the sound"""
    p, v = make(tmp_path); f = v / 'line-3.json'; j = json.loads(f.read_text())
    for k in ('character_start_times_seconds', 'character_end_times_seconds'): j['alignment'][k] = [x + .06 for x in j['alignment'][k]]
    f.write_text(json.dumps(j)); R = RR.resolve(p, v, None, tmp_path / 'root'); l = R['lines'][2]; assert abs(l['at'] + .15 / R['tempo'] - first(l)) < .015


# ── a reel without a voice: its lines stand on the screen, on the beat (Armaan, 28 December 2026) ──
SILENT = {'claim': 'This tower is built to *sway*.', 'wind': 'The wind pushes its top a whole meter.', 'ball': 'So a giant steel ball hangs inside.', 'stay': 'The tower moves, but the ball stays behind.', 'answer': 'Its pull brings the whole tower back.', 'end': 'To learn more, sign up today.'}


def quiet(tmp, text=SILENT, **more):
    p = tmp / 'plan'; p.mkdir(exist_ok=True); ids = list(text); beats = more.pop('beats', {}); P = {'slug': 'made-up-tower', 'kind': 'music', 'shape': None, 'track': 'Orbit', 'payoff': 'answer', 'hook': 'Built to sway', 'vo': {'lines': [{'id': k, 'text': t, **({'beats': beats[k]} if k in beats else {})} for k, t in text.items()]},
         'shots': [{'id': f's_{k}', 'on': k, 'place': 'city'} for k in ids[:-1]], 'cover': {'shot': 's_claim', 'at': .5}, **more}
    (p / 'plan.json').write_text(json.dumps(P)); (p / 'scene.ts').write_text('export const scene = {};\n'); (p / 'data.json').write_text('{}'); return RR.resolve(p, tmp / 'no-voice', None, tmp / 'root')


def test_a_reel_without_a_voice_goes_by_the_beat(tmp_path):
    R = quiet(tmp_path); L, b = R['lines'], R['beat']; near = lambda x, step: abs(x / step - round(x / step)) * step < .003
    assert R['kind'] == 'music' and 15 <= R['dur'] <= 28 and R['sounds'] == [] and all('file' not in l for l in L) and [w['w'] for w in L[0]['words']] == SILENT['claim'].replace('*', '').split() and L[0]['words'][-1]['key']
    for l in L[:-1]: assert near(l['at'], 2 * b) and all(near(w['s'], b / 2) for w in l['words']) and l['words'][0]['s'] == l['at']
    for l, m in zip(L, L[1:]): assert m['at'] - l['words'][-1]['s'] >= 1.1, 'time to read it'
    assert near(R['payoff'], 4 * b) and near(R['end_card'], 4 * b) and L[-1]['words'][-1]['e'] < R['dur'] - 1 and L[-1]['at'] > R['end_card']
    assert [s['at'] for s in R['shots']] == [l['at'] for l in L[:-1]]


def test_a_line_can_be_given_more_beats_and_the_length_has_an_end(tmp_path):
    a = quiet(tmp_path); b = quiet(tmp_path, beats={'wind': 12}); assert b['lines'][2]['at'] - b['lines'][1]['at'] == 6 and b['dur'] > a['dur']
    with pytest.raises(SystemExit, match='28'): quiet(tmp_path, beats={k: 16 for k in list(SILENT)[:-1]})
    with pytest.raises(SystemExit, match='15'): quiet(tmp_path, text={k: SILENT[k] for k in ('claim', 'answer', 'end')})


# ── a story with people: quicker, and the music can stop for a joke ──
def test_a_story_leaves_less_time_between_lines(tmp_path):
    text = {**{f'{k}1': t for k, t in list(TEXT.items())[:-2]}, 'claim2': TEXT['claim'], 'you': TEXT['you'], 'end': TEXT['end']}
    R, _ = go(tmp_path, text=text, shape='story', payoff='name1', shots=[{'id': f's_{k}', 'on': k, 'place': 'city'} for k in list(text)[:-1]], cover={'shot': 's_claim1', 'at': .5}, hush={'from': {'on': 'weigh1', 'word': 'cars', 'after': .4}, 'to': {'on': 'wind1'}})
    L = R['lines']; assert R['shape'] == 'story' and 32 <= R['dur'] <= 42 and first(L[1]) - last(L[0]) < .29; by = {l['id']: l for l in L}; assert abs(R['hush'][0] - by['weigh1']['words'][-1]['s'] - .4) < .01 and abs(R['hush'][1] - first(by['wind1'])) < .01


# ── reels that run round ──
ROUND = {**{k: t for k, t in TEXT.items() if k not in ('you', 'end')}, 'back': 'And every night the wind comes back for another try.'}


def turn(tmp, kind='education', speed=2.6, **k): return go(tmp, kind=kind, text=k.pop('text', ROUND), speed=speed, shots=[{'id': f's_{x}', 'on': x, 'place': 'city'} for x in ROUND], tone='curious', **k)


def test_a_reel_that_runs_round_ends_on_a_bar(tmp_path):
    R, _ = turn(tmp_path); bar = 4 * R['beat']; assert R['loop'] and R['dur'] % bar == 0 and 18 <= R['dur'] <= 36 and R['end_card'] > R['dur'] and R['shots'][-1]['end'] == R['dur'] and R['shots'][-1]['id'] == 's_back'
    assert 1 <= R['dur'] - last(R['lines'][-1]) <= 3.2 and abs(first(R['lines'][0]) - .12) < .02 and all(.05 <= first(b) - last(a) <= .55 for a, b in zip(R['lines'], R['lines'][1:]))
    half = R['beat'] / 2; p = next(l for l in R['lines'] if l['id'] == 'name'); assert abs(first(p) / half - round(first(p) / half)) * half < .02


def test_every_line_length_finds_a_short_wait(tmp_path):
    rest = []
    for i in range(12): d = tmp_path / str(i); d.mkdir(); R, _ = turn(d, speed=2.2 + .09 * i); rest.append(R['dur'] - last(R['lines'][-1]))
    assert max(rest) < 1.9 and min(rest) >= 1.09, rest


@pytest.mark.parametrize('speed, says', [(1.4, 'cut about'), (9, 'add about')])
def test_a_round_reel_of_the_wrong_length_says_what_to_do(tmp_path, speed, says):
    with pytest.raises(SystemExit) as e: turn(tmp_path, speed=speed)
    assert says in str(e.value)
