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


def each_short(): return re.sub(r'\s+', ' ', section(text(), 'For each Short'))


def test_the_related_video_is_the_one_posted_before():
    """always the Short posted just before this one, and nothing when there is none (Armaan, 28 December 2026)"""
    s = each_short()
    assert 'the Short you made public just before this one in this run' in s and s.index('in this run') < s.index('youtube_latest_public_short')
    assert re.search(r'returns null[^.]*no Short posted before[^.]*: skip this step', s) and '$n$no related video: none posted before$n$' in s
    assert "you can't tell which video Studio is offering" in s and 'related_video_id' not in text()


def test_a_frame_of_the_video_becomes_the_thumbnail():
    s = each_short(); pos = [s.index(x) for x in ('**The related video is set.**', '**The thumbnail is a frame of the video.**', "**It's public.**", '**Mark it:**')]
    assert pos == sorted(pos)
    t = s[pos[1]:pos[2]]
    for must in ('what the title is about', 'end card', 'app window', 'Save', 'read back', 'never upload an image'): assert must in t, must
    assert re.search(r"no frame to choose[^.]*go on", t), 'a missing thumbnail must not hold a Short back'
    assert 'thumbnail' not in section(text(), 'Never') and 'thumbnail' in section(text(), 'Report')


def test_what_the_channel_is_not_verified_for_is_skipped_for_the_day():
    """a new channel gets some features only once it is verified: the Short goes out without them (Armaan, 28 December 2026)"""
    s = each_short(); t = s[s.index('**Not verified yet.**'):]
    for must in ('related video', 'thumbnail', 'verif', 'skip that step for every Short in this run', 'still make the Short public', 'next run tries again', 'Never start a verification'): assert must in t, must
    assert '$n$no related video: channel not verified yet$n$' in s
    assert "a feature that is locked until the channel is verified" in re.sub(r'\s+', ' ', section(text(), 'Stop rules'))
    assert 'not verified' in section(text(), 'Report')


def test_studio_on_another_channel_stops_the_run():
    s = re.sub(r'\s+', ' ', section(text(), 'Stop rules'))
    assert 'on **another channel**' in s and 'Switch Studio in this app\'s browser to the Memora channel the bot uploads to' in s


# ── Instagram (docs/superpowers/specs/2026-12-21-instagram-autopost-design.md) ─────────────────────────────────────
RUNBOOK = os.path.join(ROOT, 'reels', 'REELS-RUNBOOK.md')


def section(doc, title):
    m = re.search(rf'^#+ {re.escape(title)}\n(.*?)(?=^## |\Z)', doc, re.S | re.M)
    assert m, title
    return m.group(1)


def test_skill_posts_nothing_to_instagram():
    """older Shorts are not posted to Instagram (Armaan, 28 December 2026)"""
    s = text()
    assert 'backlog' not in s.lower()
    for never in ('reserve-sql', 'start-sql', 'publish-sql', 'get_publishable_keys', '.ig-key'):
        assert never not in s, never
    assert '- Post anything to Instagram.' in section(s, 'Never')


def test_skill_sweeps_instagram_comments_even_when_nothing_waits_on_youtube():
    assert 'Instagram comments' in section(text(), 'Read the list')
    s = section(text(), 'Instagram comments')
    assert s.index('comments-off-sql') < s.index('leftovers-sql')
    assert 'instagram_manage_comments' in s


def part(title, until):
    """one kind of post in the runbook's "Post to Instagram", from its heading to the next"""
    s = section(open(RUNBOOK, encoding='utf-8').read(), 'Post to Instagram')
    return s[s.index(title):s.index(until)] if until else s[s.index(title):]


def test_runbook_posts_to_instagram_after_the_verdict():
    doc = open(RUNBOOK, encoding='utf-8').read()
    assert doc.index('reel_sql.py verdict') < doc.index('### Post to Instagram') < doc.index('## Hard limits')
    s = section(doc, 'Post to Instagram')
    assert s.index('get_publishable_keys') < s.index('$G reserve-draft-sql') and all(x in s for x in ('$G status-sql S', '$G delete S', '$G publish-sql S', '$G fail-sql S', '$G leftovers-sql'))
    reels, carousels = part('#### 3. The reels', '**Last:**'), part('#### 2. The carousels', '#### 3. The reels')
    for p, order in ((reels, ['$G reserve-sql --bot outreach', '$G put S', '$G start-sql S', 'wait', 'delete', 'publish']), (carousels, ['$G reserve-sql --bot outreach --kind carousel', '$G put-photos S', '$G start-photos-sql S', 'wait', 'delete', 'publish'])):
        pos = [p.index(x) for x in order]; assert pos == sorted(pos), dict(zip(order, pos))
    assert '-cover.jpg' in reels and '$H/ig-<n>.txt' in reels and '$H/ig-<n>-carousel.txt' in carousels
    assert 'Posted to Instagram' in s and 'Instagram failed' in s and 'check the profile' in s
    assert 'comments_off' in s and 'comments still on' in s.lower()
    assert re.search(r'delete S[^\n]*\*\*always\*\*', s, re.I)


