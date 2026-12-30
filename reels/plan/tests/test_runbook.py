"""The bot does exactly what its guides say, so every command, flag, file and name in them has to exist, and the numbers and the
kinds have to be Armaan's (30 December 2026): one story reel and one education reel a day, no app reels, none without a voice, no single images and no carousels. What was made before is in KIT-BEFORE.md."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path
import pytest
REELS = Path(__file__).parents[2]; ROOT = REELS.parent; PLAN = REELS / 'plan'; sys.path.insert(0, str(PLAN))
from script_rules import FEATURES, SHAPES
from tone import DELIVERY, TONES
from two_kinds import AVERAGE, DIRECTIONS, EXPLAIN, FIRST, GOES_BACK, LONGEST, PARTS, RULES
from validate_plan import PLACES, SFX, TRACKS
RUNBOOK, KIT, BEFORE, IMAGES, MAP, README, SKILL = ((ROOT / f).read_text() for f in ('reels/REELS-RUNBOOK.md', 'reels/KIT.md', 'reels/KIT-BEFORE.md', 'RUNBOOK.md', 'reels/APP-MAP.md', 'README.md', '.claude/skills/publish-shorts/SKILL.md'))
GUIDES = {'runbook': RUNBOOK, 'kit': KIT, 'before': BEFORE, 'images': IMAGES, 'map': MAP, 'readme': README}
flat = lambda t: re.sub(r'\\\n\s*', ' ', t)


def commands(text):
    """(script, arguments) of every python command in a guide, its short names ($G, $U …) written out"""
    t = flat(text); short = dict(re.findall(r'`([A-Z])` is `(python3 [^`]+)`', t))
    for k, v in short.items(): t = re.sub(rf'\${k}\b', lambda m: v, t)
    out = []
    for m in re.finditer(r'python3 (?:~/ob/)?((?:reels/plan|pipeline)/[\w.]+\.py)((?: (?!\|)[^\n`|>]*)?)', t): out.append((ROOT / m[1], m[2].strip()))
    return out


@pytest.mark.parametrize('name', GUIDES)
def test_every_command_exists_with_its_flags(name):
    seen = commands(GUIDES[name]); assert seen or name in ('kit', 'before', 'map', 'readme')
    for script, args in seen:
        assert script.exists(), script; src = script.read_text(); word = args.split()[0] if args.split() else ''
        if re.fullmatch(r'[a-z]+(-[a-z]+)*', word) and script.name not in ('assign.py', 'checks.py'): assert re.search(rf"['\"]{word}['\"]", src), f'{script.name} has no command "{word}"'
        for flag in re.findall(r'(?<![\w-])--[a-z][a-z-]+', args): assert flag in src or f"'{flag[2:]}'" in src, f'{script.name} has no {flag} ({args[:80]})'


def test_the_phases_and_files_the_runbook_names_exist():
    sh = (REELS / 'plan.sh').read_text(); phases = set(re.findall(r'^#   bash reels/plan\.sh (\w+)', sh, re.M)); assert phases == {'prepare', 'validate', 'record', 'voice', 'check', 'draw', 'finish', 'status'}
    for name, t in GUIDES.items():
        for p in re.findall(r'plan\.sh (\w+)', t): assert p in phases | {'does'}, f'{name}: plan.sh {p}'
        for f in re.findall(r'(?<![\w/.~$>-])((?:reels|pipeline|post-templates|claude-knowledge|docs)/[\w./-]+\.\w+)', t): assert (ROOT / f).exists() or '<' in f, f'{name}: {f}'
    assert phases - {'record'} <= set(re.findall(r'plan\.sh (\w+)', RUNBOOK))          # nothing is recorded any more


def test_what_a_day_makes():
    c = json.loads((REELS / 'config.json').read_text()); assert c['daily_reels'] == ['story', 'education'] and '**1 story reel**' in RUNBOOK and '**1 education reel**' in RUNBOOK and 'n is 1 to 2' in RUNBOOK and 'Jack John' in RUNBOOK and 'Jack John' in KIT
    for kind, u in RULES.items():
        a, b = u['seconds']; assert f'{a} to {b} s' in RUNBOOK and f'{a} to {b} s' in KIT, kind
    for t in (RUNBOOK, KIT):
        for x in ('music reel', 'people reel', 'If you used Memora', 'sign up today', 'APP-MAP', 'boy with goggles'): assert x not in t, x


def test_the_guides_give_the_numbers_the_checks_use():
    row = {m[1].strip(): (m[2].strip(), m[3].strip()) for m in re.finditer(r'^\| ([^|]+)\| ([^|]+)\| ([^|]+)\|$', names('The script'), re.M)}
    for n, u in enumerate(RULES.values()):
        for what, k in (('Length', 'seconds'), ('Words', 'words'), ('Lines', 'lines')): assert row[what][n].startswith('{} to {}'.format(*u[k])), (what, row[what])
        assert row['Characters, the [directions] included'][n].startswith(str(u['chars'])) and row['Lines that explain'][n] == f'{EXPLAIN} or more, {u["explain"]} words together' and row['Shots'][n] == '{} to {}, none longer than {} words'.format(*u['shots'], u['stay']) and row['Sounds'][n] == f'{u["sounds"]} or more'
        assert str(u['chars']) in RUNBOOK
    k = ' '.join(KIT.split()); assert f'Line 1 has {FIRST["story"]} words at most' in k and f'In an education reel it has {FIRST["education"]} at most' in k and f'{LONGEST} words at most, and between {AVERAGE[0]} and {AVERAGE[1]} on average' in k and f'({GOES_BACK} words at most)' in k and f'At least {("", "", "two", "three", "four")[DIRECTIONS]} really different' in k


def test_the_guide_asks_for_thinking_first_and_for_no_formula():
    """Armaan, 30 December 2026: 'the run should put immense thought into the scripting', 'non-formulaic', 'free reign over the video's direction'"""
    for x in PARTS: assert f'`## {x}`' in KIT, x
    assert '**No formula.**' in KIT and 'not a template' in KIT and '**Take your time**' in RUNBOOK and KIT.index('## Thinking') < KIT.index('## The script') < KIT.index('## The plan')
    assert 'without the topic, the title or the pictures' in ' '.join(RUNBOOK.split()) and all(f'`[{d}]`' in KIT for d in DELIVERY), [d for d in DELIVERY if f'`[{d}]`' not in KIT]


