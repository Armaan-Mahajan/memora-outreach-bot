"""The four worked examples (reels/examples) must stay valid reels: the runbook sends the planner to them, one of each kind."""
import json, shutil, subprocess, sys
import pytest
from pathlib import Path
REELS = Path(__file__).resolve().parents[2]; EX = sorted((REELS / 'examples').iterdir()); sys.path[:0] = [str(REELS / 'remotion/tools'), str(REELS / 'plan')]
import resolve_reel as RR, test_resolve_reel as T
ids = [e.name for e in EX]


def run(*cmd, cwd=REELS):
    r = subprocess.run([sys.executable, *map(str, cmd)], cwd=cwd, capture_output=True, text=True); assert r.returncode == 0, r.stdout + r.stderr; return r.stdout


def test_there_is_one_of_each_kind(): P = [json.loads((e / 'plan.json').read_text()) for e in EX]; assert sorted('people' if p['shape'] == 'story' else p['kind'] for p in P) == ['app', 'line', 'music', 'people']


@pytest.mark.parametrize('ex', EX, ids=ids)
def test_its_numbers_are_worked_out(ex, tmp_path):
    shutil.copy(ex / 'compute.py', tmp_path); run('compute.py', cwd=tmp_path); assert json.loads((tmp_path / 'data.json').read_text()) == json.loads((ex / 'data.json').read_text())


@pytest.mark.parametrize('ex', EX, ids=ids)
def test_it_passes_every_check_before_the_voice(ex):
    run('plan/validate_plan.py', ex, 'config.json'); run('remotion/tools/lint_scene.py', ex)
    if json.loads((ex / 'plan.json').read_text())['kind'] == 'app': run('plan/validate_content.py', ex); run('plan/validate_capture.py', ex)


@pytest.mark.parametrize('ex', EX, ids=ids)
def test_it_fits_the_time_and_every_picture_can_be_worked_out(ex, tmp_path):
    p = json.loads((ex / 'plan.json').read_text()); v = tmp_path / 'voice'; v.mkdir(); music = p['kind'] == 'music'; cap = None
    if not music: T.take(v, {l['id']: l['text'] for l in p['vo']['lines']}, speed=3.5 if p['shape'] == 'story' else 2.9, tone=p['vo']['tone'])
    if p['kind'] == 'app':
        cap = tmp_path / 'cap'; cap.mkdir(); (cap / 'events.json').write_text(json.dumps({'events': [{'type': 'rec_start', 't': 0}, {'type': 'click', 'target': 'generate', 't': 4.4}, {'type': 'outline_open', 't': 4.7}, {'type': 'outline_done', 't': 8}, {'type': 'outline_scrolled', 't': 10}, {'type': 'rec_end', 't': 12}]}))
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=gray:s=264x172:d=12:r=30', '-pix_fmt', 'yuv420p', str(cap / 'clip.mp4')], check=True)
    out = tmp_path / 'root'; R = RR.resolve(ex, v, cap, out); assert 15 <= R['dur'] <= 28 if music else 50 <= R['dur'] <= 72 if p['shape'] == 'story' else 35 <= R['dur'] <= 40
    reel = out / 'src/reels' / p['slug']; there = REELS / 'remotion/src/reels' / f'zz-{p["slug"]}'; shutil.rmtree(there, ignore_errors=True); shutil.copytree(reel, there)
    try:
        js = "import { load, dry } from './tools/scene.mjs'; const { scene, R, kit } = await load(process.argv[1]); for (const s of R.shots) { const d = dry(kit, scene, R, s.id); console.log(s.id, d.inside); }"
        r = subprocess.run(['node', '--no-warnings', '--input-type=module', '-e', js, there.name], cwd=REELS / 'remotion', capture_output=True, text=True); assert r.returncode == 0, r.stderr; seen = dict(l.split() for l in r.stdout.splitlines() if l.strip())
        assert list(seen) == [s['id'] for s in p['shots']] and all(v == 'null' or float(v) > .3 for v in seen.values()), seen
    finally: shutil.rmtree(there, ignore_errors=True)


def test_the_music_example_is_true_to_the_second():
    """its picture is one real run of 16 seconds: from the line on which the balls are let go to the first beat of the answer"""
    ex = REELS / 'examples/r5-pendulum-wave'; p = json.loads((ex / 'plan.json').read_text()); lines, *_ = RR.silent(p['vo']['lines'], .5, [l['id'] for l in p['vo']['lines']].index(p['payoff'])); at = {l['id']: l['at'] for l in lines}
    assert at['again'] - at['go'] == json.loads((ex / 'data.json').read_text())['wait'] == 16
