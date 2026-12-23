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


# ── Instagram (docs/superpowers/specs/2026-12-21-instagram-autopost-design.md) ─────────────────────────────────────
RUNBOOK = os.path.join(ROOT, 'reels', 'REELS-RUNBOOK.md')


def section(doc, title):
    m = re.search(rf'^#+ {re.escape(title)}\n(.*?)(?=^## |\Z)', doc, re.S | re.M)
    assert m, title
    return m.group(1)


def test_skill_drips_the_instagram_backlog():
    s = section(text(), 'Instagram backlog')
    for must in ('backlog-fill-sql', 'backlog-next-sql 10', 'first **2**', '~/Documents/Projects/Memora/instagram-backlog', 'never guess',
                 'reserve-sql --backlog', 'leftovers-sql', 'Link in bio.'):
        assert must.lower() in s.lower(), must
    assert '--cover' not in s
    order = ['backlog-fill-sql', 'backlog-next-sql 10', 'reserve-sql --backlog', 'put ', 'start-sql', 'status-sql',
             'delete S', 'publish-sql S', 'local file', 'leftovers-sql']
    pos = [s.index(x) for x in order]
    assert pos == sorted(pos), dict(zip(order, pos))
    assert re.search(r'only after[^\n]*publish', s, re.I)
    assert re.search(r'\*\*always\*\*[^\n]*delete', s, re.I)
    assert 'comments_off' in s
    assert s.index('publish-sql S') < s.index('comments-off-sql') < s.index('leftovers-sql')
    assert 'instagram_manage_comments' in s


def test_skill_reaches_the_backlog_when_nothing_waits_on_youtube():
    s = section(text(), 'Read the list')
    assert 'Instagram backlog' in s


def test_runbook_posts_to_instagram_after_the_verdict():
    doc = open(RUNBOOK, encoding='utf-8').read()
    assert doc.index('reel_sql.py verdict') < doc.index('### Post to Instagram') < doc.index('## Hard limits')
    s = section(doc, 'Post to Instagram')
    order = ['get_publishable_keys', '$G reserve-sql --bot outreach', '$G put S', '$G start-sql S', '$G status-sql S',
             '$G delete S', '$G publish-sql S', '$G fail-sql S', '$G leftovers-sql']
    pos = [s.index(x) for x in order]
    assert pos == sorted(pos), dict(zip(order, pos))
    assert '-thumbnail.jpg' in s and '~/reels-run/history/ig-<n>.txt' in s
    assert 'Posted to Instagram' in s and 'Instagram failed' in s and 'check the profile' in s
    assert 'comments_off' in s and 'comments still on' in s.lower()
    assert re.search(r'\*\*always\*\*[^\n]*delete', s, re.I)


def test_runbook_hard_limits_allow_instagram_posting():
    s = section(open(RUNBOOK, encoding='utf-8').read(), 'Hard limits')
    assert 'ig_post.py' in s and 'get_publishable_keys' in s
    assert not re.search(r'except After review.s private YouTube uploads with `yt_upload.py`: not Instagram', s)
    assert re.search(r'posts?\s+approved\s+reels\s+to\s+Instagram', s)


# ── One run: reels and image posts (docs/superpowers/specs/2026-12-21-outreach-one-run-design.md) ──────────────────
IMAGES = os.path.join(ROOT, 'RUNBOOK.md')


def runbook():
    return open(RUNBOOK, encoding='utf-8').read()


def test_reels_runbook_makes_the_image_posts():
    doc = runbook()
    assert doc.index('### 9. Deliver') < doc.index('## Image posts') < doc.index('## After review')
    s = section(doc, 'Image posts')
    for must in ('RUNBOOK.md', '3 single images', '2 carousels', '~/work/post-<n>/draft_id.txt', 'Sonnet',
                 '~/previews/preview/', 'voice_lint.py caption'):
        assert must in s, must
    assert re.search(r'one file message per image post', s, re.I)
    assert 'Stage 9' in s  # the image stages end at Stage 8: no dashboard report
    assert 'github_preview_token' not in doc
    assert 'memora-outreach-render-previews' in section(doc, '1. Find the code')


