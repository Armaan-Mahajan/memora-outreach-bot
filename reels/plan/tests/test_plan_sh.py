"""python3 -m pytest reels/plan/tests/test_plan_sh.py   A whole made-up day through plan.sh, with stand-ins (tests/fake) for the slow tools."""
import json, os, re, shutil, subprocess, sys, time
import pytest
from pathlib import Path
HERE = Path(__file__).resolve().parent; REAL = HERE.parents[1]; sys.path[:0] = [str(HERE), str(HERE.parent)]
from test_script_rules import DATA
from test_validate_plan import full, CAPTURE
GOOD, APP, STILL, CRASH, MUTE = 'r1-good-ball', 'r2-app-ball', 'r3-still-ball', 'r4-crash-ball', 'r5-music-ball'
PACK = {'pack': {'key': 'dampers', 'title': 'Tuned dampers', 'keywords': ['damper'], 'match': ['damper'], 'cards': [{'front': f'What does part {i} do?', 'back': f'It moves part {i}.'} for i in range(6)]}}


class Day:
    """a copy of reels/ and a run's folder, both thrown away afterwards"""
    def __init__(self, tmp, **env):
        self.tmp, self.root, self.work = tmp, tmp / 'reels', tmp / 'run'; skip = shutil.ignore_patterns('tests', '__pycache__', 'node_modules', 'out', 'smoke'); self.work.mkdir(parents=True)
        self.root.mkdir(); [shutil.copy(REAL / f, self.root / f) for f in ('plan.sh', 'config.json', 'find_chrome.sh', 'steering.json')]; [shutil.copytree(REAL / d, self.root / d, ignore=skip) for d in ('plan', 'voice', 'capture', 'remotion/tools', 'remotion/src/scene', 'remotion/src/words')]; (self.root / 'sound').symlink_to(REAL / 'sound')
        shutil.copy(REAL / 'remotion/package.json', self.root / 'remotion/package.json'); web = tmp / 'web'; (web / 'scripts').mkdir(parents=True); (web / 'demo-content').mkdir(); git = lambda *a: subprocess.run(['git', '-C', str(web), '-c', 'user.name=x', '-c', 'user.email=x@example.com', *a], check=True, capture_output=True)
        (web / 'package.json').write_text('{"scripts": {"seed:demo": "x"}}'); (web / 'scripts/seed-demo-content.ts').write_text('process.env.DEMO_PASSWORD'); (web / 'demo-content/flashcards.json').write_text('{"packs": []}'); git('init', '-q', '-b', json.loads((REAL / 'config.json').read_text())['memora_web']['branch']); git('add', '.'); git('commit', '-qm', 'x'); subprocess.run(['git', 'clone', '-q', str(web), str(tmp / 'memora-web')], check=True)
        self.env = {**os.environ, 'PATH': f'{HERE / "fake"}:{os.environ["PATH"]}', 'WORK': str(self.work), 'REAL': str(REAL), 'FAKE_LOG': str(tmp / 'calls.txt'), 'RETRY_FAST': '1', 'RETRY_WAIT_RUN': '1', 'DEMO_PASSWORD': 'x', 'CHROME_SHELL': shutil.which('true'), 'REEL_DATE': '2031-02-03', **env}
        self.env.pop('ELEVENLABS_API_KEY', None); (tmp / 'calls.txt').touch()

    def plan(self, slug, kind='line', *mistakes, **change):
        d = self.work / 'plans' / slug; d.mkdir(parents=True); p = full(kind, **{'slug': slug, **change}); (d / 'plan.json').write_text(json.dumps(p)); (d / 'compute.py').write_text(f'open("data.json", "w").write({json.dumps(DATA)!r})\n'); (d / 'scene.ts').write_text("import { type Scene } from '../../scene';\nexport const scene: Scene = {};\n"); [(d / m).touch() for m in mistakes]
        if kind == 'app': (d / 'capture.json').write_text(json.dumps({**CAPTURE, 'name': slug})); (d / 'content').mkdir(); (d / 'content/flashcards.json').write_text(json.dumps(PACK))
        return d

    def __call__(self, *a, **env):
        E = {**self.env, **({'MEMORA_WEB': str(self.tmp / 'memora-web')} if a[0] == 'prepare' else {}), **env}       # the app's repository lies beside the run's folder, and only prepare is told where (REELS-RUNBOOK.md)
        r = subprocess.run(['bash', str(self.root / 'plan.sh'), *a], capture_output=True, text=True, env=E, timeout=170); return r.returncode, r.stdout + r.stderr

    def calls(self, word): return [l for l in (self.tmp / 'calls.txt').read_text().splitlines() if word in l]


