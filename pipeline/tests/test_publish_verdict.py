"""publish.py verdict-sql: the chat verdict on today's image drafts, as one UPDATE that touches only pending drafts."""
import json
import os
import subprocess
import sys

import pytest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'publish.py')
A = '3f2b9c1e-8a4d-4c2b-9e7f-1a2b3c4d5e6f'
B = '0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d'


def run(tmp_path, verdict):
    f = tmp_path / 'images-verdict.json'
    f.write_text(verdict if isinstance(verdict, str) else json.dumps(verdict))
    return subprocess.run([sys.executable, SCRIPT, 'verdict-sql', '--verdict', str(f)], capture_output=True, text=True)


def test_verdict_sql_sets_each_draft(tmp_path):
    p = run(tmp_path, {'approved': [A], 'rejected': [B]})
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip() == (
        "update outreach_drafts d set status = v.status, updated_at = now() "
        f"from (values ('{A}'::uuid, 'approved'), ('{B}'::uuid, 'rejected')) v(id, status) "
        "where d.id = v.id and d.status = 'pending' returning d.id, d.status;")


def test_verdict_sql_takes_one_side_only(tmp_path):
    p = run(tmp_path, {'approved': [], 'rejected': [A, B]})
    assert p.returncode == 0 and f"('{B}'::uuid, 'rejected')" in p.stdout


@pytest.mark.parametrize('verdict', [
    {'approved': [A.upper()], 'rejected': []},
    {'approved': ['not-a-uuid'], 'rejected': []},
    {'approved': [A], 'rejected': [A]},
    {'approved': [A, A], 'rejected': []},
    {'approved': [], 'rejected': []},
    {'approved': [A]},
    {'approved': A, 'rejected': []},
    '{not json',
])
def test_verdict_sql_refuses(tmp_path, verdict):
    p = run(tmp_path, verdict)
    assert p.returncode == 2 and p.stdout == '', verdict


def test_verdict_sql_missing_file(tmp_path):
    p = subprocess.run([sys.executable, SCRIPT, 'verdict-sql', '--verdict', str(tmp_path / 'none.json')],
                       capture_output=True, text=True)
    assert p.returncode == 2 and p.stdout == ''


def test_verdict_sql_is_ascii(tmp_path):
    out = run(tmp_path, {'approved': [A, B], 'rejected': []}).stdout
    assert out and all(' ' <= c <= '~' for c in out.strip())
