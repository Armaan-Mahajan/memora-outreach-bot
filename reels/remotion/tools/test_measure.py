"""python3 -m pytest reels/remotion/tools/test_measure.py   (needs numpy, Pillow)"""
import json, sys
import numpy as np, pytest
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure as M

SHOTS = [{'id': 'moves', 'place': 'desk', 'at': 0, 'end': 4}, {'id': 'other', 'place': 'bay', 'at': 4, 'end': 9}]


def made(tmp, paint, facts=None, shots=SHOTS, app=None):
    """a strip of pictures, two a second, and what the dry run found; paint(shot, t) → 171 x 96 greys"""
    out = tmp / 'out'; (out / 'strip').mkdir(parents=True); dur = shots[-1]['end']
    for i in range(int(dur * 2)):
        t = i / 2; s = next(s for s in shots if s['at'] <= t < s['end']); Image.fromarray(np.clip(paint(s['id'], t), 0, 255).astype(np.uint8), 'L').convert('RGB').resize((192, 342)).save(out / 'strip' / f'{i:04d}.jpg', quality=95)
    f = {s['id']: {'inside': .8, 'ms': 1500, 'frames': int((s['end'] - s['at']) * 30)} for s in shots}
    for k, v in (facts or {}).items(): f[k].update(v)
    (out / 'facts.json').write_text(json.dumps(f)); return {'shots': shots, 'dur': dur, 'end_card': dur, **({'app': app} if app else {})}, out


def bar(speed, level=110, width=20):
    """a light bar moving over a grey ground"""
    def paint(_, t): p = np.full((171, 96), level, float); x = int(10 + speed * t) % 76; p[40:130, x:x + width] = level + 80; return p
    return paint


def test_a_moving_reel_passes(tmp_path):
    R, out = made(tmp_path, bar(20)); bad, warn, rows = M.measure(R, out); assert bad == [] and warn == [] and [r['id'] for r in rows] == ['moves', 'other'] and all(r['moves'] > 6 for r in rows)


def test_a_shot_that_stands_still_is_refused_by_name(tmp_path):
    R, out = made(tmp_path, lambda s, t: bar(20)(s, t) if s == 'moves' else bar(0)(s, t)); bad, _, _ = M.measure(R, out); assert len(bad) == 1 and '"other"' in bad[0] and 'stands still' in bad[0]


def test_a_slow_shot_is_only_a_warning(tmp_path):
    R, out = made(tmp_path, bar(3)); bad, warn, _ = M.measure(R, out); assert bad == [] and len(warn) == 2 and 'moves little' in warn[0]


def test_a_shot_that_stops_half_way_is_named(tmp_path):
    R, out = made(tmp_path, lambda s, t: bar(20)(s, t if s == 'moves' else min(t, 5.5))); bad, warn, _ = M.measure(R, out); assert any('"other"' in x and 'from 5' in x for x in bad + warn), (bad, warn)


@pytest.mark.parametrize('level,word', [(4, 'black'), (235, 'white')])
def test_nearly_black_or_white_is_refused(tmp_path, level, word):
    R, out = made(tmp_path, lambda s, t: bar(20, 110 if s == 'moves' else level, 3 if s == 'other' else 20)(s, t)); bad, _, _ = M.measure(R, out); assert any('"other"' in x and word in x for x in bad), bad


def test_a_subject_behind_the_words_is_refused(tmp_path):
    R, out = made(tmp_path, bar(20), {'other': {'inside': .1}}); bad, _, _ = M.measure(R, out); assert len(bad) == 1 and '"other"' in bad[0] and 'captions' in bad[0]
    assert '430 to 1490' in bad[0] and '150 to 1270' in M.measure({**R, 'kind': 'story'}, out)[0][0]
    (tmp_path / 'b').mkdir(); R, out = made(tmp_path / 'b', bar(20), {'other': {'inside': None}}); assert M.measure(R, out)[0] == []


def test_what_is_under_the_app_window_is_not_judged(tmp_path):
    R, out = made(tmp_path, lambda s, t: bar(20)(s, t) if s == 'moves' else bar(0)(s, t), {'other': {'inside': .1}}, app={'at': 4, 'end': 9}); assert M.measure(R, out)[0] == []


def test_a_reel_that_takes_too_long_to_draw_is_refused(tmp_path):
    R, out = made(tmp_path, bar(20), {'other': {'ms': 90000}}); bad, _, _ = M.measure(R, out); assert len(bad) == 1 and '45 min' in bad[0] and '"other"' in bad[0]


def test_the_command_prints_a_table(tmp_path, capsys):
    R, out = made(tmp_path, bar(20)); (tmp_path / 'resolved.json').write_text(json.dumps(R)); M.main([str(tmp_path), str(out)]); o = capsys.readouterr().out; assert 'moves' in o and 'min to draw' in o
    R, out = made(tmp_path / 'z', bar(0)); (tmp_path / 'z/resolved.json').write_text(json.dumps(R))
    with pytest.raises(SystemExit) as e: M.main([str(tmp_path / 'z'), str(out)])
    assert e.value.code == 1
