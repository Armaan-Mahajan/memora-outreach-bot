"""python3 -m pytest reels/sound/test_sound.py   (needs numpy, ffmpeg)"""
import json, math, re, subprocess, sys
import numpy as np, pytest
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import sound as S
SR = S.SR; TRACKS = json.loads((HERE / 'tracks/tracks.json').read_text())
ends = [(n, b) for n, t in TRACKS.items() for b in range(int(math.ceil(31.8 / (60 / t['bpm']))), int(37.5 / (60 / t['bpm'])) + 1)]


def onset(x, a, b):
    """when the biggest jump in loudness between a and b happens, in seconds"""
    m = x.mean(1); h = SR // 500; e = np.array([np.log10((m[i:i + h] ** 2).mean() + 1e-7) for i in range(int(a * SR), int(b * SR), h)])
    return a + (int(np.argmax(e[3:] - e[:-3])) + 3) * h / SR


@pytest.mark.parametrize('name,beats', ends)
def test_music_ends_on_the_card_and_joins_cleanly(name, beats):
    end = beats * 60 / TRACKS[name]['bpm']; dur = end + 3.3; x, joints = S.music(name, end, dur)
    assert abs(len(x) / SR - dur) < .001 and x.shape[1] == 2
    assert abs(onset(x, end - .1, end + 1.2) - end) < .03
    step = np.abs(np.diff(x.mean(1))); loud = np.percentile(step, 99.9)
    for j in joints: assert step[int((j - .015) * SR):int((j - .002) * SR)].max() <= loud, f'a click at {j:.2f} s'
    bar = 240 / TRACKS[name]['bpm']; assert all(abs(j / bar - round(j / bar)) < .002 or abs(j - end) < .001 for j in joints), 'joints sit on bar lines'
    assert np.sqrt((x[int((end + 2.6) * SR):int((end + 3) * SR)] ** 2).mean()) < .35 * np.sqrt((x[int(8 * SR):int(20 * SR)] ** 2).mean()), 'rings out'


def tempo(x):
    """the tempo in the sound itself: the speed whose beats, half beats and quarter beats the sudden changes in the spectrum fall on best"""
    y = x.mean(1); w = np.hanning(1024); F = np.sqrt([np.abs(np.fft.rfft(y[i:i + 1024] * w)) for i in range(0, len(y) - 1024, 240)]); q = np.maximum(0, np.diff(F, axis=0, prepend=F[:1])).sum(1); q -= q.mean(); t = np.arange(len(q)) / 200
    c = np.arange(95, 135, .1); return c[np.argmax([sum(abs((q * np.exp(-2j * np.pi * t * b * k / 60)).sum()) for k in (1, 2, 4)) for b in c])]


def test_every_track_is_at_120():
    """Armaan, 28 December 2026"""
    for name, t in TRACKS.items(): assert t['bpm'] == 120 and abs(tempo(S.load(HERE / 'tracks' / t['file'])[:32 * SR]) - 120) < .15, name


