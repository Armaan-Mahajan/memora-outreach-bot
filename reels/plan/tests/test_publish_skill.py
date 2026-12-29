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
    assert re.search(r'`posted_before` is empty.{0,90}youtube_latest_public_short.{0,60}only if it was published before this one', s), 'the first Short on the list may follow one posted by hand'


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


def test_shorts_go_up_public_and_only_held_ones_wait():
    """Armaan, 29 December 2026: no Short is private first and public later, unless YouTube itself holds it back"""
    assert 'as private' not in section(runbook(), 'Hard limits') and 'uploaded as private' not in runbook()
    lst = section(text(), 'Read the list'); assert "status = 'waiting'" in lst and "note = 'went up public'" in lst and 'posted_before' in lst
    s = each_short(); assert 'posted_before' in s and 'skip step 6' in s and '- Make a public Short private' in section(text(), 'Never')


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


def test_skill_leaves_instagram_comments_alone():
    """comments are on on Instagram (Armaan, 29 December 2026): only the staged files are looked at, waiting Shorts or not"""
    s = text(); assert 'comments-off' not in s and 'turns comments off' not in s and 'turned_off' not in s
    assert 'Instagram leftovers' in section(s, 'Read the list') and 'leftovers-sql' in section(s, 'Instagram leftovers')


OUT = 'Put them on the list'
def flat(title): return re.sub(r'\s+', ' ', section(runbook(), title))


def test_reels_go_out_one_at_a_time_the_bigger_kind_first():
    """Armaan, 29 December 2026: one each on both, every 4 hours 45 minutes, the kind with more reels that day, the other, then voiceless; the database sends them"""
    s = flat(OUT); pos = [s.index(x) for x in ('the kind with more reels that day first', 'then the other', 'the reels without a voice last')]; assert pos == sorted(pos)
    assert 'every 4 hours 45 minutes' in s and '5 hours' not in runbook() and 'post_order' in s and 'the same time' in s and 'already public' in s


def test_runbook_puts_reels_on_the_list_after_the_verdict():
    doc = runbook(); assert doc.index('reel_sql.py verdict') < doc.index('### ' + OUT) < doc.index('## Hard limits')
    s = section(doc, OUT); steps = ['$Q add-sql', '$G put S', '$Q files-sql S', '$Q go-sql']; pos = [s.index(x) for x in steps]; assert pos == sorted(pos)
    assert s.index('get_publishable_keys') < pos[0] and '--days 7' in s and '-cover.jpg' in s and '$H/ig-<n>.txt' in s and '$H/yt-<n>.json' in s and 'goes_out' in s
    for gone in ('reserve-sql', 'start-sql', 'publish-sql', 'yt_upload.py'): assert gone not in s, gone


def test_runbook_says_when_youtube_is_off():
    s = flat(OUT); assert '`youtube` in `~/ob/reels/config.json`' in s and 'on Instagram only' in s and 'left out' in flat('7. Deliver')


def test_what_went_out_is_said_and_its_files_are_deleted_the_next_day():
    s = flat(OUT); assert '$Q list-sql' in s and '$Q clean-sql' in s and '$G delete S' in s and '$G leftovers-sql' in s and '$Q drop-sql' in s
    assert 'list-sql' in flat('7. Deliver'), 'the morning message says how the last ones went'


def test_runbook_hard_limits_allow_only_the_list():
    s = flat('Hard limits'); assert 'reel_queue.py' in s and 'ig_post.py' in s and 'get_publishable_keys' in s and 'approved reels' in s


# ── One run ──────────────────
IMAGES = os.path.join(ROOT, 'RUNBOOK.md')


def runbook():
    return open(RUNBOOK, encoding='utf-8').read()


def test_the_runs_stages_come_in_order():
    doc = runbook(); pos = [doc.index(x) for x in ('### 5. Make the reels', '### 6. Finish', '### 7. Deliver', '## After review')]; assert pos == sorted(pos)
    assert re.search(r'one call per reel', doc[pos[2]:pos[3]], re.I) and 'github_preview_token' not in doc and re.search(r'"reels [^"\n]*"', doc), 'an example reply'


def test_image_runbook_has_no_dashboard():
    doc = open(IMAGES, encoding='utf-8').read()
    assert 'npm run dev' not in doc and 'Pending** tab' not in doc and 'localhost:3000' not in doc
    assert 'github_preview_token' not in doc
    intro = doc[:doc.index('\n## ')]
    assert 'reels/REELS-RUNBOOK.md' in intro and 'Not used by the daily run' in intro
    assert 'voice_lint.py caption' in section(doc, 'Stage 2 — Write the content (you, Claude)')
    assert 'draft_id.txt' in section(doc, 'Stage 8 — Verify, then queue the draft')
    assert '### Stage 9' not in doc


def test_runbook_hard_limits_name_the_only_sql():
    s = section(runbook(), 'Hard limits'); assert all(x in s for x in ('reel_sql.py', 'reel_queue.py', 'ig_post.py', 'Sonnet')) and 'publish.py' not in s and 'read-only to you' not in s


def test_every_caption_check_names_its_kind_and_topic():
    """voice_lint.py caption stops without --kind and --topic, so no command in either runbook may leave them out."""
    for doc in (RUNBOOK, IMAGES):
        cmds = re.findall(r"voice_lint\.py caption [^`]*", open(doc, encoding="utf-8").read())
        with_file = [c for c in cmds if ".txt" in c]
        assert with_file, doc
        for c in with_file: assert "--kind" in c and "--topic" in c, (doc, c)
