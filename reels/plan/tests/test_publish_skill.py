"""/publish-shorts (.claude/skills/publish-shorts/SKILL.md): it names only database functions that exist, and it keeps the
stop rules and the audience check (docs/superpowers/specs/2026-12-19-youtube-publish-helper-design.md, section 3)."""
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')
SKILL = os.path.join(ROOT, '.claude', 'skills', 'publish-shorts', 'SKILL.md')
SQL = os.path.join(ROOT, 'reels', 'supabase', 'youtube_publish.sql')


def text():
    return open(SKILL, encoding='utf-8').read()


def test_publish_skill_has_frontmatter():
    m = re.match(r'---\n(.*?)\n---\n', text(), re.S)
    assert m, 'no frontmatter'
    assert re.search(r'^name: publish-shorts$', m.group(1), re.M)
    assert re.search(r'^description: .{40,}', m.group(1), re.M)


def test_publish_skill_names_real_functions_and_rules():
    s, sql = text(), open(SQL, encoding='utf-8').read()
    names = set(re.findall(r'public\.(youtube_[a-z_]+)', s))
    assert {'youtube_publish_queue', 'youtube_video_state', 'youtube_latest_public_short', 'youtube_queue_mark'} <= names
    for n in names:
        assert re.search(rf'(function|table if not exists) public\.{n}\b', sql), n
    low = s.lower()
    for rule in ('sign-in', 'not on the waiting list', "can't make sense of", 'related video', 'not made for kids',
                 'no age restriction', 'checks', 'git pull', 'active_healthy', 'stuck', 'private'):
        assert rule in low, rule


def test_publish_skill_has_no_click_paths():
    s = text()
    assert not re.search(r'(querySelector|xpath|css selector|#[a-z-]+-button|\.ytcp-)', s, re.I)