def test_music_never_goes_quiet_on_the_way():
    for name in TRACKS:
        x, _ = S.music(name, 72 * 60 / TRACKS[name]['bpm'], 41); r = np.array([np.sqrt((x[i:i + SR // 2] ** 2).mean()) for i in range(0, int(36.5 * SR) - SR // 2, SR // 2)])
        assert 20 * np.log10(r.min() / np.median(r)) > -9, name


def test_loudness_agrees_with_ffmpeg(tmp_path):
    x, _ = S.music('Orbit', 35, 38); x = x * .4; S.save(tmp_path / 'a.wav', x)
    e = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(tmp_path / 'a.wav'), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary:')[1]
    assert abs(float(re.search(r'I:\s+(-?[\d.]+)', e)[1]) - S.loudness(x)) < .3 and abs(float(re.search(r'Peak:\s+(-?[\d.]+)', e)[1]) - S.true_peak(x)) < .3


def voice(dur, seed):
    """something with the spectrum and rhythm of speech: a buzzing tone through two formants, four syllables a second"""
    r = np.random.default_rng(seed); t = np.arange(int(dur * SR)) / SR; f = 115 * (1 + .1 * np.sin(2 * np.pi * .7 * t + seed)); p = 2 * np.pi * np.cumsum(f) / SR; x = sum(np.sin(k * p) / k * (np.exp(-((k * 115 - 600) / 350) ** 2) + .5 * np.exp(-((k * 115 - 1700) / 500) ** 2) + .1) for k in range(1, 40))
    return .2 * x * np.clip(np.sin(2 * np.pi * 2 * t) ** 2 + .15, 0, 1) + .002 * r.standard_normal(len(t))


def test_the_songs_a_reel_can_have():
    """Rockets went out on 2 January 2027 (Armaan). The list, the files and what the kit says are the same four."""
    assert list(TRACKS) == ['Orbit', 'Eclipse', 'Monolith', 'Daybreak'] and {p.name for p in (HERE / 'tracks').glob('*.mp3')} == {t['file'] for t in TRACKS.values()}
    for kit in ('KIT.md', 'KIT-BEFORE.md'): assert f"(tracks: {', '.join(TRACKS)})" in (HERE.parent / kit).read_text(), kit
    for p in (HERE.parent / 'examples').glob('*/plan.json'): assert json.loads(p.read_text())['track'] in TRACKS, p


@pytest.fixture(scope='module')
def reel(tmp_path_factory):
    d = tmp_path_factory.mktemp('reel'); (d / 'vo').mkdir(); T = TRACKS['Daybreak']; end = 34.0; at = [0.15, 3.5, 7, 10.25, 14, 17.5, 21, 24.5, 28, 34.15]; lines = []
    for i, a in enumerate(at):
        L = 1.75 if i == 9 else 2.9; S.save(d / f'vo/line-{i + 1}.wav', np.stack([voice(L, i)] * 2, 1) * (.4 if i % 2 else 1)); lines.append({'id': f'l{i + 1}', 'at': a, 'dur': L, 'file': f'line-{i + 1}.wav'})
    R = {'track': 'Daybreak', 'bpm': T['bpm'], 'beat': 60 / T['bpm'], 'dur': 37.0, 'end_card': end, 'payoff': 24.5, 'lines': lines, 'shots': [{'id': f's{i}', 'place': 'desk' if i in (3, 4, 7) else 'lab', 'at': a, 'end': b} for i, (a, b) in enumerate(zip([0, 3.5, 7, 10.25, 14, 17.5, 21, 24.5, 28], [3.5, 7, 10.25, 14, 17.5, 21, 24.5, 28, 34]))],
         'sounds': [{'play': 'tick', 'at': 8.0, 'times': 12, 'over': 1.2, 'climb': 12}, {'play': 'clank', 'at': 15.2, 'gain': -2}, {'play': 'bell', 'at': 22, 'note': 2}, {'play': 'rise', 'at': 24.5}]}
    (d / 'resolved.json').write_text(json.dumps(R)); return d, R


def test_mix_is_loud_enough_clean_and_the_voice_is_on_top(reel):
    d, R = reel; m = S.mix(R, d / 'vo'); x = m['mix']
    assert abs(len(x) / SR - R['dur']) < .001 and x.shape[1] == 2 and np.isfinite(x).all()
    assert abs(S.loudness(x) + 15) < 1 and S.true_peak(x) <= -1.5
    assert all(v >= 6 for v in m['clear'].values()), m['clear']
    lv = [20 * np.log10(np.sqrt((m['voice'][int(l['at'] * SR):int((l['at'] + l['dur']) * SR)] ** 2).mean())) for l in R['lines']]
    assert max(lv) - min(lv) < 2.5, 'every line is said equally loud'


def test_the_beat_is_easy_to_hear_under_the_voice(reel):
    """the music sits 6 to 9 dB under the voice (it was about 12 until 28 December 2026)"""
    d, R = reel; m = S.mix(R, d / 'vo'); talk = lambda x: 10 * np.log10(np.mean(np.concatenate([x[int((l['at'] + .1) * SR):int((l['at'] + l['dur'] - .1) * SR)].mean(1) ** 2 for l in R['lines'][1:-1]]))); assert 6 <= talk(m['voice']) - talk(m['music']) <= 9.5, talk(m['voice']) - talk(m['music'])


def test_the_music_keeps_its_level_when_the_voice_pauses(reel):
    d, R = reel; m = S.mix(R, d / 'vo')['music'].mean(1); x = S.music(R['track'], R['end_card'], R['dur'])[0].mean(1); db = lambda y, a, b: 10 * np.log10((y[int(a * SR):int(b * SR)] ** 2).mean()); L = R['lines']; dip = (R['payoff'] - 2.2 * R['beat'], R['payoff'] + .1)
    spans = [(l['at'] + .2, l['at'] + l['dur'] - .2) for l in L] + [(a['at'] + a['dur'], b['at']) for a, b in zip(L, L[1:])] + [(R['dur'] - 1, R['dur'] - .4)]; g = [db(m, a, b) - db(x, a, b) for a, b in spans if b < dip[0] or a > dip[1]]
    assert len(g) > 14 and max(g) - min(g) < .8, [round(v, 1) for v in g]


def test_the_music_stops_for_a_joke(reel):
    d, R = reel; m = S.mix({**R, 'hush': [15, 17]}, d / 'vo')['music'].mean(1); rms = lambda a, b: np.sqrt((m[int(a * SR):int(b * SR)] ** 2).mean()); assert rms(15.05, 16.9) < .001 * rms(12, 14.8) and rms(17.05, 18.5) > .5 * rms(12, 14.8)


def test_a_reel_without_a_voice_is_the_music_alone(reel, tmp_path):
    """Armaan, 28 December 2026: "voiceless reels daily with just the backing music" """
    _, R = reel; Q = {**{k: v for k, v in R.items() if k not in ('sounds', 'lines')}, 'kind': 'music', 'sounds': [], 'lines': [{'id': 'a', 'at': 0, 'dur': 3}]}; (tmp_path / 'r.json').write_text(json.dumps(Q))
    p = subprocess.run([sys.executable, str(HERE / 'sound.py'), str(tmp_path / 'r.json'), str(tmp_path / 'none'), str(tmp_path / 'x.wav')], capture_output=True, text=True); assert p.returncode == 0, p.stderr; x = S.load(tmp_path / 'x.wav')
    assert abs(len(x) / SR - R['dur']) < .001 and abs(S.loudness(x) + 14.4) < .6 and S.true_peak(x) <= -1.5; y = S.music(R['track'], R['end_card'], R['dur'])[0]; a, b = int(4 * SR), int(20 * SR); same = np.corrcoef(x[a:b].mean(1), y[a:b].mean(1))[0, 1]; assert same > .97, same


def test_air_moves_only_into_another_place(reel):
    _, R = reel; A = S.automatic({**R, 'sounds': []}); air = [s['at'] for s in A if s['play'] in ('whoosh', 'swish', 'gust', 'rise')]; S0 = R['shots']; new = [b['at'] for a, b in zip(S0, S0[1:]) if a['place'] != b['place']]
    assert air == new and R['payoff'] in new and [s['at'] for s in A if s['play'] == 'boom'] == [.012, R['payoff']]
    same = {**R, 'sounds': [], 'shots': [{**s, 'place': 'lab'} for s in S0]}; assert [(s['play'], s['at']) for s in S.automatic(same)] == [('boom', .012), ('crash', .012), ('boom', R['payoff']), ('crash', R['payoff'])]


def test_command_writes_the_file_and_says_what_is_wrong(reel):
    d, R = reel; go = lambda f: subprocess.run([sys.executable, str(HERE / 'sound.py'), str(f), str(d / 'vo'), str(d / 'sound.wav')], capture_output=True, text=True)
    p = go(d / 'resolved.json'); assert p.returncode == 0, p.stderr; assert (d / 'sound.wav').stat().st_size > 37 * SR * 4 * .99
    for bad, words in (({'play': 'explosion', 'at': 3}, 'boom'), ({'play': 'tick', 'at': 99}, '37'), ({'play': 'tick', 'at': 3, 'gian': 2}, 'gian')):
        (d / 'bad.json').write_text(json.dumps({**R, 'sounds': [bad]})); p = go(d / 'bad.json'); assert p.returncode == 1 and words in p.stderr and 'Traceback' not in p.stderr, p.stderr


def test_every_effect_is_documented_and_lands_on_its_moment():
    fx = json.loads((HERE / 'sfx/sfx.json').read_text()); assert set(fx) == {p.stem for p in (HERE / 'sfx').glob('*.flac')} and len(fx) >= 20
    for n, d in fx.items():
        x = S.load(HERE / f'sfx/{n}.flac'); assert d['about'] and .05 < len(x) / SR < 4.5, n
        assert abs(20 * np.log10(np.abs(x).max())) < .6, f'{n}: peak at 0 dB'; assert np.abs(x[-int(.004 * SR):]).max() < .02 and np.abs(x[0]).max() < .2, f'{n}: starts and ends without a click'
        e = np.array([(x[i:i + 480] ** 2).mean() for i in range(0, len(x) - 480, 240)]); top = np.argmax(e) * 240 / SR; assert abs(top - d['hit']) < d.get('slack', .06), f'{n}: loudest at {top:.2f} s, not at {d["hit"]}'


def test_the_peak_between_samples_is_found_fast_at_any_length():
    """a reel's length is any number of samples; some of them made this ten times slower (51 s a reel)"""
    import time
    n = 1834087; x = np.sin(2 * np.pi * np.arange(n) / 4 + np.pi / 4)[:, None] * .5 * np.minimum(1, np.minimum(np.arange(n), n - 1 - np.arange(n)) / 4800)[:, None]; t = time.time(); p = S.true_peak(np.repeat(x, 2, 1)); took = time.time() - t
    assert abs(p - 20 * np.log10(.5)) < .02 and abs(x).max() < .36 and took < 2.5, (p, took)


def test_a_reel_that_runs_round_does_not_fade_or_end(reel):
    """its last moment leads into its first: the music goes on, there is no closing hit, and what rings past the end rings on at the start"""
    d, R = reel; dur = 2 * int(R['lines'][-1]['at'] // 2) + 4; Q = {**R, 'dur': float(dur), 'end_card': dur + .11, 'loop': True, 'shots': [s for s in R['shots'] if s['at'] < dur], 'sounds': []}; m = S.mix(Q, d / 'vo'); x = m['music']; db = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)
    assert abs(db(x[-S.S(.5):]) - db(x[:S.S(.5)])) < 8 and db(m['mix'][-S.S(.1):]) > -40; q = {**Q, 'sounds': [{'play': 'boom', 'at': dur - .2}]}; assert np.abs(S.effects(q)[:S.S(.5)]).max() > 10 * np.abs(S.effects({**q, 'loop': False})[:S.S(.5)]).max()


@pytest.mark.parametrize('n', range(9, 41))
def test_there_is_music_for_every_length(n): b = S.bars(n, True); assert len(b) == n and b[0] == 0 and max(b) < 16