@pytest.fixture(scope='module')
def day(tmp_path_factory):
    d = Day(tmp_path_factory.mktemp('day')); d.said = {}; do = lambda *a: d.said.__setitem__(a, d(*a))
    d.plan(GOOD); d.plan(APP, 'app'); d.plan(STILL, 'line', 'still'); d.plan(CRASH, 'line', 'crash'); d.plan(MUTE, 'music'); do('prepare')
    for s in (GOOD, APP, STILL, CRASH, MUTE): do('validate', s)
    do('record', APP)
    for s in (GOOD, APP, STILL, CRASH): do('voice', s); do('check', s)
    do('check', MUTE); do('status'); do('draw'); d.after_draw = d.calls(' film'); do('finish'); return d


def test_each_step_works_or_says_why(day):
    for k, (code, out) in day.said.items(): assert (code != 0) == (k == ('check', STILL)), (k, out[-3000:])
    why = (day.work / 'check' / STILL / 'error.txt').read_text(); assert 'stands still' in why and why.strip()[:300] in day.said['check', STILL][1]


def test_a_bad_reel_leaves_the_others_alone(day):
    got = sorted(f.name for f in (day.work / 'out/deliver').iterdir()); assert got == sorted(f'2031-02-03-reel {n}{x}' for n in (1, 2, 5) for x in ('.mp4', '-cover.jpg')), day.said[('finish',)][1][-3000:]
    s = json.loads((day.work / 'out/summary.json').read_text()); assert [(r['n'], r['reel'], r['kind']) for r in s['reels']] == [(1, GOOD, 'line'), (2, APP, 'app'), (5, MUTE, 'music')] and all(r['ok'] and r['files']['reel'] == f'2031-02-03-reel {r["n"]}.mp4' for r in s['reels'])
    assert set(s['dropped']) == {STILL, CRASH} and 'stands still' in s['dropped'][STILL] and 'draw' in s['dropped'][CRASH]


def test_what_is_delivered_is_a_reel(day):
    R = json.loads((day.root / f'remotion/src/reels/{GOOD}/resolved.json').read_text()); j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(day.work / 'out/deliver/2031-02-03-reel 1.mp4')], capture_output=True, text=True).stdout); v, a = (next(s for s in j['streams'] if s['codec_type'] == t) for t in ('video', 'audio'))
    assert (v['codec_name'], v['width'], v['height'], a['codec_name'], a['sample_rate']) == ('h264', 1080, 1920, 'aac', '48000') and abs(float(j['format']['duration']) - R['dur']) < .1 and R['tone' if 'tone' in R else 'slug']


def test_a_music_reel_needs_no_voice(day):
    r = json.loads((day.work / 'out/summary.json').read_text())['reels'][2]; assert r['voice'] is None and r['tone'] is None and r['timeline']['kind'] == 'music' and r['timeline']['shape'] is None and 15 <= r['seconds'] <= 28 and r['script'].startswith('This tower is built to sway.')
    n = len(day.calls('tts.mjs')); code, out = day('voice', MUTE); assert code == 0 and 'no voice' in out and len(day.calls('tts.mjs')) == n, out


def test_the_summary_holds_what_the_records_need(day):
    a, b, _ = json.loads((day.work / 'out/summary.json').read_text())['reels']; T = b['timeline']; assert '*' not in a['script'] and '[' not in a['script'] and a['script'].startswith('This skyscraper is built') and a['script'].endswith('To learn more, sign up today.')
    assert (T['kind'], T['feature'], T['shape'], T['track'], T['tone']) == ('app', 'flashcards', b['shape'], b['track'], b['tone']) and a['timeline']['feature'] is None and T['seconds'] == b['seconds']
    assert [l['id'] for l in T['lines']][-1] == 'end' and all(l['dur'] > 0 and l['text'] and '*' not in l['text'] for l in T['lines'])
    ids = [x['id'] for x in T['scenes']]; assert ids[-2:] == ['app window', 'end card'] and 'app window' not in [x['id'] for x in a['timeline']['scenes']] and all(x['to'] > x['from'] for x in T['scenes']) and T['scenes'][0]['place']


