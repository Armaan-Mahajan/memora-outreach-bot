"""resolve_plan.py for teach reels: line ids, "at": "next", scenes whose length fits their lines ("dur": "fit")."""
import json, os, pathlib, subprocess, sys
import pytest

TOOL = pathlib.Path(__file__).with_name('resolve_plan.py')


def _audio(path, dur):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=22050:cl=mono', '-t', f'{dur}', '-q:a', '9', str(path)], check=True)


@pytest.fixture(scope='module')
def clip(tmp_path_factory):
    d = tmp_path_factory.mktemp('clip'); p = d / 'clip.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'color=c=gray:s=264x172:d=10', '-pix_fmt', 'yuv420p', str(p)], check=True)
    return p


def run(tmp_path, clip, timeline, lines, durs, **extra):
    """lines: plan vo lines; durs: each line's audio length. Returns (returncode, resolved or stderr)."""
    plan_dir, cap, tts, out = (tmp_path / n for n in ('plan', 'cap', 'tts', 'out'))
    for d in (plan_dir, cap, tts, out): d.mkdir()
    (cap / 'clip.mp4').symlink_to(clip)
    json.dump({'events': [{'type': 'rec_start', 't': 0}, {'type': 'click', 'target': 'generate', 't': 2}, {'type': 'rec_end', 't': 10}]},
              open(cap / 'events.json', 'w'))
    man = []
    for n, (L, d) in enumerate(zip(lines, durs), 1):
        _audio(tts / f'line-{n}.mp3', d)
        words = L['text'].split(); step = d / len(words)
        chars, st, en, k = [], [], [], 0
        for w in ' '.join(words):
            chars.append(w); st.append(round(k * step / 8, 3)); en.append(round((k + 1) * step / 8, 3)); k += 1
        json.dump({'text': L['text'], 'alignment': {'characters': chars, 'character_start_times_seconds': st, 'character_end_times_seconds': en}},
                  open(tts / f'line-{n}.json', 'w'))
        man.append({'n': n, 'file': f'line-{n}.mp3'})
    json.dump({'lines': man}, open(tts / 'manifest.json', 'w'))
    plan = {'slug': 'r1-test-reel', 'feature': 'course', 'timeline': timeline, 'vo': {'voice': 'Justin Case', 'lines': lines},
            'thumbnail': {'seg': 'ask', 'at': 0.8}, **extra}
    plan = {k: v for k, v in plan.items() if v is not None}
    json.dump(plan, open(plan_dir / 'plan.json', 'w'))
    p = subprocess.run([sys.executable, str(TOOL), str(plan_dir), str(cap), str(tts)], capture_output=True, text=True,
                       env={**os.environ, 'REEL_OUT_ROOT': str(out)})
    if p.returncode: return p.returncode, p.stderr + p.stdout
    return 0, json.load(open(out / 'src' / 'reels' / 'r1-test-reel' / 'resolved.json'))


TL = [{'id': 'hook', 'kind': 'scene', 'dur': 3}, {'id': 'ask', 'kind': 'footage', 'from': 'rec_start', 'to': 'rec_end'},
      {'id': 'teach', 'kind': 'scene', 'dur': 'fit'}, {'id': 'outro', 'kind': 'scene', 'dur': 3}]


def test_next_follows_previous_line(tmp_path, clip):
    lines = [{'id': 'hook', 'text': 'Orbit is falling.', 'at': 'seg:hook+0.2'}, {'id': 'two', 'text': 'It never stops.', 'at': 'next'}]
    rc, R = run(tmp_path, clip, TL, lines, [1.5, 1.2])
    assert rc == 0, R
    a, b = R['vo']['lines']
    assert b['at'] == pytest.approx(a['at'] + a['dur'] + 0.15, abs=0.01)


def test_fit_scene_covers_its_lines(tmp_path, clip):
    lines = [{'id': 'hook', 'text': 'Orbit is falling.', 'at': 'seg:hook+0.2'},
             {'id': 't1', 'text': 'Throw a ball sideways.', 'at': 'seg:teach'}, {'id': 't2', 'text': 'Faster and it lands further.', 'at': 'next'},
             {'id': 't3', 'text': 'Fast enough and the ground curves away.', 'at': 'next'}]
    rc, R = run(tmp_path, clip, TL, lines, [1.5, 2.0, 2.5, 3.0])
    assert rc == 0, R
    teach = next(s for s in R['segments'] if s['id'] == 'teach')
    last = R['vo']['lines'][-1]
    assert teach['end'] == pytest.approx(last['at'] + last['dur'] + 0.6, abs=0.01)
    outro = next(s for s in R['segments'] if s['id'] == 'outro')
    assert outro['start'] == pytest.approx(teach['end'], abs=0.001)


