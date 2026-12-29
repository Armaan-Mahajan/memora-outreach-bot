"""reel_queue.py: the SQL that puts approved reels on the list the database sends out."""
import json
import os
import re
import subprocess
import sys

import pytest

PLAN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S, S2 = '0b0c7a52-1111-4222-8333-444455556666', '0b0c7a52-1111-4222-8333-444455557777'


def run(*a): return subprocess.run([sys.executable, os.path.join(PLAN, 'reel_queue.py'), *map(str, a)], capture_output=True, text=True)


@pytest.fixture
def post(tmp_path):
    (tmp_path / 'r.mp4').write_bytes(b'x' * 1234); (tmp_path / 'ig.txt').write_text("It's a coin.\n\n#physics\n")
    (tmp_path / 'yt.json').write_text(json.dumps({'title': "It's a coin #shorts", 'description': 'Why.', 'tags': 'a, b', 'other': 1})); return tmp_path


def add(p, **k):
    o = {'date': '2027-01-10', 'post': 3, 'slug': 'r3-coin', 'caption-file': p / 'ig.txt', 'yt': p / 'yt.json', **k}
    return run('add-sql', p / 'r.mp4', *[x for a, v in o.items() for x in (f'--{a}', v)])


def test_add_carries_the_size_and_both_texts(post):
    out = add(post).stdout; assert out.startswith("select public.reel_queue_add('2027-01-10', 3, 'r3-coin', 1234, ") and out.count(';') == 1
    assert "It''s a coin." in out and 'other' not in out and '"tags": "a, b"' in out


def test_bad_input_prints_nothing(post):
    (post / 'big.mp4').write_bytes(b''); (post / 'bad.json').write_text('{"title": "a < b"}'); (post / 'none.txt').write_text(' ')
    for p in (run('add-sql', post / 'big.mp4', '--date', '2027-01-10', '--post', 3, '--slug', 's', '--caption-file', post / 'ig.txt', '--yt', post / 'yt.json'), add(post, yt=post / 'bad.json'), add(post, **{'caption-file': post / 'none.txt'}), add(post, date='tomorrow'), run('go-sql', 'x'), run('go-sql', S, S), run('go-sql')):
        assert p.returncode == 2 and p.stdout == ''


def test_files_go_and_the_rest(tmp_path):
    base = f'https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/sign/ig-staging/{S}'; u = tmp_path / 'u.json'; u.write_text(json.dumps({'video_url': base + '.mp4?token=a', 'cover_url': base + '.jpg?token=b'}))
    assert run('files-sql', S, u).stdout.strip() == f"select public.reel_queue_files('{S}', '{base}.mp4?token=a', '{base}.jpg?token=b');"
    assert run('files-sql', S2, u).returncode == 2, 'another reel\'s files'
    assert run('go-sql', S, S2).stdout.strip() == f"select public.reel_queue_go(ARRAY['{S}', '{S2}']::text[]);"
    assert run('drop-sql', '--date', '2027-01-10', '--post', 3).stdout.strip() == "select public.reel_queue_drop('2027-01-10', 3);"
    assert run('list-sql').stdout.strip() == 'select public.reel_queue_list();' and run('clean-sql').stdout.strip() == 'select public.reel_queue_clean();'
