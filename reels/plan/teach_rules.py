"""teach_rules.py: what a teach reel's plan.json must hold (REELS-RUNBOOK.md "The reel", KIT.md "Teach reels").

teach_problems(plan, content_text, data) -> list of problems (empty = fine):
  - feature: course | quiz | flashcards (the app part generates one of these)
  - timeline: hook (scene) · ask_* scenes (optional) · ask (footage) · turn (footage) · teach* (≥ 1 scene) · outro (scene)
  - the title block: kicker, title (a claim, never a question), optional subtitle and reveal (the learning bot's rules)
  - lines: every line has an id; line 1 is the claim (no "?"); a line in the ask part says the narrator asked Memora
    ("I asked Memora"); the turn line names Memora; the line "payoff" calls back to the hook (shares a key word with
    line 1 or the title)
  - numbers: every number spoken outside the app part is in the content the app shows (content/*.json) and in data.json
    (compute.py's checked values), spelled or written: "ninety percent" = 90% = 0.9, "a third" = 1/3 = 0.333
  - seconds within 35-45; the cover (thumbnail) is a scene frame: hook or teach*
  - shape: the learning bot's shapes, their signature checked on the teach lines
"""
import re
from voice_lint import untag

FEATURES = ('course', 'quiz', 'flashcards')
SHAPES = ['puzzle', 'build-up', 'wrong-guess', 'picture-first', 'backwards']   # the learning bot's (its FORMAT.md "Shapes")
SECONDS = (35, 45)   # Armaan, 2026-12-19: short-first (on YouTube the shorter reels perform best); was 45-75

STOP = set("""about above after again against also because been before being below between both came come could does doing
down during each even every from further have having here into itself just like made make many more most much must never only
other over same should since some such than that their them then there these they thing things this those through under until
very want were what when where which while will with would your yours that's it's there's here's""".split())


def content_words(text):
    """the words that carry meaning, stemmed (the learning bot's check_script.content)"""
    out = set()
    for w in re.findall(r"[a-z']+", re.sub(r"[*_~]", "", untag(text or '')).lower()):
        w = w.strip("'")
        if len(w) < 4 or w in STOP: continue
        out.add(w[:5] if len(w) > 5 else w.rstrip("s"))
    return out


def plain(t): return untag(re.sub(r"[*_~]", "", t or "")).strip()


