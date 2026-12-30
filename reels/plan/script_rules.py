"""script_rules.py: what a reel's script must hold (KIT.md "The script").

script_problems(plan, data) -> list of problems (empty = fine):
  - 9 to 15 lines, 102 to 116 words: that is 35 to 40 seconds in this voice, with short pauses
  - full sentences a person would say: 20 words at most, 7 to 14 on average, one under 4 words at most, never two of four words
    or fewer in a row, and no echoes ("Same curve, same waist.", "No glue, no nails.")
  - everyday words: a word of four or more syllables or eleven or more letters is listed in plan.terms with the line that
    explains it, the line it comes up in or the one right after
  - line 1 is the claim (13 words at most, no question); the payoff line gives the answer and shares a key word with it
  - Memora comes up once: an app reel has one line about the app that stops at what it makes, a line reel says "If you used Memora, you'd know that ..."
  - the last line is always "To learn more, sign up today."
  - every number said is in data.json, where compute.py checked it: "ninety percent" = 90% = 0.9, "a third" = 1/3 = 0.333
  - a music reel has no voice: 5 to 9 short lines that stand on the screen, 3 to 9 words each, a claim, an answer, no Memora line
  - a story with people (shape "story") has 8 to 12 lines, 100 to 115 words. Somebody speaks in "quotes" twice at least, the
    first time in the first three lines, and after the answer comes one more line, the punchline. plan.cast says who they are: the
    main character ("hero", the same in every story) and whoever is against them, who wants something and has a flaw, a habit that
    shows in three shots and a thing they always have; a line in which somebody speaks says who ("says"), and nobody says what
    anybody would ("That's impossible!")
  - the story shape's one sign: a puzzle asks its question early, a wrong guess says the guess in the first half
"""
import re
from voice_lint import sentences, untag

KINDS = ('app', 'line', 'music')                # before December 31, 2026: a window with Memora at work, the line "If you used Memora, ...", or no voice at all
FEATURES = ('course', 'quiz', 'flashcards')     # what the app makes in an app reel
NEW = ('story', 'education')                    # the two reels of a day since 31 December 2026: rules in two_kinds.py. The kinds above are what came before
EDUCATION = 'education'
SHAPES = ['puzzle', 'build-up', 'wrong-guess', 'picture-first', 'backwards']
STORY = 'story'                                 # a reel with people in it: a kind of its own among the line reels, so it is not in SHAPES and takes no turn there
LINES, WORDS, CLAIM, LONGEST, AVERAGE = (9, 15), (102, 116), 13, 20, (7, 14)     # Jack John says 3.2 words a second, with 0.3 s between two lines
MADE = {'course': r'(?<!of )\bcourses?\b', 'quiz': r'\bquiz(?:zes)?\b', 'flashcards': r'\bflash ?cards?\b'}; TOLD, AFTER = 14, 3     # how a line names what the app makes · words the app's line may have, and may still have after that
YOU = "If you used Memora, you'd know that"     # said and shown as it is; the same words in remotion/src/words/text.ts
FACT = 4                                        # words after it, at least: a real piece of the answer
END = 'To learn more, sign up today.'

STORY_LINES, STORY_WORDS, STORY_CLAIM, STORY_AVERAGE = (8, 12), (100, 115), 20, (6, 14)      # told faster: about 3.5 words a second
CHARS = 610                                     # the voice is paid by the character: with three reels a day, no script may cost more than this
SPEAKS, SOON = 2, 3                             # lines in which somebody speaks, at least · the first of them is among this many
HERO, SHEET, SEEN = 'hero', ('wants', 'flaw', 'habit', 'keeps'), 3      # the main character's name in plan.cast · what everybody else is · shots in which a habit shows, at least
ANYBODY = re.compile(r"\b(?:impossible|no way|(?:can'?t|cannot) (?:be|believe)|don'?t believe|just you wait|how dare you|you'?ll (?:regret|pay for) this)\b", re.I)      # what everybody shouts in every story
SPEECH = re.compile(r'["“][^"”]+["”]')
MUSIC_LINES, MUSIC_WORDS = (5, 9), (3, 9)       # a music reel's lines, the last one included · words in each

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


