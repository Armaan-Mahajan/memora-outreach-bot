# validate_plan.py <plan_dir> <config.json> — the plan.json shape every reel needs (REELS-RUNBOOK.md, "Reel types").
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from voice_lint import lint, untag   # written-not-said habits (KIT.md "How it should sound"); untag: audio tags aren't words
from history import SHAPES           # KIT.md "Shapes"
from tone import tone_problems       # one tone for the whole reel (KIT.md "Tone")
d, cfg = sys.argv[1], json.load(open(sys.argv[2])); problems = []
try: p = json.load(open(os.path.join(d, 'plan.json')))
except Exception as e: sys.exit(f'PLAN INVALID\n  - plan.json: {e}')
slug = os.path.basename(os.path.normpath(d))
if p.get('slug') != slug: problems.append(f'slug "{p.get("slug")}" must equal the folder name "{slug}"')
if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,60}', slug): problems.append('slug: lowercase letters, digits, hyphens (3-61 chars)')
TYPES = {'agent', 'quiz', 'flashcards', 'autopilot', 'overview', 'adaptive'}
if p.get('feature') not in TYPES: problems.append(f'feature must be one of {sorted(TYPES)}')
t = p.get('topic')
if not (isinstance(t, dict) and isinstance(t.get('topic'), str) and t['topic'].strip()): problems.append('topic: {"topic": "...", "level": "..."} required')
sec = p.get('seconds')
if not (isinstance(sec, list) and len(sec) == 2 and all(isinstance(x, (int, float)) for x in sec) and 15 <= sec[0] < sec[1] <= 60):
    problems.append('seconds: [min, max] target within 15-60')
tl = p.get('timeline')
if not (isinstance(tl, list) and tl): problems.append('timeline: a non-empty list of segments')
vo = p.get('vo') or {}
roster = [v['name'] for v in cfg.get('voices', [])]
if vo.get('voice') not in roster: problems.append(f'vo.voice must be one of the roster: {roster}')
lines = vo.get('lines') or []
problems += tone_problems(vo)
if not 2 <= len(lines) <= 10: problems.append(f'vo.lines: {len(lines)} lines (2-10)')
for i, l in enumerate(lines):
    if not (isinstance(l, dict) and isinstance(l.get('text'), str) and l['text'].strip()): problems.append(f'vo.lines[{i}]: text required'); continue
    if sum(k in l for k in ('at', 'end')) != 1: problems.append(f'vo.lines[{i}]: exactly one of "at" / "end"')
    sh = l.get('shows')
    if not (isinstance(sh, str) and 3 <= len(sh.strip()) <= 120):
        problems.append(f'vo.lines[{i}]: "shows": what is on screen while this line is spoken, specifically (3-120 chars) — KIT.md "Narrate the screen"')
total = sum(len(l.get('text', '')) for l in lines if isinstance(l, dict))
if total > 600: problems.append(f'voiceover is {total} characters (max 600: it must fit the reel)')
WPS = 2.4     # measured pace of the roster voices on eleven_v4 (2.4-2.6 words/s): estimate with this, not faster
words = [len(untag(l.get('text', '')).split()) for l in lines if isinstance(l, dict)]
est = sum(words) / WPS
if isinstance(sec, list) and len(sec) == 2 and est > sec[1] - 1.5:
    problems.append(f'voiceover is ~{est:.0f} s at {WPS} words/s, too much for a reel of at most {sec[1]} s: cut words')
if p.get('feature') == 'adaptive' and isinstance(tl, list) and not any(x.get('kind') == 'footage' and isinstance(x.get('max'), (int, float)) and x['max'] <= 4 for x in tl):
    problems.append('adaptive reels: the fast-forward footage segment needs "max": 4 or less (the run is never more than 4 s on screen)')
for x in (tl or []):
    if isinstance(x, dict) and 'max' in x and not (x.get('kind') == 'footage' and isinstance(x['max'], (int, float)) and 1 <= x['max'] <= 30):
        problems.append(f'segment "{x.get("id")}": "max" (1-30 s) is only for footage segments')
seg_ids = [x.get('id') for x in (tl or []) if isinstance(x, dict)]
footage_ids = [x.get('id') for x in (tl or []) if isinstance(x, dict) and x.get('kind') == 'footage']
for key in ('thumbnail', 'thumbnail_alt'):     # optional; resolve_plan.py defaults "thumbnail" to just after an action in the footage
    th = p.get(key)
    if th is None: continue
    if not (isinstance(th, dict) and th.get('seg') in seg_ids and isinstance(th.get('at', 0.85), (int, float)) and 0 <= th.get('at', 0.85) <= 1
            and isinstance(th.get('title', True), bool) and not set(th) - {'seg', 'at', 'title'}):
        problems.append(f'{key}: {{"seg": "<a footage segment id>", "at": 0..1, "title": true}} (how far through that segment; title: the hook on the cover)')
    elif th.get('seg') not in footage_ids:
        problems.append(f'{key}: "{th.get("seg")}" is a designed scene; the cover must show the app in action, so use a footage segment '
                        f'({", ".join(footage_ids) or "none in the timeline"}) at a moment something is happening')
if p.get('thumbnail_alt') is not None and p.get('thumbnail') is None: problems.append('thumbnail_alt needs a "thumbnail" too')
# shape: one of SHAPES (history.py check-plan holds it to today's assignment); the ones with a visible signature are checked here
shape = p.get('shape'); L = [untag(l.get('text', '')) for l in lines if isinstance(l, dict)]
if shape not in SHAPES: problems.append(f'shape must be one of {SHAPES} (today\'s assignment names it)')
elif L:
    first_person = sum(1 for t in L if re.search(r"\b(I|I'm|I've|I'll|I'd|my|me)\b", t))
    if shape == 'cold-open' and not (isinstance(tl, list) and tl and isinstance(tl[0], dict) and tl[0].get('kind') == 'footage'):
        problems.append('shape cold-open: the timeline starts on footage (the app mid-action), not a designed intro scene')
    if shape == 'question' and not L[0].rstrip().endswith('?'): problems.append('shape question: line 1 is the question (ends with "?")')
    if shape == 'walkthrough' and first_person < 2: problems.append('shape walkthrough: narrated in the first person as it happens (≥ 2 lines with I / my)')
    if shape == 'reaction' and sum(1 for t in L if len(t.split()) <= 6) < 2: problems.append('shape reaction: at least 2 short reaction lines (≤ 6 words)')
    if shape == 'challenge' and not re.search(r"\byou\b", ' '.join(L[:2]), re.I): problems.append('shape challenge: line 1 or 2 sets the viewer the challenge (says "you")')
problems += lint(L, spoken=True, label=lambda i: f'vo.lines[{i}]')
if isinstance(p.get('hook'), str): problems += lint([p['hook']], spoken=False, label=lambda i: 'hook')
if problems: print('PLAN INVALID'); [print('  - ' + x) for x in problems]; sys.exit(1)
print(f'plan ok ({p["feature"]}, voice {vo["voice"]}, {len(lines)} lines, {total} chars, ~{est:.1f} s of speech at {WPS} words/s: ' + ', '.join(f'{w / WPS:.1f}' for w in words) + ')')