# ── numbers ──
DIGITS = {'zero': 0, 'nought': 0, 'oh': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9}
UNITS = {**{k: v for k, v in DIGITS.items() if k != 'oh'}, 'ten': 10, 'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14,
         'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18, 'nineteen': 19}
TENS = {'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90}
SCALES = {'thousand': 1e3, 'million': 1e6, 'billion': 1e9}
FRACS = {'half': 2, 'halves': 2, 'third': 3, 'thirds': 3, 'quarter': 4, 'quarters': 4, 'fifth': 5, 'fifths': 5, 'sixth': 6, 'sixths': 6,
         'seventh': 7, 'sevenths': 7, 'eighth': 8, 'eighths': 8, 'ninth': 9, 'ninths': 9, 'tenth': 10, 'tenths': 10}


def spoken_numbers(text):
    """the numbers a line says, as values: digits, or words ("two hundred and fifty", "nought point nine", "two thirds",
    "ninety percent" → 90 and 0.9). A bare "one" / "a" is a word, not a number ("no one", "one of them")."""
    toks = re.findall(r"[a-z]+|\d+(?:\.\d+)?%?", plain(text).lower().replace('-', ' ').replace(',', ''))
    out, i = set(), 0
    pct = lambda j: j < len(toks) and (toks[j] == 'percent' or toks[j:j + 2] == ['per', 'cent'])
    while i < len(toks):
        tk = toks[i]
        if tk[0].isdigit():
            v = float(tk.rstrip('%')); out.add(v)
            if tk.endswith('%') or pct(i + 1): out.add(v / 100)
            i += 1; continue
        if not (tk in UNITS or tk in TENS or (tk == 'a' and i + 1 < len(toks) and toks[i + 1] in FRACS)):
            i += 1; continue
        j, total, cur = i, 0.0, 0.0
        if tk == 'a': cur, j = 1.0, i + 1
        while j < len(toks):
            w = toks[j]
            if w in UNITS: cur += UNITS[w]
            elif w in TENS: cur += TENS[w]
            elif w == 'hundred': cur = (cur or 1) * 100
            elif w in SCALES: total += (cur or 1) * SCALES[w]; cur = 0
            elif w == 'and' and j + 1 < len(toks) and (toks[j + 1] in UNITS or toks[j + 1] in TENS) and j > i: pass
            else: break
            j += 1
        val, simple = total + cur, j - i == 1
        if j + 1 < len(toks) and toks[j] == 'point' and toks[j + 1] in DIGITS:
            k, ds = j + 1, ''
            while k < len(toks) and toks[k] in DIGITS: ds += str(DIGITS[toks[k]]); k += 1
            val, j, simple = float(f'{int(val)}.{ds}'), k, False
        if j < len(toks) and toks[j] in FRACS: val, j, simple = val / FRACS[toks[j]], j + 1, False
        if simple and val == 1 and tk in ('one', 'a'): i = j; continue
        out.add(val)
        if pct(j): out.add(val / 100)
        i = j
    return out


def numbers_in(text):
    """every number written in a text (content the app shows, compute.py output): digits, 1/3, 90%, 1,000, and spelled ones"""
    out = set()
    for m in re.finditer(r'(?<![\w.])-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])-?\d+(?:\.\d+)?(?:e-?\d+)?(%)?(?:\s*/\s*(\d+(?:\.\d+)?))?', text):
        raw = m.group(0)
        if m.group(2):
            a, b = raw.split('/'); a, b = float(a.strip().rstrip('%')), float(b)
            out |= {a, b} | ({a / b} if b else set()); continue
        v = float(raw.replace(',', '').rstrip('%')); out.add(v); out.add(abs(v))
        if m.group(1): out.add(v / 100)
    return out | spoken_numbers(text)


def _flat(x):
    if isinstance(x, bool): return []
    if isinstance(x, (int, float)): return [str(x)]
    if isinstance(x, str): return [x]
    if isinstance(x, dict): return [s for v in x.values() for s in _flat(v)]
    if isinstance(x, list): return [s for v in x for s in _flat(v)]
    return []


def _has(v, pool): return any(abs(v - c) <= max(1e-9, 0.005 * abs(v)) for c in pool)


def _fmt(v): return f'{v:g}' if abs(v) >= 0.001 else f'{v:.3g}'


# ── the plan ──
def owners(plan):
    """the timeline segment each voice line belongs to: the one its "seg:" names, "next" = the previous line's, else None"""
    out = []
    for l in plan.get('vo', {}).get('lines', []):
        at = l.get('at') if isinstance(l, dict) else None
        m = re.match(r'seg:([a-z][a-z0-9_]*)', at or '')
        out.append(m.group(1) if m else (out[-1] if at == 'next' and out else None))
    return out


def teach_problems(plan, content_text, data):
    p = []
    if plan.get('feature') not in FEATURES:
        p.append(f'feature "{plan.get("feature")}": teach reels show the app generating a course | quiz | flashcards '
                 '(the agent, autopilot, overview and adaptive reel types are retired; REELS-RUNBOOK.md "The reel")')
    tl = [x for x in plan.get('timeline') or [] if isinstance(x, dict)]
    sig = ' '.join(f'{x.get("id")}:{x.get("kind")}' for x in tl)
    if not re.fullmatch(r'hook:scene( ask_[a-z0-9_]+:scene)* ask:footage turn:footage( teach[a-z0-9_]*:scene)+ outro:scene', sig):
        p.append(f'timeline: segments hook, ask, turn, teach…, outro in that order: hook, teach… and outro are scenes, ask and turn '
                 f'footage, ask_* scenes may come before ask (now: {sig or "none"})')
    sec = plan.get('seconds')
    if not (isinstance(sec, list) and len(sec) == 2 and all(isinstance(x, (int, float)) for x in sec) and SECONDS[0] <= sec[0] < sec[1] <= SECONDS[1]):
        p.append(f'seconds: [min, max] target within {SECONDS[0]}-{SECONDS[1]}')
    # the title block (the learning bot's hook rules)
    k = plan.get('kicker')
    if not (isinstance(k, str) and k.strip()): p.append('missing "kicker": the name of the thing, set small over the title ("Orbits")')
    elif len(k) > 32 or re.search(r'[*_~?]', k): p.append('kicker: ≤ 32 characters, plain text, no question')
    title = plan.get('title')
    if not (isinstance(title, str) and title.strip()): p.append('missing "title": the claim, with its key word marked (*falling*)')
    else:
        if '?' in plain(title): p.append('title: a claim that sounds wrong ("Orbit is *falling*"), never a question')
        if len(plain(title)) > 52: p.append(f'title: {len(plain(title))} characters (max 52)')
        if not re.search(r'[*_~][^*_~]+[*_~]', title): p.append('title: mark its key word (*word*) so it glows')
    if plan.get('subtitle') is not None and not (isinstance(plan['subtitle'], str) and len(plain(plan['subtitle'])) <= 48 and not re.search(r'[*_~]', plan['subtitle'])):
        p.append('subtitle: ≤ 48 characters, plain text')
    if plan.get('reveal') is not None and not (isinstance(plan['reveal'], str) and 0 < len(plain(plan['reveal'])) <= 52):
        p.append('reveal: the answer the title swaps to at the payoff, ≤ 52 characters')
    # lines
    lines = [l for l in plan.get('vo', {}).get('lines') or [] if isinstance(l, dict)]
    L = [plain(l.get('text', '')) for l in lines]
    own = owners(plan)
    for i, l in enumerate(lines):
        if not (isinstance(l.get('id'), str) and re.fullmatch(r'[a-z][a-z0-9_-]*', l['id'])):
            p.append(f'vo.lines[{i}]: an "id" (lowercase) is required: the teach scene times itself to it (B.line("<id>"))')
    if not 5 <= len(lines) <= 20: p.append(f'vo.lines: {len(lines)} lines (5-20)')
    chars = sum(len(t) for t in L)
    if chars > 1000: p.append(f'voiceover is {chars} characters (max 1000)')
    if L and '?' in L[0]: p.append('line 1: the hook is a claim said over the payoff picture, never a question')
    if lines and own[0] != 'hook': p.append('line 1 (the claim) is timed in the hook: "at": "seg:hook+0.3"')
    ask = [L[i] for i, o in enumerate(own) if o and re.fullmatch(r'ask(_[a-z0-9_]+)?', o)]
    if not any('Memora' in t and re.search(r"\b(I|I'm|I've|me|my)\b", t) for t in ask):
        p.append('the ask part: a line timed in "ask" says, in the first person, that you asked Memora ("So I asked Memora.")')
    if not any('Memora' in L[i] for i, o in enumerate(own) if o == 'turn'):
        p.append('the turn: a line timed in "turn" hands over from Memora ("Now that I\'ve learnt it from Memora, let me take you through it.")')
    pay = next((i for i, l in enumerate(lines) if l.get('id') == 'payoff'), None)
    if pay is None: p.append('a line with id "payoff": the end of the story, calling back to the hook (the title reveal lands on it)')
    elif L and not content_words(L[pay]) & (content_words(L[0]) | content_words(title or '')):
        p.append('payoff line: no callback to the hook: end on the claim from line 1 or the title, now explained (share a key word)')
    elif not (own[pay] or '').startswith('teach'): p.append('payoff line: it belongs in the teach part')
    # numbers: what the reel teaches is what Memora gave, and what compute.py checked
    pool, dpool = numbers_in(content_text or ''), (numbers_in('\n'.join(_flat(data))) if data is not None else None)
    for i, t in enumerate(L):
        if own[i] and (own[i].startswith('ask') or own[i] == 'turn'): continue
        for v in sorted(spoken_numbers(t)):
            pct_pair = v * 100 if v < 1 else None     # "ninety percent" also yields 0.9: either form may be in the content
            if not (_has(v, pool) or (pct_pair is not None and _has(pct_pair, pool) and v * 100 in spoken_numbers(t))):
                p.append(f'line "{lines[i].get("id", i + 1)}" says {_fmt(v)}, which is not in the content the app shows (content/*.json): '
                         'the reel teaches what Memora gave; put it in the content or change the line')
            if dpool is not None and not (_has(v, dpool) or (pct_pair is not None and _has(pct_pair, dpool) and v * 100 in spoken_numbers(t))):
                p.append(f'line "{lines[i].get("id", i + 1)}" says {_fmt(v)}, which compute.py never computed (data.json)')
    # the cover: a scene frame (the title block over the payoff picture)
    for key in ('thumbnail', 'thumbnail_alt'):
        th = plan.get(key)
        if th is None: continue
        scenes = [x['id'] for x in tl if x.get('kind') == 'scene' and (x['id'] == 'hook' or x['id'].startswith('teach'))]
        if not (isinstance(th, dict) and th.get('seg') in scenes and isinstance(th.get('at', 0.5), (int, float)) and 0 <= th.get('at', 0.5) <= 1):
            p.append(f'{key}: {{"seg": "hook" or a teach scene, "at": 0..1}}: the cover is the title block over the payoff picture, not app footage')
    # shape (the learning bot's), on the teach lines
    shape = plan.get('shape'); T = [L[i] for i, o in enumerate(own) if (o or '').startswith('teach')]
    if shape not in SHAPES: p.append(f'shape must be one of {SHAPES} (today\'s assignment names it)')
    elif T:
        half = [lines[i].get('text', '') for i, o in enumerate(own) if (o or '').startswith('teach')][: max(1, len(T) // 2)]
        if shape == 'puzzle' and not any(t.rstrip().endswith('?') for t in T[:2]):
            p.append('shape puzzle: the first or second teach line asks the question the picture then answers (ends with "?")')
        if shape == 'wrong-guess' and not any('~' in t for t in half):
            p.append('shape wrong-guess: say the tempting answer in the first half of the teach part and mark it ~wrong~')
        if shape == 'picture-first' and len(' '.join(T[:2]).split()) > 12:
            p.append(f'shape picture-first: the first two teach lines are the picture almost alone, ≤ 12 words (now {len(" ".join(T[:2]).split())})')
    return p
