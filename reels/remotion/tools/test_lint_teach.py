"""lint_reel.py on teach reels: the teach kit and data imports, <TeachReel>, a 3D picture, the app part in <Seg>s."""
import json, pathlib, subprocess, sys

TOOL = pathlib.Path(__file__).with_name('lint_reel.py')
TL = [{'id': 'hook', 'kind': 'scene', 'dur': 3.5}, {'id': 'ask', 'kind': 'footage', 'from': 'rec_start', 'to': 'results_open'},
      {'id': 'turn', 'kind': 'footage', 'from': 'results_open', 'to': 'rec_end'}, {'id': 'teach', 'kind': 'scene', 'dur': 'fit'},
      {'id': 'outro', 'kind': 'scene', 'dur': 3}]
GOOD = """import React from 'react';
import { useCurrentFrame } from 'remotion';
import { AppWindow, Seg, TeachReel, TEACH_WINDOW, teachVo } from '../../kit';
import type { Resolved } from '../../kit';
import { Stage3D, beats, plane } from '../../teach';
import D from './data.json';
import Rj from './resolved.json';
const B = beats(teachVo(Rj as unknown as Resolved));
const Scene: React.FC = () => { const f = useCurrentFrame(); return <Stage3D P={plane(540, 940, 640)} end={B.end}>{null}</Stage3D>; };
const Reel: React.FC<{ R: Resolved }> = ({ R }) =>
  <TeachReel R={R} scene={<Scene />} show={B.line('payoff') + 0.9}>
    <Seg R={R} id="ask"><AppWindow R={R} id="ask" layout={TEACH_WINDOW} /></Seg>
    <Seg R={R} id="turn"><AppWindow R={R} id="turn" layout={TEACH_WINDOW} /></Seg>
  </TeachReel>;
export default Reel;
"""


def lint(tmp_path, code, timeline=TL):
    json.dump({'slug': 'r1-x', 'timeline': timeline, 'vo': {'lines': [{'text': 'So I asked Memora.'}]}}, open(tmp_path / 'plan.json', 'w'))
    (tmp_path / 'Reel.tsx').write_text(code)
    r = subprocess.run([sys.executable, str(TOOL), str(tmp_path)], capture_output=True, text=True)
    return r.returncode, r.stdout


def test_good_teach_reel_passes(tmp_path):
    rc, out = lint(tmp_path, GOOD)
    assert rc == 0, out


def test_teach_reel_needs_teachreel(tmp_path):
    rc, out = lint(tmp_path, GOOD.replace('<TeachReel R={R} scene={<Scene />} show={B.line(\'payoff\') + 0.9}>', '<>').replace('</TeachReel>', '</>'))
    assert rc == 1 and '<TeachReel' in out


def test_teach_reel_needs_3d(tmp_path):
    rc, out = lint(tmp_path, GOOD.replace('<Stage3D P={plane(540, 940, 640)} end={B.end}>{null}</Stage3D>', '<div />'))
    assert rc == 1 and 'Stage3D' in out


def test_teach_reel_needs_footage_segs(tmp_path):
    rc, out = lint(tmp_path, GOOD.replace('<Seg R={R} id="turn"><AppWindow R={R} id="turn" layout={TEACH_WINDOW} /></Seg>', ''))
    assert rc == 1 and '"turn"' in out


def test_other_imports_still_refused(tmp_path):
    rc, out = lint(tmp_path, GOOD.replace("import D from './data.json';", "import D from '../../../secrets.json';"))
    assert rc == 1 and 'not allowed' in out