def test_after_review_records_the_image_verdict():
    s = section(runbook(), 'After review: Instagram and YouTube text')
    assert 'publish.py verdict-sql' in s and '~/work/images-verdict.json' in s
    assert re.search(r'"reels? [^"\n]*; images? [^"\n]*"', s), 'example reply names reels and images'
    assert re.search(r'one row per (draft|image post)', s, re.I)


def test_post_to_instagram_order_and_limit():
    s = section(runbook(), 'Post to Instagram')
    pos = [s.index(x) for x in ('$G reserve-sql --bot outreach', '$G leftovers-sql', 'reserve-draft-sql', 'start-draft-sql')]
    assert pos == sorted(pos), pos
    after = s[pos[3]:]
    assert all(x in after for x in ('$G status-sql S', '$G publish-sql S', '$G fail-sql S'))
    assert 'reels, then carousels, then single images' in s
    assert "Dropped: over today's limit of 12" in s and '`dropped`' in s
    draft = s[s.index('#### Image posts on Instagram'):]
    assert '$G put' not in draft and '$G delete' not in draft and 'put-photos' not in s
    assert 'draft_id.txt' in draft


def test_image_runbook_has_no_dashboard():
    doc = open(IMAGES, encoding='utf-8').read()
    assert 'npm run dev' not in doc and 'Pending** tab' not in doc and 'localhost:3000' not in doc
    assert 'github_preview_token' not in doc
    intro = doc[:doc.index('\n## ')]
    assert 'reels/REELS-RUNBOOK.md' in intro and re.search(r'not a routine of its own', intro)
    assert 'voice_lint.py caption' in section(doc, 'Stage 2 — Write the content (you, Claude)')
    assert 'draft_id.txt' in section(doc, 'Stage 8 — Verify, then queue the draft')
    assert '### Stage 9' not in doc


def test_runbook_hard_limits_allow_the_image_posts():
    s = section(runbook(), 'Hard limits')
    for must in ('pipeline/publish.py', 'Sonnet', '~/previews', 'verdict-sql', 'render_requests', 'storage.objects'):
        assert must in s, must
    assert re.search(r'`outreach_drafts`[^\n]*only[^\n]*verdict-sql', s)
    assert 'read-only to you' not in s


def test_skill_stops_the_backlog_when_the_day_is_full():
    s = section(text(), 'Instagram backlog')
    i = s.index('no room today')
    assert s.index('reserve-sql --backlog') < i
    assert re.search(r'no room today[^\n]*(stop|no more)', s, re.I)
    assert re.search(r'12 (Instagram )?posts a day', s)


def assert_safe_after_errors(s, times=1):
    """A publish that errors may have gone live: check, then run publish-sql once more (it records a live post instead of
    posting again). Staged files go before fail-sql, which closes the reservation the delete needs."""
    flat = re.sub(r'\s+', ' ', s)
    assert "don't try again: it may be live" not in flat and "don't retry (it may be live)" not in flat
    assert flat.count('`PUBLISHED` or `FINISHED`: run `$G publish-sql S` once more') == times
    assert not re.search(r'`fail-sql`[^.:]{0,40}(, then|,) `delete`', flat), 'fail-sql before delete leaves files behind'


def test_publish_errors_and_deletes_are_safe():
    s = section(runbook(), 'Post to Instagram')
    assert_safe_after_errors(s, times=2)   # reels, and image posts
    assert '`delete` (step 4), then `fail-sql`' in re.sub(r'\s+', ' ', s)
    skill = text()
    assert_safe_after_errors(skill)
    assert '`delete` (step 6), then `fail-sql`' in re.sub(r'\s+', ' ', skill)

def test_every_caption_check_names_its_kind_and_topic():
    """voice_lint.py caption stops without --kind and --topic, so no command in either runbook may leave them out."""
    for doc in (RUNBOOK, IMAGES):
        cmds = re.findall(r"voice_lint\.py caption [^`]*", open(doc, encoding="utf-8").read())
        with_file = [c for c in cmds if ".txt" in c]
        assert with_file, doc
        for c in with_file: assert "--kind" in c and "--topic" in c, (doc, c)