# ── the words ──
# long, but nobody needs them explained
EASY = set("""absolutely actually america american animation anybody anything astronaut calculate calculated calculator california
centimeter centimeters centimetre centimetres definitely development electric electrical electricity elevator escalator especially eventually everybody everyone
everything everywhere experiment experiments february geometry gradually helicopter helicopters imaginary imagination immediately impossible
independent individual infinite infinity information international january kilometer kilometers kilometre kilometres generation material
materials mathematical mathematician mathematicians mathematics millimeter millimeters millimetre millimetres motorcycle necessary
nevertheless ordinary original particular particularly photography population refrigerator responsible scientific skyscraper skyscrapers
supermarket swimmingpool technology television temperature temperatures thermometer trampoline understanding understand understood university usually
bacteria combination combinations alternative watermelon watermelons roller-coaster underneath complicated completely automatically basketball""".split())


def syllables(word):
    """how many syllables a word has, near enough: groups of vowels, less the silent endings, plus the split pairs"""
    w = re.sub(r"[^a-z]", "", word.lower())
    if len(w) <= 3: return 1 if w else 0
    w = re.sub(r"(?<=[^aeiouy])(?:es)$", lambda m: 'es' if re.search(r"(?:[sxzcg]|ch|sh)es$", w) else 's', w)
    if re.search(r"[^aeiouytd]ed$", w): w = w[:-2]
    elif w.endswith('e') and not re.search(r"[^aeiouy]le$", w): w = w[:-1]
    n = len(re.findall(r"[aeiouy]+", w))
    n += len(re.findall(r"(?<![tscg])i[ao](?!u)|(?<=[tscg])ia(?=[^ln])|(?<=[^qg])ua(?=[^y]|$)(?!i)|eo(?=[^nru])", w))
    return max(1, n)


def long_words(text):
    """the words of a line that need explaining, in lower case; names (a capital inside a sentence) don't"""
    out = []
    for s in sentences(text):
        for i, w in enumerate(re.findall(r"[^\W\d_][\w'’-]*", s)):
            low = w.lower().rstrip("'’"); low = re.sub(r"['’]s$", '', low)
            if (i and w[0].isupper()) or low in EASY: continue
            if any(syllables(x) >= 4 or len(x) >= 11 for x in low.split('-')): out.append(low)
    return out


# ── the sentences ──
HEADS = 'same|no|every|each|one|two|three|more|less|fewer|not|never|all|still|only|just|zero|another'
ECHO = re.compile(rf"(?:^|[,;:]\s+)(?:and\s+|but\s+)?(({HEADS})\s+[\w'’-]+(?:\s+[\w'’-]+)?,\s+(?:and\s+|but\s+)?\2\s+[\w'’-]+)", re.I)
first = lambda s: re.sub(r"[^a-z']", '', s.split()[0].lower())


def sentence_problems(lines, average=AVERAGE, longest=LONGEST):
    """lines: [(id, text)]. Sentences too long, too short, clipped or echoing each other"""
    p, S = [], [(k, s) for k, t in lines for s in sentences(t)]; n = [len(s.split()) for _, s in S]
    for (k, s), c in zip(S, n):
        if c > longest: p.append(f'line "{k}": a sentence of {c} words, {longest} at most: say it as two')
        m = ECHO.search(s)
        if m: p.append(f'line "{k}": "{m[1]}" is an echo: nobody talks like that, say it as one full sentence')
    for a, b, c in zip(S, S[1:], S[2:]):
        if first(a[1]) == first(b[1]) == first(c[1]) and max(len(x[1].split()) for x in (a, b, c)) <= 6:
            p.append(f'line "{c[0]}": "{a[1]} {b[1]} {c[1]}" is an echo, three short sentences that start the same: join them up'); break
    short = [(k, s) for (k, s), c in zip(S, n) if c < 4]
    if len(short) > 1: p.append(f'{len(short)} sentences under 4 words, one at most: ' + ', '.join(f'"{s}" (line "{k}")' for k, s in short))
    for (a, b), (c, d) in zip(zip(S, n), list(zip(S, n))[1:]):
        if b <= 4 and d <= 4: p.append(f'line "{c[0]}": "{a[1]} {c[1]}": two very short sentences in a row sound clipped, join them up')
    mean = sum(n) / max(1, len(n))
    if n and not average[0] <= mean <= average[1]: p.append(f'the average sentence has {mean:.1f} words, {average[0]} to {average[1]} sounds natural')
    return p


