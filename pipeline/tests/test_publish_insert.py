"""publish.py insert-sql: an image or a deck is queued only with alt text for each of its images (the database hands it to
Instagram when the draft is posted, instagram_publish.sql)."""
import json
import os
import re
import subprocess
import sys

import pytest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'publish.py')
URLS = [f'https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/public/outreach-assets/slideshow/x/0{i}.jpg' for i in (1, 2)]
ALT = ['Title slide. "Push an equilibrium and it pushes back."', 'Two bars, one tall and one short. "Ammonia takes up less room."']


def insert(tmp_path, alt=None, fmt='slideshow', urls=URLS):
    content = {'headline': 'It pushes back', 'caption': "Le Chatelier's principle.", 'hashtags': ['#chemistry', '#memora']}
    if alt is not None:
        content['alt_text'] = alt
    f = tmp_path / 'content.json'
    f.write_text(json.dumps(content), encoding='utf-8')
    return subprocess.run([sys.executable, SCRIPT, 'insert-sql', '--format', fmt, '--archetype', 'micro-lesson', '--topic', 'x',
                           '--content', str(f), '--asset-urls', *urls], capture_output=True, text=True)


def test_the_alt_text_goes_in_with_the_content(tmp_path):
    p = insert(tmp_path, ALT)
    assert p.returncode == 0, p.stderr
    assert p.stdout.startswith('with v (') and '"alt_text": ["Title slide.' in p.stdout and 'It pushes back' in p.stdout


@pytest.mark.parametrize('fmt, urls', [('slideshow', URLS), ('single_image', URLS[:1])])
def test_no_alt_text_no_draft(tmp_path, fmt, urls):
    p = insert(tmp_path, None, fmt, urls)
    assert p.returncode != 0 and p.stdout == '' and 'alt_text' in p.stderr and 'content.json' in p.stderr


def test_one_text_per_image(tmp_path):
    p = insert(tmp_path, ALT[:1])
    assert p.returncode != 0 and p.stdout == '' and '2 images' in p.stderr


def test_the_runbooks_example_passes_its_own_check():
    book = open(os.path.join(os.path.dirname(SCRIPT), '..', 'RUNBOOK.md'), encoding='utf-8').read()
    stage5 = book[book.index('### Stage 5'):book.index('### Stage 6')]
    assert '`"alt_text"`' in stage5 and 'closer too' in stage5
    sys.path.insert(0, os.path.join(os.path.dirname(SCRIPT), '..', 'reels', 'plan'))
    from voice_lint import alt_problems
    assert alt_problems(re.findall(r'For example: `(.*?)`', stage5), 1) == []
