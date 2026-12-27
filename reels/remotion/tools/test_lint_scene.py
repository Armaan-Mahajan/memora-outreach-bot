"""python3 -m pytest reels/remotion/tools/test_lint_scene.py"""
import json, subprocess, sys
import pytest
from pathlib import Path
TOOL = Path(__file__).resolve().parent / 'lint_scene.py'
GOOD = """// a made-up scene
import { type Scene, orbit, polar } from '../../scene';
import data from './data.json';
import { tower } from './tower';
export const scene: Scene = { a: { cam: orbit({ size: 4 }), draw: (g, s) => { g.ball([0, data.h, 0], .5); tower(g, s.t); } } };
"""


def run(tmp, src=GOOD, more=None, data='{"h": 2}'):
    d = tmp / 'r1-x'; d.mkdir(exist_ok=True); (d / 'scene.ts').write_text(src) if src is not None else None; (d / 'data.json').write_text(data); (d / 'tower.ts').write_text('import { V0 } from "../../scene";\nexport const tower = (g: any, t: number) => g.ball(V0, t);\n')
    for n, t in (more or {}).items(): (d / n).write_text(t)
    r = subprocess.run([sys.executable, str(TOOL), str(d)], capture_output=True, text=True); return r.returncode, r.stdout + r.stderr


def test_a_scene_that_uses_the_kit_and_its_own_files_passes(tmp_path):
    code, out = run(tmp_path); assert code == 0, out


def test_a_missing_scene_is_named(tmp_path):
    code, out = run(tmp_path, None); assert code == 1 and 'scene.ts is missing' in out
    code, out = run(tmp_path, GOOD.replace('export const scene', 'const scene')); assert code == 1 and 'export const scene' in out


@pytest.mark.parametrize('line,word', [
    ("import * as THREE from 'three';", 'three'), ("import fs from 'fs';", 'fs'), ("import x from '../r2-other/scene';", 'r2-other'), ("import y from '../../words/Reel';", 'words'), ("export * from 'react';", 'react'),
    ("const a = Math.random();", 'rand('), ("const a = Date.now();", 'moment'), ("const a = new Date();", 'moment'), ("const a = performance.now();", 'moment'), ("setTimeout(() => {}, 5);", 'moment'),
    ("fetch('/x');", 'network'), ("const a = 'https://example.com/x.png';", 'network'), ("const a = localStorage.x;", 'network'), ("const a = eval('1');", 'eval'), ("const a = await import('./x');", 'eval'), ("const a = process.env.HOME;", 'Node'), ("const a = require('x');", 'Node'), ("const a = globalThis;", 'Node'), ("const a = document.title;", 'network'),
])
def test_what_a_scene_may_not_do(tmp_path, line, word):
    code, out = run(tmp_path, GOOD.replace('export const scene', line + '\nexport const scene')); assert code == 1 and word in out, out
    code, out = run(tmp_path, more={'other.ts': line + '\nexport {};\n'}); assert code == 1 and 'other.ts' in out, out


def test_words_like_those_in_a_comment_or_a_name_are_fine(tmp_path):
    code, out = run(tmp_path, GOOD.replace('// a made-up scene', '// the process: fetch the ball, evaluate (see https://example.com), Math.random is not allowed\n/* new Date() */').replace("export const scene", "const processing = 1, prefetch = 2, words = ['the window', 'performance', 'Date'];\nexport const scene")); assert code == 0, out


def test_code_that_would_never_be_copied_is_named(tmp_path):
    code, out = run(tmp_path, more={'Reel.tsx': 'export default 1;'}); assert code == 1 and 'Reel.tsx' in out
    code, out = run(tmp_path, GOOD.replace("'./tower'", "'./towers'")); assert code == 1 and './towers' in out


def test_labels_make_no_claims_about_memora_and_no_pressure(tmp_path):
    for bad in ("g.label('only 3 spots left', [0, 1, 0]);", "g.label('thousands of students', [0, 1, 0]);", "g.label('12,000 learners', [0, 1, 0]);"):
        code, out = run(tmp_path, GOOD.replace('tower(g, s.t);', bad)); assert code == 1 and 'label' in out, (bad, out)
    code, out = run(tmp_path, GOOD.replace('tower(g, s.t);', "g.label('12 people', [0, 1, 0]);")); assert code == 0, out
