"""The worked example (reels/examples/r1-orbit-falling) must stay a valid teach reel: the runbook points the routine at it."""
import os, subprocess, sys
import pytest
HERE = os.path.dirname(os.path.abspath(__file__))
REELS = os.path.normpath(os.path.join(HERE, '..', '..'))
EX = os.path.join(REELS, 'examples', 'r1-orbit-falling')


def run(*cmd, cwd=REELS):
    r = subprocess.run([sys.executable, *cmd], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def test_compute_asserts_its_claims():
    assert 'ok  gravity at 400 km is about 90%' in run('compute.py', cwd=EX)


@pytest.mark.parametrize('cmd', [['plan/validate_plan.py', EX, 'config.json'], ['plan/validate_content.py', EX],
                                 ['plan/validate_capture.py', EX], ['remotion/tools/lint_reel.py', EX]])
def test_example_passes(cmd):
    run(*cmd)
