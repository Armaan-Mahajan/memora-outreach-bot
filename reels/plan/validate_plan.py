"""validate_plan.py <plan_dir> <config.json>: everything about a plan.json that can be checked before the voice is paid for
(KIT.md "The plan"). The script itself is in script_rules.py, phrases in voice_lint.py."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from script_rules import FEATURES, NEW, STORY, plain, script_problems
from tone import tone_problems
from two_kinds import GOES_BACK, RULES, thinking_problems
from voice_lint import alt_problems, lint
REELS = os.path.join(HERE, '..')
TRACKS = list(json.load(open(os.path.join(REELS, 'sound/tracks/tracks.json'))))
SFX = list(json.load(open(os.path.join(REELS, 'sound/sfx/sfx.json'))))
PLACES = re.findall(r"^  ([a-z]+): \{ about:", open(os.path.join(REELS, 'remotion/src/scene/places.ts'), encoding='utf-8').read(), re.M)
TITLE = 42                      # letters of the cover's title: three or four words a second look can take in
SHOTS, STAY, SOUNDS = (8, 16), 18, 4     # pictures in a reel · words one of them may stay for (about 6 s) · sounds the pictures make
MUSIC_SHOTS, MUSIC_STAY, BEATS = (5, 14), 10, (4, 16)       # the same for a reel without a voice · beats one of its lines may stand
STORY_SHOTS, STORY_STAY, STORY_SOUNDS = (16, 28), 9, 8      # and for a story with people: a new picture every second and a half
AIR = {'whoosh', 'swish', 'gust', 'wind', 'rise', 'swell'}       # moving air, and what leads up to something
FOOTAGE = {'course': ('outline_done', 'outline_scrolled'), 'quiz': ('results_open',), 'flashcards': ('results_open',)}      # the window shows it from the click on Generate to here: all of it is built
SOUND_KEYS = {'play', 'on', 'shot', 'word', 'n', 'after', 'gain', 'pitch', 'note', 'pan', 'times', 'over', 'climb'}
ANCHOR = re.compile(r'(click:[a-z0-9_]+|[a-z0-9_]+)(?:#\d+)?(?:[+-]\d+(?:\.\d+)?)?')
bare = lambda w: re.sub(r'[^\w]', '', w.lower())


def shot_problems(p, ids, T):
    """shots, sounds and the cover hang on lines and words of the script"""
    music, story = p.get('kind') == 'music', p.get('shape') == STORY; many, stay, loud = (MUSIC_SHOTS, MUSIC_STAY, 0) if music else (STORY_SHOTS, STORY_STAY, STORY_SOUNDS) if story else (SHOTS, STAY, SOUNDS); new = p.get('kind') in NEW; out, W = [], {k: [bare(w) for w in t.split()] for k, t in zip(ids, T)}; start, n = {}, 0
    for k in ids: start[k] = n; n += len(W[k])

    if new: N = RULES[p['kind']]; many, stay, loud = N['shots'], N['stay'], N['sounds']

    def place(x, who):
        """how many words into the script something starts, or None with a problem"""
        on = x.get('on')
        if on not in W: out.append(f'{who}: there is no line "{on}". Lines: {", ".join(ids)}'); return None
        if 'word' not in x: return start[on]
        hit = [i for i, w in enumerate(W[on]) if w == bare(str(x['word']))]; k = int(x.get('n', 1))
        if len(hit) < k: out.append(f'{who}: "{x["word"]}" is said {len(hit)} time(s) in line "{on}": {" ".join(W[on])}'); return None
        return start[on] + hit[k - 1]

    S = [s for s in p.get('shots') or [] if isinstance(s, dict)]; names = [s.get('id') for s in S]
    if not many[0] <= len(S) <= many[1]: out.append(f'{len(S)} shots, {many[0]} to {many[1]}: {"a new picture every two seconds or so" if new else "a new picture every second and a half" if story else "a new picture for almost every line"}')
    for x in names:
        if not (isinstance(x, str) and re.fullmatch(r'[a-z][A-Za-z0-9_]*', x)): out.append(f'shot "{x}": an id is one word, like inside or top_view (scene.ts has the same name)')
    if len(set(names)) < len(names): out.append('two shots have the same id')
    if S and (S[0].get('on') != ids[0] or 'word' in S[0]): out.append(f'the first shot has to start with the first line: "on": "{ids[0]}" and no "word"')
    at = []
    for s in S:
        who = f'shot "{s.get("id")}"'; a = place(s, who); at.append(a)
        if s.get('on') == ids[-1] and not new: out.append(f'{who}: the last line is the end card, over the last picture: no shot of its own')
        if s.get('place') not in PLACES: out.append(f'{who}: there is no place "{s.get("place")}". Places: {", ".join(PLACES)}')
    for i in range(1, len(S)):
        if None not in (at[i - 1], at[i]) and at[i] <= at[i - 1]: out.append(f'shot "{S[i].get("id")}" starts before or with "{S[i - 1].get("id")}": put the shots in the order they are said')
    if len({s.get('place') for s in S}) < 2 and not new: out.append('a reel is set in at least two different places')
    pay = p.get('payoff')
    if pay in W and start[pay] not in at: out.append(f'the answer (line "{pay}") needs a picture of its own: a shot that starts with that line')
    a = p.get('app') if p.get('kind') == 'app' and isinstance(p.get('app'), dict) else {}; under = [k for k in (a.get('on'),) if k in W]
    lo, hi = (start[under[0]], start[under[-1]] + len(W[under[-1]])) if under else (0, 0); end = n if new else start[ids[-1]]
    for s, x, y in zip(S, at, at[1:] + [end]):
        if None in (x, y): continue
        long = (y - x) - max(0, min(y, hi) - max(x, lo))         # the window over it is something to look at too
        most = GOES_BACK if new and s is S[-1] else stay
        if long > most: out.append(f'shot "{s.get("id")}" stays for {long} words (about {long / 2.8:.0f} s), {most} at most: cut to another picture on the way')
    stays = {x: S[i - 1].get('id') for i, x in enumerate(at) if i and x is not None and S[i].get('place') == S[i - 1].get('place')}; cuts = {n: x for n, x in zip(names, at)}
    for i, s in enumerate(p.get('sounds') or [], 1):
        who = f'sound {i} ({s.get("play")})'
        if s.get('play') not in SFX: out.append(f'{who}: there is no such sound. Sounds: {", ".join(SFX)}')
        if set(s) - SOUND_KEYS: out.append(f'{who}: unknown {", ".join(sorted(set(s) - SOUND_KEYS))} (there is {", ".join(sorted(SOUND_KEYS))})')
        if ('on' in s) == ('shot' in s): out.append(f'{who}: hang it on a line ("on", and "word" if you like) or on the start of a "shot"')
        elif 'shot' in s and s['shot'] not in names: out.append(f'{who}: there is no shot "{s["shot"]}". Shots: {", ".join(map(str, names))}')
        else:
            x = cuts[s['shot']] if 'shot' in s else place(s, who); between = ('shot' in s or x == start.get(s['on'])) and not (new and float(s.get('after', 0)) >= .1)
            if s.get('play') in AIR and between and (x in stays or (x and x not in cuts.values())): out.append(f'{who}: it comes between two lines while the picture stays in the same place. Air moves only into another place, or on the word for something that moves in the picture')
    if music and p.get('sounds'): out.append('sounds: a music reel has only its track, no sounds')
    if 'hush' in p:                              # the music stops from one word to another, so that the punchline lands in silence
        h = p['hush'] if isinstance(p['hush'], dict) else {}; ends = [place(h[k], f'hush.{k}') if isinstance(h.get(k), dict) else out.append(f'hush.{k}: where the music {"stops" if k == "from" else "comes back"} is missing: {{"on": "<line>", "word": "<word>"}}') for k in ('from', 'to')]
        if not story and not new: out.append('hush: only a story with people has a silence, the music of the other reels stays at one level')
        elif None not in ends and ends[0] >= ends[1]: out.append('hush: "from" has to come before "to"')
    if len(p.get('sounds') or []) < loud: out.append(f'{len(p.get("sounds") or [])} sounds, at least {loud}: what moves in the pictures makes a sound (cuts, the answer and the end card have theirs already)')
    spans = {s.get('id'): (x, y) for s, x, y in zip(S, at, at[1:] + [end])}; words = [w for k in ids for w in W[k]]; cover = p.get('cover'); out += picture_problems(cover, 'cover', spans, words)
    if isinstance(cover, dict): out += [f'cover: alt {x}' for x in alt_problems([cover.get('alt') or ''])]
    if new:
        g = p.get('sign') if isinstance(p.get('sign'), dict) else {}
        if g.get('shot') not in names or len(str(g.get('on') or '').split()) < 2: out.append('sign: the name Memora stands on something in one picture (a ship, a van, a mug, a shop): {"shot": "<which one>", "on": "<on what>"}')
    return out + (['carousel: there are reels only now, leave it out'] if 'carousel' in p else [])


def picture_problems(x, who, spans, words):
    """a still picture of the reel: {"shot", and "at" (0 to 1 through it) or "word" (just after it is said)}"""
    if not isinstance(x, dict) or x.get('shot') not in spans: return [f'{who}: there is no shot "{(x or {}).get("shot") if isinstance(x, dict) else x}". Shots: {", ".join(map(str, spans))}']
    if 'word' in x:
        a, b = spans[x['shot']]
        if None not in (a, b) and bare(str(x['word'])) not in words[a:b]: return [f'{who}: "{x["word"]}" is not said during shot "{x["shot"]}": {" ".join(words[a:b])}']
    elif not (isinstance(x.get('at', .6), (int, float)) and 0 <= x.get('at', .6) <= 1): return [f'{who}: "at" goes from 0 to 1, the start to the end of the shot']
    return []


def app_problems(p, d, ids):
    """the window with Memora at work: what the app makes, the one line over it, and which piece of the recording it shows"""
    a = p.get('app')
    if p.get('kind') != 'app': return [f'app: a {p.get("kind")} reel has no app window'] if a else []
    if not isinstance(a, dict): return ['app: {"feature", "on", "from", "to"} is missing: what the window shows, and during which line']
    out = []; on = a.get('on')
    if a.get('feature') not in FEATURES: out.append(f'app.feature must be one of {", ".join(FEATURES)}')
    if on not in ids: out.append(f'app.on: there is no line "{on}". Lines: {", ".join(ids)}')
    elif on == ids[0]: out.append('app: line 1 is the claim: the window comes later')
    elif p.get('payoff') == on: out.append(f'app: the answer (line "{p["payoff"]}") is said over its own picture, so not over the window')
    if 'lines' in a: out.append('app.lines: the window stays for one line ("on"), and that line is all the voice says about the app')
    if a.get('feature') in FEATURES:
        f = {'course': 'course.json', 'quiz': 'quiz.json', 'flashcards': 'flashcards.json'}[a['feature']]
        if not os.path.exists(os.path.join(d, 'content', f)): out.append(f'content/{f} is missing: what the app makes in the recording, on this topic')
    try: steps = json.load(open(os.path.join(d, 'capture.json'))).get('steps', [])
    except Exception as e: return out + [f'capture.json: the recording script is missing or broken ({e})']
    known = ['rec_start', 'rec_end', *(f'click:{s["as"]}' for s in steps if s.get('do') == 'click' and s.get('as')), *(s['mark'] for s in steps if s.get('mark'))]
    for k in ('from', 'to'):
        m = ANCHOR.fullmatch(str(a.get(k, '')).strip())
        if not m: out.append(f'app.{k}: cannot read "{a.get(k)}": a moment of the recording, like click:generate-0.4 or results_open+2')
        elif a.get('feature') in FOOTAGE and m[1] not in (allowed := ('click:generate',) if k == 'from' else FOOTAGE[a['feature']]): out.append(f'app.{k}: the window shows the whole build, from click:generate to {" or ".join(FOOTAGE[a["feature"]])}: {k} hangs on {" or ".join(allowed)}, not on "{m[1]}"')
        elif m[1] not in known: out.append(f'app.{k}: "{m[1]}" is not in capture.json. It has {", ".join(dict.fromkeys(known))}')
    return out


def plan_problems(p, d, cfg):
    out = []; slug = os.path.basename(os.path.normpath(d)); data = None
    if p.get('slug') != slug: out.append(f'slug "{p.get("slug")}" must equal the folder name "{slug}"')
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,60}', slug): out.append('slug: lower-case letters, digits and hyphens (3 to 61)')
    if not os.path.exists(os.path.join(d, 'compute.py')): out.append('compute.py is missing: it works out and checks every number and shape of the reel, then writes data.json')
    try: data = json.load(open(os.path.join(d, 'data.json')))
    except Exception as e: out.append(f'data.json: run compute.py first ({e})')
    if not os.path.exists(os.path.join(d, 'scene.ts')): out.append('scene.ts is missing: the pictures, one entry per shot (KIT.md)')
    t = p.get('topic')
    if not (isinstance(t, dict) and all(isinstance(t.get(k), str) and t[k].strip() for k in ('slug', 'topic', 'subject', 'level'))): out.append('topic: {"slug", "topic", "subject", "level"} from today\'s assignment')
    h = plain(p.get('hook') or '')
    if not h: out.append('hook: the cover\'s title is missing: a few words, the key word marked (Built to *sway*)')
    elif '?' in h and p.get('kind') not in NEW: out.append('hook: the cover makes the claim, it never asks a question')
    elif len(h) > TITLE: out.append(f'hook: {len(h)} letters, {TITLE} at most fit the cover')
    if p.get('track') not in TRACKS: out.append(f'track "{p.get("track")}" must be one of {", ".join(TRACKS)} (today\'s assignment names it)')
    vo = p.get('vo') or {}; names = [v['name'] for v in cfg.get('voices', [])]
    music = p.get('kind') == 'music'
    if music: out += [f'vo.{k}: a music reel has no voice, only lines on the screen' for k in ('voice', 'tone') if vo.get(k)]
    elif vo.get('voice') not in names: out.append(f'vo.voice must be {" or ".join(names)}')
    for l in vo.get('lines') or []:
        b = l.get('beats') if isinstance(l, dict) else None
        if b is None: continue
        if not music: out.append(f'line "{l.get("id")}": beats belong to a music reel; here the voice says how long a line takes')
        elif type(b) is not int or b % 2 or not BEATS[0] <= b <= BEATS[1]: out.append(f'line "{l.get("id")}": beats is an even number from {BEATS[0]} to {BEATS[1]} (two are a second)')
    new = p.get('kind') in NEW; out += tone_problems(vo, story=p.get('shape') == STORY, free=new); script = script_problems(p, data); out += script; lines = [l for l in vo.get('lines') or [] if isinstance(l, dict)]
    T = [plain(l.get('text', '')) for l in lines]; ids = [l.get('id') for l in lines]
    out += lint([l.get('text', '') for l in lines], label=lambda i: f'line "{ids[i]}"', free=new) + (lint([h], spoken=False, label=lambda i: 'hook') if h else [])
    if T and all(isinstance(k, str) for k in ids) and len(set(ids)) == len(ids): out += shot_problems(p, ids, T) + app_problems(p, d, ids)
    if new:
        f = os.path.join(d, 'thinking.md'); out += thinking_problems(open(f, encoding='utf-8').read() if os.path.exists(f) else '', p)
        if p.get('shape'): out.append('shape: a story or an education reel has none, leave it out: "told" says in your own words how it goes')
        if not any(re.search('memora', open(os.path.join(d, x), encoding='utf-8').read(), re.I) for x in os.listdir(d) if x.endswith('.ts')): out.append('sign: no scene file writes "Memora" on anything')
    return out


def main(argv):
    d, cfg = argv[0], json.load(open(argv[1]))
    try: p = json.load(open(os.path.join(d, 'plan.json')))
    except Exception as e: sys.exit(f'PLAN INVALID\n  - plan.json: {e}')
    out = plan_problems(p, d, cfg)
    if out: print('PLAN INVALID'); [print('  - ' + x) for x in out]; sys.exit(1)
    T = [plain(l['text']) for l in p['vo']['lines']]; print(f'plan ok: {"people" if p.get("shape") == STORY else p["kind"]} reel, {p["track"]}, {len(T)} lines, {sum(len(t.split()) for t in T)} words, {len(p["shots"])} shots, {len(p.get("sounds") or [])} sounds')


if __name__ == '__main__': main(sys.argv[1:])
