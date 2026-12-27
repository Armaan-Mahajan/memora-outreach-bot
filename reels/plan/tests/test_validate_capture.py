"""python3 -m pytest reels/plan/tests/test_validate_capture.py   A made-up recording."""
import copy, json, subprocess, sys
import pytest
from pathlib import Path
TOOL = Path(__file__).resolve().parents[1] / 'validate_capture.py'
PLAN = {'slug': 'r1-x', 'kind': 'app', 'app': {'feature': 'course', 'on': 'how', 'from': 'click:send', 'to': 'open'}}
CAP = {'name': 'r1-x', 'start_url': '/agent', 'viewport': {'w': 1320, 'h': 860}, 'steps': [{'do': 'click', 'target': {'css': 'textarea'}, 'as': 'box'}, {'do': 'type', 'text': 'Teach me orbits'}, {'do': 'click', 'target': {'text': 'Send'}, 'as': 'send'}, {'do': 'wait', 'for': {'text': 'Outline'}, 'mark': 'open'}, {'do': 'pause', 'ms': 900}]}


def run(tmp, p=PLAN, c=CAP):
    (tmp / 'plan.json').write_text(json.dumps(p)); (tmp / 'capture.json').write_text(json.dumps(c)); r = subprocess.run([sys.executable, str(TOOL), str(tmp)], capture_output=True, text=True); return r.returncode, r.stdout + r.stderr


def test_a_good_recording_passes(tmp_path):
    code, out = run(tmp_path); assert code == 0, out


@pytest.mark.parametrize('feature,start,ok', [('course', '/agent', True), ('course', '/quizzes', False), ('quiz', '/quizzes/ai-gen', True), ('quiz', '/agent', False), ('flashcards', '/flashcards', True), ('nothing', '/agent', False)])
def test_it_starts_where_the_feature_lives(tmp_path, feature, start, ok):
    p = copy.deepcopy(PLAN); p['app']['feature'] = feature; code, out = run(tmp_path, p, {**CAP, 'start_url': start}); assert (code == 0) == ok, out
    if not ok: assert feature in out or start in out


def test_other_mistakes_are_named(tmp_path):
    for more, word in (({'start_url': 'https://example.com'}, 'path'), ({'name': 'r2-y'}, 'r1-x'), ({'base': 'x'}, 'base'), ({'steps': CAP['steps'] + [{'do': 'dance'}]}, 'dance'), ({'steps': [{'do': 'speed', 'k': 'fast'}] + CAP['steps']}, 'never ended')):
        code, out = run(tmp_path, PLAN, {**CAP, **more}); assert code == 1 and word in out, (more, out)
