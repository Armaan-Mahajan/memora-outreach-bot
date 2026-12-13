# validate_plan.py <plan_dir> <config.json> — the plan.json every teach reel needs (REELS-RUNBOOK.md "The reel", teach_rules.py).
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from voice_lint import lint, untag   # written-not-said habits (KIT.md "How it should sound"); untag: audio tags aren't words
from teach_rules import teach_problems   # teach reels: REELS-RUNBOOK.md "The reel"
from tone import tone_problems       # one tone for the whole reel (KIT.md "Tone")
d, cfg = sys.argv[1], json.load(open(sys.argv[2])); problems = []
try: p = json.load(open(os.path.join(d, 'plan.json')))
except Exception as e: sys.exit(f'PLAN INVALID\n  - plan.json: {e}')
slug = os.path.basename(os.path.normpath(d))
if p.get('slug') != slug: problems.append(f'slug "{p.get("slug")}" must equal the folder name "{slug}"')
if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,60}', slug): problems.append('slug: lowercase letters, digits, hyphens (3-61 chars)')
# what a teach reel is (feature, timeline, title block, claim / bridge / callback, numbers, cover, shape): teach_rules.py
content = ''
cdir = os.path.join(d, 'content')
if os.path.isdir(cdir):
    for f in sorted(os.listdir(cdir)):
        if f.endswith('.json'): content += open(os.path.join(cdir, f)).read() + '\n'
data = None
if not os.path.exists(os.path.join(d, 'compute.py')):
    problems.append('compute.py missing: every number and shape the teach part shows is computed and checked there, then written to data.json')
elif not os.path.exists(os.path.join(d, 'data.json')): problems.append('data.json missing: run compute.py (plan.sh validate runs it first)')
else:
    try: data = json.load(open(os.path.join(d, 'data.json')))
    except Exception as e: problems.append(f'data.json: {e}')
problems += teach_problems(p, content, data)
t = p.get('topic')
if not (isinstance(t, dict) and isinstance(t.get('topic'), str) and t['topic'].strip()): problems.append('topic: {"topic": "...", "subject": "...", "level": "..."} required')
sec = p.get('seconds')
tl = p.get('timeline')
vo = p.get('vo') or {}
roster = [v['name'] for v in cfg.get('voices', [])]
if vo.get('voice') not in roster: problems.append(f'vo.voice must be one of the roster: {roster}')
lines = vo.get('lines') or []
problems += tone_problems(vo)
for i, l in enumerate(lines):
    if not (isinstance(l, dict) and isinstance(l.get('text'), str) and l['text'].strip()): problems.append(f'vo.lines[{i}]: text required'); continue
    if sum(k in l for k in ('at', 'end')) != 1: problems.append(f'vo.lines[{i}]: exactly one of "at" / "end"')
    sh = l.get('shows')
    if not (isinstance(sh, str) and 3 <= len(sh.strip()) <= 120):
        problems.append(f'vo.lines[{i}]: "shows": what is on screen while this line is spoken, specifically (3-120 chars) — KIT.md "Narrate the screen"')
total = sum(len(l.get('text', '')) for l in lines if isinstance(l, dict))
WPS = 2.4     # measured pace of the roster voices on eleven_v4 (2.4-2.6 words/s): estimate with this, not faster
words = [len(untag(l.get('text', '')).split()) for l in lines if isinstance(l, dict)]
est = sum(words) / WPS
if isinstance(sec, list) and len(sec) == 2 and all(isinstance(x, (int, float)) for x in sec) and est > sec[1] - 6:
    problems.append(f'voiceover is ~{est:.0f} s at {WPS} words/s, too much for a reel of at most {sec[1]} s (the app part and the outro need ~6 s with no words): cut words')
for x in (tl or []):
    if isinstance(x, dict) and 'max' in x and not (x.get('kind') == 'footage' and isinstance(x['max'], (int, float)) and 1 <= x['max'] <= 30):
        problems.append(f'segment "{x.get("id")}": "max" (1-30 s) is only for footage segments')
if p.get('thumbnail_alt') is not None and p.get('thumbnail') is None: problems.append('thumbnail_alt needs a "thumbnail" too')
L = [untag(l.get('text', '')) for l in lines if isinstance(l, dict)]
problems += lint(L, spoken=True, label=lambda i: f'vo.lines[{i}]')
for k in ('title', 'subtitle', 'reveal'):
    if isinstance(p.get(k), str): problems += lint([re.sub(r'[*_~]', '', p[k])], spoken=False, label=lambda i, k=k: k)
if problems: print('PLAN INVALID'); [print('  - ' + x) for x in problems]; sys.exit(1)
print(f'plan ok ({p["feature"]}, voice {vo["voice"]}, {len(lines)} lines, {total} chars, ~{est:.1f} s of speech at {WPS} words/s: ' + ', '.join(f'{w / WPS:.1f}' for w in words) + ')')