def test_the_daily_run_makes_no_images_and_no_carousels():
    for x in ('carousel', 'single image'): assert len(re.findall(x, RUNBOOK)) <= 2, x          # said once that they are gone
    for x in ('~/work', '~/previews', 'publish.py', 'put-photos', 'reserve-draft-sql', '--kind carousel', 'outreach-render-previews'): assert x not in RUNBOOK, x
    assert 'carousel' not in KIT and 'slideshow' not in KIT and 'Not used by the daily run' in IMAGES[:600]


GONE = ['Clyde', 'deadpan voice', 'Reel.tsx', 'lint_reel', 'teach_rules', 'resolve_plan', 'thumb_check', 'thumbnail.jpg', 'recent_by_type', '--skip-topics', 'run.sh', 'r1-orbit-falling', 'TeachReel', 'sync_teach', 'Second Derivative',
        '78–100', '78-100', 'matter-of-fact', 'learnt it from Memora', 'learning bot (memora-teaching-bot)']


def test_nothing_of_the_old_run_is_left():
    for name, t in GUIDES.items():
        for g in GONE: assert g.lower() not in t.lower(), f'{name} still says "{g}"'
    assert 'posts 4–5' not in IMAGES and '2 slideshows' not in RUNBOOK + IMAGES
    for t in (RUNBOOK, SKILL, README): assert 'both bots' not in t and 'both Memora bots' not in t