def test_fit_scene_without_lines_uses_min(tmp_path, clip):
    tl = TL[:2] + [{'id': 'teach', 'kind': 'scene', 'dur': 'fit', 'min': 2.5}, TL[3]]
    rc, R = run(tmp_path, clip, tl, [{'id': 'hook', 'text': 'Orbit is falling.', 'at': 'seg:hook+0.2'}], [1.5])
    assert rc == 0, R
    teach = next(s for s in R['segments'] if s['id'] == 'teach')
    assert teach['end'] - teach['start'] == pytest.approx(2.5, abs=0.001)


def test_line_ids_carried(tmp_path, clip):
    lines = [{'id': 'hook', 'text': 'Orbit is falling.', 'at': 'seg:hook+0.2'}, {'text': 'No id here.', 'at': 'next'}]
    rc, R = run(tmp_path, clip, TL, lines, [1.5, 1.0])
    assert rc == 0, R
    assert [l.get('id') for l in R['vo']['lines']] == ['hook', None]


def test_duplicate_line_id_refused(tmp_path, clip):
    lines = [{'id': 'hook', 'text': 'Orbit is falling.', 'at': 'seg:hook+0.2'}, {'id': 'hook', 'text': 'Again.', 'at': 'next'}]
    rc, err = run(tmp_path, clip, TL, lines, [1.5, 1.0])
    assert rc and 'line id "hook"' in err


def test_next_on_first_line_refused(tmp_path, clip):
    rc, err = run(tmp_path, clip, TL, [{'id': 'hook', 'text': 'Orbit is falling.', 'at': 'next'}], [1.5])
    assert rc and '"next"' in err


def test_fixed_scenes_unchanged(tmp_path, clip):
    """plans without "fit" / "next" lay out exactly as before"""
    tl = [{'id': 'hook', 'kind': 'scene', 'dur': 2.5}, {'id': 'ask', 'kind': 'footage', 'from': 'rec_start', 'to': 'rec_end', 'max': 5},
          {'id': 'outro', 'kind': 'scene', 'dur': 3}]
    lines = [{'text': 'One.', 'at': 'seg:hook+0.3'}, {'text': 'Two.', 'at': 'ev:click:generate'}, {'text': 'Three.', 'end': 'end-1.0'}]
    rc, R = run(tmp_path, clip, tl, lines, [1.0, 1.0, 1.0])
    assert rc == 0, R
    assert [(s['start'], s['end']) for s in R['segments']] == [(0, 2.5), (2.5, 7.5), (7.5, 10.5)]
    a, b, c = R['vo']['lines']
    assert (a['at'], b['at']) == (0.3, 3.5) and c['at'] == pytest.approx(10.5 - 1.0 - c['dur'], abs=0.002)
    assert R['marks']['click:generate'] == 3.5


TEACH_META = {'kicker': 'Orbits', 'title': 'Orbit is *falling*', 'subtitle': 'you keep missing the ground', 'reveal': 'Falling, *forever*'}


def test_teach_plan_writes_meta_and_scene_cover(tmp_path, clip):
    lines = [{'id': 'hook', 'text': 'Orbit is falling.', 'at': 'seg:hook+0.2'}]
    rc, R = run(tmp_path, clip, TL, lines, [1.5], **TEACH_META, thumbnail={'seg': 'hook', 'at': 0.5})
    assert rc == 0, R
    assert R['meta'] == TEACH_META
    assert R['thumbs'] == [{'name': 'thumbnail', 't': 1.5, 'seg': 'hook'}]


def test_teach_plan_default_cover_is_the_hook(tmp_path, clip):
    lines = [{'id': 'hook', 'text': 'Orbit is falling.', 'at': 'seg:hook+0.2'}]
    rc, R = run(tmp_path, clip, TL, lines, [1.5], **TEACH_META, thumbnail=None)
    assert rc == 0, R
    assert R['thumbs'][0]['seg'] == 'hook'