# ── the script ──
# never said and never shown (Armaan's rules for anything Memora posts; most of the audience is young)
NEVER = [(r"\b(?:only|just)\s+[\w-]+\s+(?:spots?|hours?|days?)\s+left\b|\b(?:only|just)\s+\d+\s+left\b|\blimited time\b|\bact now\b|\bhurry\b|\btoday only\b|\bbefore it'?s too late\b", 'no pressure'),
         (r'\b\d[\d,.]*\s*[km]?\+?\s+(?:users|students|learners)\b|\b(?:thousands|millions|hundreds) of (?:users|students|learners|people)\b', 'how many people use something is never said')]
ADDRESS = r'\b(?:the[\s-]*)?memora\s*(?:\.|\bdot\b)\s*com\b|\bwww\b'


def never_problems(text, who): return [f'{who} says "{m.group(0)}": {why}' for rule, why in NEVER for m in re.finditer(rule, text, re.I)]


def unknown_numbers(text, data, who):
    """the numbers a text says that compute.py never worked out"""
    pool, vals = numbers_in('\n'.join(_flat(data))), spoken_numbers(text)
    return [f'{who} says {_fmt(v)}, which compute.py never worked out (data.json)' for v in sorted(vals) if not (_has(v, pool) or (v < 1 and v * 100 in vals and _has(v * 100, pool)) or (v / 100 in vals and _has(v / 100, pool)))]


def cast_problems(plan, L, free=False, sheet=True):
    """who the people of a story are, and which of them speaks. L: (line, its plain text). free: nobody has to be against anybody, and nobody
    has to speak. sheet False: a name is enough"""
    p, cast, shots = [], plan.get('cast'), {s.get('id') for s in plan.get('shots') or [] if isinstance(s, dict)}; few = lambda x: not isinstance(x, str) or len(x.split()) < 3; said = ' '.join(t for _, t in L).lower()
    if not sheet:
        if not isinstance(cast, dict): return ['plan.cast is missing: say who speaks, {"<what the script calls them>": {}}']
    elif not isinstance(cast, dict) or not isinstance(cast.get(HERO), dict): return [f'plan.cast is missing: say who they are before they speak. "{HERO}" is the main character, the same in every story ({{"wants": "..."}})']
    if sheet and few(cast[HERO].get('wants')): p.append(f'cast.{HERO}: "wants" says in 3 words or more what the main character is after in this story')
    others = {k: v if isinstance(v, dict) else {} for k, v in cast.items() if k != HERO}
    if not others and not free: p.append('cast: there has to be somebody against the main character: {"<what the script calls them>": {"wants", "flaw", "habit", "seen", "keeps"}}')
    for k, v in others.items() if sheet else ():
        p += [f'cast.{k}: "{x}" says it in 3 words or more' for x in SHEET if few(v.get(x))]; seen = v.get('seen') if isinstance(v.get('seen'), list) else []
        if not re.search(rf'\b{re.escape(k.lower())}\b', said): p.append(f'cast.{k}: the script never says "{k}": name people by what the voice calls them ("champion")')
        if len(set(seen)) < SEEN: p.append(f'cast.{k}: "seen" names the {SEEN} shots or more in which the habit shows')
        p += [f'cast.{k}: "seen" names "{x}", which is no shot' for x in seen if x not in shots]
    speak = set()
    for l, t in L:
        who = f'line "{l.get("id")}"'; w = l.get('says')
        if not SPEECH.search(t): p += [f'{who}: "says" is "{w}", but nobody speaks in it'] if w else []; continue
        if w not in cast: p.append(f'{who}: "says" has to name who speaks, one of plan.cast ({", ".join(cast)})' + (f', not "{w}"' if w else ''))
        speak.add(w)
        if m := next((m for q in SPEECH.findall(t.replace('’', "'")) if (m := ANYBODY.search(q))), None): p.append(f'{who}: "{m[0]}" is what anybody would shout: let them say what only they would, out of what they want or their flaw')
    if free: return p
    if HERO not in speak: p.append(f'the main character ("{HERO}") speaks in one line at least: short, calm, and a little funny')
    if others and not speak & set(others): p.append(f'somebody against the main character ({", ".join(others)}) speaks in one line at least')
    return p