def names(heading, guide=None):
    """the `names` in the table or list under a heading of the kit guide"""
    m = re.search(rf'^#+ {heading}[^\n]*\n(.*?)(?=^#+ |\Z)', guide or KIT, re.S | re.M); assert m, heading; return m[1]


def test_the_kit_guide_lists_what_there_is():
    src = lambda f: (REELS / 'remotion/src/scene' / f).read_text()
    assert set(re.findall(r'^\| `([a-z]+)`', names('Places'), re.M)) == set(PLACES)
    assert set(re.findall(r'^\| `([a-z]+)`', names('Sounds'), re.M)) | set(re.findall(r', `([a-z]+)`', names('Sounds'))) >= set(SFX)
    calls = set(re.findall(r'^  (?:/\*\*.*?\*/\s+)?([a-z]+)\(', re.search(r'interface Draw \{(.*?)\n\}', src('types.ts'), re.S)[1], re.M | re.S)); said = set(re.findall(r'`g\.([a-z]+)', KIT)); assert calls <= said, calls - said; assert said <= calls, said - calls
    props = set(re.findall(r'^export const ([a-z]+) = \(g: Draw', src('props.ts'), re.M)); told = names('Ready-made things'); assert all(f'`{p}' in told for p in props), [p for p in props if f'`{p}' not in told]
    more = {n for f in ('formula.ts', 'fx.ts') for n in re.findall(r'^export const ([a-z]+) = \(g: Draw', src(f), re.M)}; assert more == {'formula', 'sparks', 'shock', 'blade'} and all(f'`{n}(g' in KIT for n in more), more
    look = src('look.ts'); mats = set(re.findall(r"'([a-z]+)'", re.search(r'export type Mat = ([^;]+);', src('types.ts'))[1])); colors = set(re.findall(r'(\w+): \'#', re.search(r'COLORS = \{(.*?)\}', look, re.S)[1])); M = names('Materials and colors')
    assert all(f'`{m}`' in M for m in mats) and all(f'`{c}`' in M for c in colors), [c for c in colors if f'`{c}`' not in M]
    for x in (*TRACKS, *SHAPES, *FEATURES, *TONES): assert x in BEFORE, x
    for x in TRACKS: assert x in KIT, x


@pytest.mark.parametrize('guide, example, more', [(KIT, 'r2-missing-corner', set()), (BEFORE, 'r1-twisted-tower', {'guess', 'app'})], ids=['now', 'before'])
def test_the_kit_guides_example_is_a_plan_the_checks_know(guide, example, more):
    p = json.loads(re.sub(r'\s+//[^\n]*', '', re.search(r'```json\n(\{\n "slug".*?)```', guide, re.S)[1])); real = json.loads((REELS / 'examples' / example / 'plan.json').read_text())
    assert set(p) >= set(real) - {'terms', 'cast'} and set(p) - set(real) <= more | {'terms'} and p['vo']['voice'] == 'Jack John'
    for k in ('shots', 'sounds'): assert p[k] and all(isinstance(x, dict) for x in p[k])


