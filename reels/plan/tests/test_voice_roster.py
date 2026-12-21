"""The outreach reels speak in the learning bot's voice (Armaan, 2026-12-21): one roster voice, Clyde."""
import json, os, subprocess, sys

HERE = os.path.dirname(__file__)
CFG = os.path.join(HERE, '..', '..', 'config.json')
sys.path.insert(0, HERE)
from test_teach_plan import plan


def test_roster_is_clyde_only():
    voices = json.load(open(CFG))['voices']
    assert [(v['name'], v['id']) for v in voices] == [('Clyde', 'wyWA56cQNU2KqUW4eCsI')]


def _validate(tmp_path, voice):
    d = tmp_path / 'r1-orbit-falling'; d.mkdir()
    p = plan(); p['vo']['voice'] = voice
    json.dump(p, open(d / 'plan.json', 'w'))
    return subprocess.run([sys.executable, os.path.join(HERE, '..', 'validate_plan.py'), str(d), CFG], capture_output=True, text=True).stdout


def test_old_voices_refused(tmp_path):
    for old in ('Justin Case', 'Lucan Rock'):
        sub = tmp_path / old.replace(' ', '_'); sub.mkdir()
        assert 'vo.voice must be one of the roster' in _validate(sub, old)


def test_clyde_accepted(tmp_path):
    assert 'vo.voice must be one of the roster' not in _validate(tmp_path, 'Clyde')