def test_a_drawn_reel_is_put_together_while_others_wait(day):
    assert len(day.after_draw) == 3 and len(day.calls(' film')) == 3, 'draw makes the whole reel, finish only what is missing'
    assert len(day.calls(f'draw.mjs {CRASH}')) >= 3, 'a crash is tried again'


def test_the_sheet_shows_every_shot_with_what_is_said(day):
    c = day.work / 'check' / GOOD; assert (c / 'ok').exists() and (c / 'sheet-1.jpg').exists(); lines = (c / 'lines.txt').read_text(); assert 's0' in lines and 'This skyscraper is built' in lines


def test_status_says_where_every_reel_stands(day):
    out = day.said[('status',)][1]; row = lambda s: next(l for l in out.splitlines() if l.startswith(s)); assert 'checked' in row(GOOD) and 'recorded' in row(APP) and 'stands still' in row(STILL) and re.search(r'prepare\s+done', out), out


def test_the_voice_is_paid_for_once(day):
    n = len(day.calls('tts.mjs')); code, out = day('voice', GOOD); assert code == 0 and len(day.calls('tts.mjs')) == n and 'already' in out, out
    code, out = day('voice', GOOD, 'again'); assert code == 0 and len(day.calls('tts.mjs')) == n + 1, out


def test_a_plan_with_a_mistake_gets_no_voice(day):
    f = day.work / 'plans' / STILL / 'plan.json'; was = f.read_text(); n = len(day.calls('tts.mjs')); f.write_text(was.replace('Orbit', 'Thunder')); code, out = day('voice', STILL); f.write_text(was); assert code == 1 and 'track' in out and len(day.calls('tts.mjs')) == n, out


def test_only_what_changed_is_made_again(tmp_path):
    d = Day(tmp_path); s = 'r1-good-ball'; p = d.plan(s, 'line', 'crash-once'); (d.root / 'remotion/node_modules').mkdir(); other = d.root / 'remotion/src/reels/r9-other'; other.mkdir(parents=True); (other / 'scene.ts').write_text('typo')
    code, out = d('check', s); assert code == 1 and 'voice' in out                                # nothing to put on the clock yet
    for a in (('voice', s), ('check', s), ('draw',)): code, out = d(*a); assert code == 0, (a, out[-3000:])   # a mistake in another reel's code is not this one's
    assert 'attempt 2' in (d.work / 'retries.txt').read_text() and len(d.calls(' film')) == 1
    code, out = d('draw'); assert code == 0 and len(d.calls(' film')) == 1
    (p / 'scene.ts').write_text((p / 'scene.ts').read_text() + '// changed\n'); d('check', s); code, out = d('draw'); assert code == 0 and len(d.calls(' film')) == 2, out[-2000:]
    (p / 'scene.ts').write_text('export const scene = typo;\n'); code, out = d('check', s); assert code == 1 and "Cannot find name 'typo'" in out and 'r9-other' not in out
    code, out = d('finish'); assert code == 1 and 'no reel' in out                                 # its check no longer passes


def test_a_day_without_an_app_reel_builds_no_app(tmp_path):
    d = Day(tmp_path); (d.work / 'assignment.json').write_text(json.dumps({'reels': [{'n': 1, 'kind': 'line'}]})); code, out = d('prepare'); assert code == 0 and not d.calls('next build') and d.calls('in remotion'), out


def test_refused_credentials_stop_everything_at_once(tmp_path):
    d = Day(tmp_path, FAKE_401='1'); code, out = d('prepare'); assert code == 1 and 'ElevenLabs refused' in out and not d.calls('next build')
    d = Day(tmp_path / 'b'); d.env.pop('DEMO_PASSWORD'); code, out = d('prepare'); assert code == 1 and 'DEMO_PASSWORD' in out