def test_the_kit_guides_scene_draws():
    """the worked snippets are real code: they pass the scene check and draw every moment of a made-up reel"""
    code = re.findall(r'```ts\n(.*?)```', KIT, re.S); whole = [c for c in code if 'export const scene' in c]; assert len(whole) == 1
    said = {'hook': 'When you throw a ball it falls', 'why': 'That is because gravity pulls it down', 'end': 'To learn more, sign up today.'}; at = {'hook': .15, 'why': 3.1, 'end': 6.3}
    lines = [{'id': k, 'at': at[k], 'dur': 2.5, 'text': t, 'words': [{'w': w, 's': at[k] + i * .3, 'e': at[k] + i * .3 + .25} for i, w in enumerate(t.split())]} for k, t in said.items()]; shots = [{'id': 'throw', 'place': 'field', 'at': 0, 'end': 3}, {'id': 'pull', 'place': 'field', 'at': 3, 'end': 9}]
    d = REELS / f'remotion/src/reels/r9-guide-{os.getpid()}'; d.mkdir(parents=True)       # in the kit's own folder, where '../../scene' is; git ignores it
    try:
        (d / 'scene.ts').write_text(whole[0]); (d / 'data.json').write_text(json.dumps({'reach': 2.4, 'height': 3})); (d / 'resolved.json').write_text(json.dumps({'slug': d.name, 'kind': 'line', 'dur': 9, 'bpm': 110, 'end_card': 6, 'lines': lines, 'shots': shots}))
        p = subprocess.run([sys.executable, str(REELS / 'remotion/tools/lint_scene.py'), str(d)], capture_output=True, text=True); assert p.returncode == 0, p.stdout
        if not (REELS / 'remotion/node_modules/esbuild').exists(): pytest.skip('npm ci has not run in reels/remotion')
        js = "const m = await import('./tools/scene.mjs'), { scene, R, kit } = await m.load(process.argv[1]); console.log(JSON.stringify(R.shots.map(s => m.dry(kit, scene, R, s.id, 3).inside)))"
        p = subprocess.run(['node', '--input-type=module', '-e', js, d.name], cwd=REELS / 'remotion', capture_output=True, text=True); assert p.returncode == 0, p.stderr[-600:]; assert min(json.loads(p.stdout)) > .5
    finally: shutil.rmtree(d, ignore_errors=True)


def test_the_fact_check_also_asks_whether_a_13_year_old_could_follow():
    step = RUNBOOK[RUNBOOK.index('**Check the facts before paying for the voice.**'):RUNBOOK.index('plan.sh voice <slug>`**')]; assert '13-year-old' in step and 'line by line' in ' '.join(step.split())


def test_the_assignment_is_shown_whole():
    """what the runbook prints of assignment.json holds all it then tells the bot to read, on a day with a long history"""
    line = next(l for l in RUNBOOK.splitlines() if 'history.py assign' in l and 'exit $?' in l); show = line.split('echo "exit $?";')[1].strip(); assert 'head' not in show and 'assignment.json' in show


def test_a_second_run_on_one_day_takes_its_numbers_from_the_assignment():
    assert 'on a second run the same day what the' in RUNBOOK and '`images`' not in RUNBOOK
    assert 'n from 1 to 4' not in RUNBOOK


def test_the_guide_to_music_reels_says_what_the_checks_and_the_clock_do():
    import script_rules as SR, validate_plan as VP
    m = names('Music reels', BEFORE); assert '**{} to {} lines of {} to {} words**'.format(*SR.MUSIC_LINES, *SR.MUSIC_WORDS) in m and '**{} to {} shots**'.format(*VP.MUSIC_SHOTS) in m and 'an even number, {} to {}'.format(*VP.BEATS) in m
    sys.path.insert(0, str(REELS / 'remotion/tools')); import resolve_reel as RR
    assert '120 beats' in m and {t['bpm'] for t in RR.TRACKS.values()} == {120} and '{:.0f} to {:.0f} s'.format(*RR.SILENT) in m