def test_runbook_hard_limits_allow_instagram_posting():
    s = section(open(RUNBOOK, encoding='utf-8').read(), 'Hard limits')
    assert 'ig_post.py' in s and 'get_publishable_keys' in s
    assert re.search(r'approved single images, carousels and reels on Instagram', s)


# ── One run: reels and image posts (docs/superpowers/specs/2026-12-21-outreach-one-run-design.md) ──────────────────
IMAGES = os.path.join(ROOT, 'RUNBOOK.md')


def runbook():
    return open(RUNBOOK, encoding='utf-8').read()


def test_reels_runbook_makes_the_image_posts():
    doc = runbook()
    assert doc.index('### 5. Make the reels') < doc.index('### 6. The single images') < doc.index('### 8. Deliver') < doc.index('## After review')
    s = doc[doc.index('### 6. The single images'):doc.index('### 7. Finish')]
    for must in ('RUNBOOK.md', 'two single images', '~/work/post-<n>/draft_id.txt', 'Sonnet', 'voice_lint.py caption', 'Stages 0 to 8'):
        assert must in s, must
    d = doc[doc.index('### 8. Deliver'):doc.index('## After review')]
    assert '~/previews/preview/' in d and re.search(r'one call per single image', d, re.I) and re.search(r'one call per reel', d, re.I)
    assert 'github_preview_token' not in doc
    assert 'memora-outreach-render-previews' in section(doc, '1. Find the code')


def test_after_review_records_the_image_verdict():
    s = section(runbook(), 'After review')
    assert 'publish.py verdict-sql' in s and '~/work/images-verdict.json' in s
    assert re.search(r'"reels? [^"\n]*; images? [^"\n]*"', runbook()), 'example reply names reels and images'
    assert re.search(r'one row per draft', s, re.I)


def test_post_to_instagram_order_and_limit():
    s = section(runbook(), 'Post to Instagram')
    pos = [s.index(x) for x in ('reserve-draft-sql', 'start-draft-sql', '$G reserve-sql --bot outreach --kind carousel', '$G put-photos', '$G reserve-sql --bot outreach --date', '$G start-sql', '$G leftovers-sql')]
    assert pos == sorted(pos), pos
    assert 'single images, then carousels, then reels' in s
    assert re.search(r"Dropped: over today's\s+limit of 12", s) and '`dropped`' in s
    draft = part('#### 1. The single images', '#### 2. The carousels')
    assert '$G put' not in draft and '$G delete' not in draft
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
    for must in ('publish.py', 'Sonnet', 'verdict-sql', 'root `RUNBOOK.md`'):
        assert must in s, must
    assert re.search(r"draft's status changes only[^\n]*verdict-sql", s)
    assert 'read-only to you' not in s


def assert_safe_after_errors(s, times=1):
    """A publish that errors may have gone live: check, then run publish-sql once more (it records a live post instead of
    posting again). Staged files go before fail-sql, which closes the reservation the delete needs."""
    flat = re.sub(r'\s+', ' ', s)
    assert "don't try again: it may be live" not in flat and "don't retry (it may be live)" not in flat
    assert flat.count('`PUBLISHED` or `FINISHED`: run `$G publish-sql S` once more') == times
    assert not re.search(r'`fail-sql`[^.:]{0,40}(, then|,) `delete`', flat), 'fail-sql before delete leaves files behind'


def test_publish_errors_and_deletes_are_safe():
    s = section(runbook(), 'Post to Instagram')
    assert_safe_after_errors(s)            # one rule for every kind of post
    assert re.search(r'delete its staged files first \(below\), then `\$G fail-sql', re.sub(r'\s+', ' ', s))

def test_every_caption_check_names_its_kind_and_topic():
    """voice_lint.py caption stops without --kind and --topic, so no command in either runbook may leave them out."""
    for doc in (RUNBOOK, IMAGES):
        cmds = re.findall(r"voice_lint\.py caption [^`]*", open(doc, encoding="utf-8").read())
        with_file = [c for c in cmds if ".txt" in c]
        assert with_file, doc
        for c in with_file: assert "--kind" in c and "--topic" in c, (doc, c)