def test_a_failed_build_gets_one_more_try(tmp_path):
    d = Day(tmp_path, FAKE_BUILD_FAILS='1'); code, out = d('prepare'); assert code == 1 and len(d.calls('next build')) == 2 and 'attempt 2 of 2' in (d.work / 'retries.txt').read_text()
    d.plan(APP, 'app'); code, out = d('record', APP); assert code == 1 and 'prepare' in out


def test_the_silent_voice_is_told_apart_from_a_bad_script(tmp_path):
    d = Day(tmp_path); d.plan(GOOD, 'line', 'mute'); code, out = d('voice', GOOD); assert code == 1 and 'ElevenLabs answered 500' in out


def started(d, *a, **env):
    """the same as d(*a), but it runs beside the test: .communicate() waits for it"""
    E = {**d.env, **({'MEMORA_WEB': str(d.tmp / 'memora-web')} if a[0] == 'prepare' else {}), **env}
    return subprocess.Popen(['bash', str(d.root / 'plan.sh'), *a], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=E)


def until(what, seconds=60):
    end = time.time() + seconds
    while not what(): assert time.time() < end, 'waited too long'; time.sleep(.05)


def test_a_wrong_record_call_leaves_the_running_recording_alone(tmp_path):
    d = Day(tmp_path); d.plan(APP, 'app', 'slow'); d.plan('r3-other-ball', 'app', track='Thunder'); code, out = d('prepare'); assert code == 0, out[-2000:]
    first = started(d, 'record', APP); until(lambda: d.calls('runner.mjs'))
    for slug in ('r9-no-such-reel', 'r3-other-ball'): code, out = d('record', slug); assert code == 1, out
    out = first.communicate(timeout=120)[0]; assert first.returncode == 0 and len(d.calls('runner.mjs')) == 1, out[-2000:]


def test_a_recording_waits_through_the_second_build(tmp_path):
    d = Day(tmp_path, FAKE_BUILD_FAILS='once'); d.plan(APP, 'app'); build = started(d, 'prepare'); until(lambda: d.calls('next build'))
    film = started(d, 'record', APP); a, b = build.communicate(timeout=120)[0], film.communicate(timeout=120)[0]
    assert len(d.calls('next build')) == 2 and build.returncode == 0 and 'already running' not in a, a[-2000:]
    assert film.returncode == 0, b[-2000:]


def test_a_day_of_only_the_two_new_kinds(tmp_path):
    """the two worked examples go the whole way: no app, a direction in front of a line, an end that runs into the start, and what tomorrow has to know is in the records"""
    d = Day(tmp_path); (d.work / 'assignment.json').write_text(json.dumps({'reels': [{'kind': 'story'}, {'kind': 'education'}]})); code, out = d('prepare'); assert code == 0 and 'the demo app is not built' in out, out; (d.work / 'assignment.json').unlink(); E = ('r1-clown-nose', 'r2-missing-corner')
    for s in E: shutil.copytree(REAL / 'examples' / s, d.work / 'plans' / s, ignore=shutil.ignore_patterns('data.json', '__pycache__'))
    for s in E:
        for step in ('validate', 'voice', 'check'): code, out = d(step, s, FAKE_SPEED='3.7' if s == E[0] else '2.9'); assert code == 0, (s, step, out[-3000:])
    code, out = d('finish'); assert code == 0, out[-3000:]; S = json.loads((d.work / 'out/summary.json').read_text()); assert [(r['kind'], r['ok']) for r in S['reels']] == [('story', True), ('education', True)] and not S['dropped'], S
    for r in S['reels']:
        plan = json.loads((d.work / 'plans' / r['reel'] / 'plan.json').read_text()); assert r['told'] == r['timeline']['told'] == plan['told'] and r['timeline']['explain'] == plan['explain'] and '[' not in r['script'] and 'Memora' not in r['script'] and 'end card' not in [x['id'] for x in r['timeline']['scenes']]
    sql = subprocess.run([sys.executable, str(REAL / 'plan/reel_sql.py'), 'sent', str(d.work / 'out/summary.json')], capture_output=True, text=True).stdout; assert '[story] told: ' in sql and '[education] told: ' in sql