def term_problems(plan, ids, T):
    """long words that nobody explains"""
    p, pos = [], {k: i for i, k in enumerate(ids)}
    terms = {k.lower(): v for k, v in (plan.get('terms') or {}).items()}; seen = {}
    for i, t in enumerate(T):
        for w in long_words(t): seen.setdefault(w, i)
    for w, i in seen.items():
        if w not in terms: p.append(f'line "{ids[i]}": "{w}" is a long word: use an everyday one, or explain it and add it to plan.terms ({{"{w}": "<the line that explains it>"}})')
    for w, k in terms.items():
        at = next((i for i, t in enumerate(T) if re.search(rf'(?<!\w){re.escape(w)}', t.lower())), None)
        if at is None: p.append(f'terms: the script never says "{w}"')
        elif k not in pos: p.append(f'terms: "{w}" is explained in "{k}", which is not a line. Lines: {", ".join(ids)}')
        elif pos[k] not in (at, at + 1): p.append(f'terms: "{w}" comes up in line "{ids[at]}", so explain it there or right after, not in "{k}"')
    return p


def script_problems(plan, data):
    if plan.get('kind') in NEW:
        import two_kinds; return two_kinds.problems(plan, data)
    p, raw = [], [l for l in (plan.get('vo') or {}).get('lines') or [] if isinstance(l, dict)]
    ids = [l.get('id') for l in raw]; T = [plain(l.get('text', '')) for l in raw]; kind = plan.get('kind'); pos = {k: i for i, k in enumerate(ids)}
    for i, k in enumerate(ids):
        if not (isinstance(k, str) and re.fullmatch(r'[a-z][a-z0-9_-]*', k)): p.append(f'vo.lines[{i}]: an "id" in lower case is required: shots, sounds and terms hang on it')
    if len(pos) < len(ids): p.append('two lines have the same id')
    if p or not T: return p or ['vo.lines: the script is missing']
    music = kind == 'music'; story = plan.get('shape') == STORY and kind == 'line'; count, size, claim = (STORY_LINES, STORY_WORDS, STORY_CLAIM) if story else (MUSIC_LINES if music else LINES, WORDS, CLAIM)
    if not count[0] <= len(T) <= count[1]: p.append(f'{len(T)} lines, {count[0]} to {count[1]} fit the time')
    n = sum(len(t.split()) for t in T)
    if music:
        for k, t in list(zip(ids, T))[:-1]:
            c = len(t.split())
            if not MUSIC_WORDS[0] <= c <= MUSIC_WORDS[1]: p.append(f'line "{k}": {c} words, {MUSIC_WORDS[0]} to {MUSIC_WORDS[1]} can be read while the picture moves')
            if m := ECHO.search(t): p.append(f'line "{k}": "{m[1]}" is an echo: nobody talks like that, say it as one full sentence')
    elif n < size[0]: p.append(f'{n} words, at least {size[0]}: the reel would be too short')
    if not music and n > size[1]: p.append(f'{n} words, at most {size[1]}: the reel would be too long')
    if not music and (paid := len(' '.join(T))) > CHARS: p.append(f'{paid} characters, {CHARS} at most: the voice is paid by the character, so take shorter words or fewer of them')
    told = list(zip(ids, T))[:-1]
    if story:                                    # people shout in short sentences; whoever tells the story doesn't
        spoken = [(k, t) for k, t in told if SPEECH.search(t)]; told = [x for x in told if x not in spoken]
        for k, t in spoken: p += [f'line "{k}": a sentence of {len(s.split())} words, {LONGEST} at most: say it as two' for s in sentences(t) if len(s.split()) > LONGEST]
        if len(spoken) < SPEAKS: p.append(f'shape story: people speak in {len(spoken)} line(s), at least {SPEAKS}: let them say it themselves, in "quotes"')
        if not any(k in ids[:SOON] for k, _ in spoken): p.append(f'shape story: the first words somebody says come in the first {SOON} lines, in "quotes": that is where the fight starts')
        p += cast_problems(plan, list(zip(raw, T)))
    if not music: p += sentence_problems(told, STORY_AVERAGE if story else AVERAGE)
    # the claim and its answer
    if '?' in T[0]: p.append('line 1 is a claim said over the first picture, never a question')
    if len(T[0].split()) > claim: p.append(f'line 1 has {len(T[0].split())} words, {claim} at most: it is read and heard in the first seconds')
    pay = pos.get(plan.get('payoff'))
    if pay is None: p.append(f'payoff "{plan.get("payoff")}" is not a line: name the line that gives the answer. Lines: {", ".join(ids)}')
    elif pay < len(T) // 2 or pay == len(T) - 1: p.append(f'payoff "{ids[pay]}": the answer belongs in the second half, before the last line')
    elif not content_words(T[pay]) & content_words(T[0]): p.append(f'payoff "{ids[pay]}": it has to call back to line 1 (share a key word): the claim, now explained')
    if story and pay is not None and pay >= len(T) - 2: p.append(f'shape story: after the answer (line "{ids[pay]}") comes one more line before the last: the punchline, what became of the people')
    p += term_problems(plan, ids, T)
    # Memora, once
    app = plan.get('app') or {}; over = {app.get('on')} if kind == 'app' else set(); starts = lambda t: t.replace('’', "'").startswith(YOU + ' '); you = [i for i, t in enumerate(T) if starts(t)]
    if kind not in KINDS: p.append(f'kind must be one of {", ".join(KINDS)}')
    if kind == 'line':
        if len(you) != 1: p.append(f'a line reel has one line that starts exactly "{YOU} ..." (now {len(you)})')
        elif len(T[you[0]][len(YOU):].split()) < FACT: p.append(f'line "{ids[you[0]]}": say at least {FACT} words after "{YOU}": a real piece of the answer')
        if you and you[0] == 0: p.append('line 1 is the claim: the Memora line comes later')
    if kind == 'app':
        if you: p.append(f'line "{ids[you[0]]}": "{YOU} ..." belongs to the line reels; here a line says what the app makes')
        if app.get('on') in pos:
            k = app['on']; t = T[pos[k]]; who = f'line "{k}" (over the app window)'; made = [m for r in ([MADE[app['feature']]] if app.get('feature') in MADE else MADE.values()) for m in re.finditer(r, t.lower())]
            if 'Memora' not in t: p.append(f'{who} has to name Memora: say what it makes ("If you ask Memora why, it builds you a whole course.")')
            if len(re.findall(r'[.!?](?=\s|$)', t)) > 1: p.append(f'{who} is one sentence, and the voice says nothing more about the app')
            if len(t.split()) > TOLD: p.append(f'{who} has {len(t.split())} words, {TOLD} at most')
            if not made: p.append(f'{who} has to say what it makes: {"a course, a quiz or flashcards" if app.get("feature") not in MADE else app["feature"]}')
            elif len(t[made[-1].end():].split()) > AFTER: p.append(f'{who} ends with what gets made: "{t[made[-1].start():]}" goes on after it')
            for i, x in enumerate(T):
                if ids[i] != k and any(re.search(r, x.lower()) for r in (*MADE.values(), r'\blessons?\b')): p.append(f'line "{ids[i]}" is about what the app made: after "{k}" the voice goes back to the topic')
    for i, t in enumerate(T):
        if 'memora' in t.lower() and ids[i] not in over and not (kind == 'line' and i in you): p.append(f'line "{ids[i]}" names Memora: {"in a music reel only the end card does" if music else "only the line over the app window does" if kind == "app" else "only the one line does"}')
        if END.rstrip('.').lower() in t.lower() and i < len(T) - 1: p.append(f'line "{ids[i]}": "{END}" comes only at the end')
        p += never_problems(t, f'line "{ids[i]}"')
        if re.search(ADDRESS, t, re.I): p.append(f'line "{ids[i]}" reads out the address: it is on the screen the whole time, the voice never says it')
    if T[-1] != END: p.append(f'the last line is always "{END}"')
    # numbers
    for k, t in zip(ids, T): p += unknown_numbers(t, data, f'line "{k}"')
    # the story shape
    shape = plan.get('shape')
    if music: return p + (['shape: a music reel has none (null)'] if shape else [])
    if shape == STORY and not story: p.append('shape story: a reel with people is of kind "line"')
    elif shape not in (*SHAPES, STORY): p.append(f'shape must be one of {", ".join(SHAPES)} (today\'s assignment names it)')
    if shape == 'puzzle' and not any('?' in t for t in T[1:4]): p.append('shape puzzle: line 2, 3 or 4 asks the question the pictures then answer (it ends with "?")')
    if shape == 'wrong-guess' and not (plan.get('guess') in pos and 0 < pos[plan['guess']] < len(T) / 2): p.append('shape wrong-guess: plan.guess names the line in the first half that says what most people would guess')
    return p