def test_the_guide_to_people_says_what_the_checks_and_the_characters_know():
    import script_rules as SR, validate_plan as VP
    m = names('Story reels with people', BEFORE); flat_m = ' '.join(m.split())
    for x in ('**{} to {} lines, {} to {} words**'.format(*SR.STORY_LINES, *SR.STORY_WORDS), '**{} to {} shots**'.format(*VP.STORY_SHOTS), f'more than {VP.STORY_STAY} words', f'at least {VP.STORY_SOUNDS} sounds', f'{SR.STORY_CLAIM} words at most', f'{SR.CHARS} characters', f'first {("", "", "two", "three", "four", "five")[SR.SOON]} lines', '`excited`', '"hush"'): assert x in flat_m, x
    m = names('People')
    src = (REELS / 'remotion/src/scene/people.ts').read_text(); part = lambda a, b: re.search(re.escape(a) + r'(.*?)' + b, src, re.S)[1]
    moods = set(re.findall(r"(\w+): face\(", part('export const MOODS', r'as const'))); gestures = {a or b for a, b in re.findall(r"(?:'([a-z ]+)'|\b([a-z]+)): reach\(", part('export const GESTURES', r'as const'))}; cast = set(re.findall(r'^  (\w+): \{ skin', part('export const CAST', r'as const'), re.M))
    looks = set(re.findall(r"'(\w+)'", part('export const WARDROBE = {', r'\n\n') .split('/** the main character')[0])) | set(re.findall(r'(\w+)\?:', part('export type Who = {', r'\};'))); doing = set(re.findall(r'(\w+)\?:', part('export type Doing', r'\};')))
    assert len(moods) == 13 and len(gestures) == 17 and len(cast) == 13 and len(looks) > 60 and len(doing) > 18; missing = [x for x in moods | gestures | cast | looks | doing if f'`{x}`' not in m and f'`{x}:' not in m]; assert not missing, missing



def test_the_guide_says_who_the_people_are():
    """Armaan, 29 December 2026: the main character is always the same; the others are different people every time"""
    import script_rules as SR
    m = names('People'); flat_m = ' '.join(m.split()); assert '**The main character is the same in every story**: `HERO`' in flat_m and '**Everybody else is new every time**' in flat_m
    c = json.loads(re.search(r'```json\n(.*?)```', m, re.S)[1].join('{}'))['cast']; assert c == json.loads((REELS / 'examples/r1-clown-nose/plan.json').read_text())['cast'], 'the guide shows the cast of the example as it is'
    for x in SR.SHEET: assert f'`{x}`' in m, x
    assert f'at least {SR.SEEN} shots' in flat_m and '{ step: s }' in m


def test_the_guides_people_can_be_drawn():
    """the worked snippet for people is real code"""
    code = next(c for c in re.findall(r'```ts\n(.*?)```', KIT, re.S) if 'human(' in c); assert 'export const scene' not in code
    if not (REELS / 'remotion/node_modules/esbuild').exists(): pytest.skip('npm ci has not run in reels/remotion')
    head = "import { type Scene, type Who, CAST, HERO, chat, facing, human, orbit } from '../../scene';\nimport data from './data.json';\nvoid data;\n"; people, shots = code.split('// in the scene\n'); lines = [{'id': 'hook', 'at': .15, 'dur': 2.5, 'text': 'You are cheating shouts the boss', 'words': [{'w': w, 's': .15 + i * .3, 'e': .4 + i * .3} for i, w in enumerate('You are cheating shouts the boss'.split())]}]
    d = REELS / f'remotion/src/reels/r9-people-{os.getpid()}'; d.mkdir(parents=True)
    try:
        (d / 'scene.ts').write_text(head + people + 'export const scene: Scene = {\n' + shots + '};\n'); (d / 'data.json').write_text('{}'); (d / 'resolved.json').write_text(json.dumps({'slug': d.name, 'kind': 'line', 'shape': 'story', 'dur': 6, 'bpm': 120, 'end_card': 5, 'lines': lines, 'shots': [{'id': 'fight', 'place': 'field', 'at': 0, 'end': 5}]}))
        p = subprocess.run([sys.executable, str(REELS / 'remotion/tools/lint_scene.py'), str(d)], capture_output=True, text=True); assert p.returncode == 0, p.stdout
        js = "const m = await import('./tools/scene.mjs'), { scene, R, kit } = await m.load(process.argv[1]); console.log(m.dry(kit, scene, R, 'fight', 3).inside)"
        p = subprocess.run(['node', '--input-type=module', '-e', js, d.name], cwd=REELS / 'remotion', capture_output=True, text=True); assert p.returncode == 0, p.stderr[-600:]; assert float(p.stdout) > .4
    finally: shutil.rmtree(d, ignore_errors=True)
