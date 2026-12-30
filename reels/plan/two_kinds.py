"""two_kinds.py: what the script of a story reel and of an education reel must hold (KIT.md "The script").

There is no template: nothing here asks for a bet, a rival, a twist or an order of events. What is checked is that the reel really
explains something, that it doesn't give its answer away at the start, that everything said is plain and true, and that the bot
thought about it first (thinking.md).

  problems(plan, data)              the script
  thinking_problems(text, plan)     thinking.md
"""
import re
from script_rules import END, NEVER, ADDRESS, YOU, SPEECH, HERO, cast_problems, never_problems, plain, sentence_problems, term_problems, unknown_numbers
from voice_lint import sentences

# lines · words · characters as they are sent to the voice, its [directions] included · seconds · pictures · words one picture may stay for ·
# sounds · words the explaining lines hold together. Both kinds together: 1,780 characters a day, 29,800 credits in a month of 31 days
RULES = {'story': dict(lines=(10, 28), words=(185, 255), chars=1300, seconds=(55, 80), shots=(22, 50), stay=13, sounds=12, explain=40),
         'education': dict(lines=(5, 14), words=(55, 96), chars=480, seconds=(20, 38), shots=(8, 22), stay=14, sounds=4, explain=35)}
FIRST, LONGEST, AVERAGE, EXPLAIN, ANSWER = {'story': 24, 'education': 12}, 24, (5, 14), 3, (6, 40)       # words in line 1, at most (in an education reel it is the title over the first picture) · in the longest sentence · in a sentence · lines that explain, at least · words in the answer
TOLD, GOES_BACK = (6, 40), 20                      # words · words the last picture may stay for, because it runs back into the first one
DIRECTIONS, DIFFERENT, NOTE = 4, .5, 35                      # ways to tell it that were looked at · how alike two of them may be · words that say what one of them is
PARTS = ('What is true', 'Directions', 'The one I took', 'Draft 1', 'Draft 2', 'What I changed', 'Heard once')
stem = lambda w: w[:5] if len(w) > 5 else w.rstrip('s') if len(w) > 3 else w            # "cancels" and "cancel", "cones" and "cone" are the same word
stems = lambda t: [stem(w) for w in re.findall(r"[^\W_]+", plain(t).lower())]


def says(text, words):
    """does the text say these words, in this order, in any form?"""
    T, W = stems(text), stems(words); return bool(W) and any(T[i:i + len(W)] == W for i in range(len(T)))


def sent(plan):
    """the script as the voice is paid for it: with its directions, without the stars"""
    return ' '.join(l.get('text', '').replace('*', '').strip() for l in plan['vo']['lines'])


def problems(plan, data):
    kind = plan.get('kind'); N = RULES[kind]; p, raw = [], [l for l in (plan.get('vo') or {}).get('lines') or [] if isinstance(l, dict)]
    ids = [l.get('id') for l in raw]; T = [plain(l.get('text', '')) for l in raw]; L = list(zip(ids, T))
    for i, k in enumerate(ids):
        if not (isinstance(k, str) and re.fullmatch(r'[a-z][a-z0-9_-]*', k)): p.append(f'vo.lines[{i}]: an "id" in lower case is required: shots, sounds and terms hang on it')
    if len(set(ids)) < len(ids): p.append('two lines have the same id')
    if p or not T: return p or ['vo.lines: the script is missing']
    n = sum(len(t.split()) for t in T); paid = len(sent(plan))
    if not N['lines'][0] <= len(T) <= N['lines'][1]: p.append(f'{len(T)} lines, {N["lines"][0]} to {N["lines"][1]} in {a_an(kind)} reel')
    if n < N['words'][0]: p.append(f'{n} words, at least {N["words"][0]}: the reel would be too short')
    if n > N['words'][1]: p.append(f'{n} words, at most {N["words"][1]}: the reel would be too long')
    if paid > N['chars']: p.append(f'{paid} characters with the [directions], {N["chars"]} at most: the voice is paid by the character. A direction holds until the next one, so leave out those that repeat')
    if len(T[0].split()) > FIRST[kind]: p.append(f'line 1 has {len(T[0].split())} words, {FIRST[kind]} at most: ' + ('it is heard in the first seconds' if kind == 'story' else 'it is the title over the first picture'))
    spoken = [(k, t) for k, t in L if SPEECH.search(t)]
    for k, t in spoken: p += [f'line "{k}": a sentence of {len(s.split())} words, {LONGEST} at most: say it as two' for s in sentences(t) if len(s.split()) > LONGEST]
    p += sentence_problems([x for x in L if x not in spoken], AVERAGE, LONGEST)
    # the explanation
    e = plan.get('explain') if isinstance(plan.get('explain'), dict) else {}; q, a = str(e.get('question') or '').strip(), str(e.get('answer') or '').strip(); own = e.get('lines') if isinstance(e.get('lines'), list) else []; secret = e.get('secret') if isinstance(e.get('secret'), list) else []
    if not e: p.append('explain is missing: {"question", "answer", "lines": [the lines that explain it], "secret": [the key words of the answer]}')
    else:
        if not q.endswith('?'): p.append('explain.question: the question this reel answers, with its question mark')
        if not ANSWER[0] <= len(a.split()) <= ANSWER[1]: p.append(f'explain.answer: the whole answer in {ANSWER[0]} to {ANSWER[1]} words, as you would tell a friend')
        p += [f'explain.lines: there is no line "{k}". Lines: {", ".join(ids)}' for k in own if k not in ids]; own = [k for k in ids if k in own]; much = sum(len(t.split()) for k, t in L if k in own)
        if len(own) < EXPLAIN or much < N['explain']: p.append(f'explain.lines: {len(own)} lines with {much} words explain it, at least {EXPLAIN} lines and {N["explain"]} words in {a_an(kind)} reel: somebody who never heard of it has to be able to tell it on')
        if not secret or not all(isinstance(w, str) and stems(w) for w in secret): p.append('explain.secret: the one to four key words that give the answer away')
        for w in secret if all(isinstance(w, str) for w in secret) else []:
            if not any(says(t, w) for k, t in L if k in own): p.append(f'explain.secret: no explaining line says "{w}"')
            if says(T[0], w): p.append(f'line 1 says "{w}" and gives the answer away: let them wonder first')
            if says(plan.get('hook') or '', w): p.append(f'hook: the cover says "{w}" and gives the answer away')
    pay = plan.get('payoff')
    if pay not in ids: p.append(f'payoff "{pay}" is not a line: name the line in which the answer lands. Lines: {", ".join(ids)}')
    elif pay == ids[0]: p.append('payoff: the answer cannot land in line 1')
    if not TOLD[0] <= len(str(plan.get('told') or '').split()) <= TOLD[1]: p.append(f'told: say in a sentence of {TOLD[0]} to {TOLD[1]} words how this reel is told (who tells it, what happens in which order, how it ends): the next ones have to be told another way')
    elif '|' in plan['told']: p.append('told: without the sign |')
    # the people
    if kind == 'story': p += cast_problems(plan, list(zip(raw, T)), free=True, sheet=True)
    elif spoken or plan.get('cast'): p.append('an education reel has no people: no cast, and nobody speaks but the voice. Things, blocks and equations show it (KIT.md "The look of an education reel")')
    p += term_problems(plan, ids, T)
    # what the voice never says
    for k, t in L:
        who = f'line "{k}"'; low = t.lower().replace('’', "'")
        if YOU.lower() in low or END.rstrip('.').lower() in low or re.search(r'\bsign(?:ing)? up\b|\blink in\b|\bfollow (?:us|me|for)\b|\bsubscribe\b', low): p.append(f'{who}: no line sells anything: the link is in the description')
        elif 'memora' in low: p.append(f'{who} names Memora: the voice never does, the name stands on something in the picture ("sign")')
        p += never_problems(t, who) + unknown_numbers(t, data, who)
        if re.search(ADDRESS, t, re.I): p.append(f'{who} reads out the address')
    return p


a_an = lambda k: ('an ' if k[0] in 'aeiou' else 'a ') + k


# ── thinking.md ──
def parts(text):
    """{heading: what stands under it}"""
    out = {}; bits = re.split(r'(?m)^##[ \t]+(.+?)[ \t]*$', text)
    for h, body in zip(bits[1::2], bits[2::2]): out[h.strip().lower()] = body.strip()
    return out


def alike(a, b):
    A, B = ({w for w in stems(re.sub(r'[*#\[\]]', ' ', x)) if len(w) > 3} for x in (a, b)); return len(A & B) / len(A | B) if A and B else 0.


def thinking_problems(text, plan):
    if not (text or '').strip(): return ['thinking.md is missing: think first (KIT.md "Thinking"). Its parts: ' + ', '.join(f'"## {x}"' for x in PARTS)]
    P, p = parts(text), []; size = lambda t: len(re.findall(r"[^\W_][\w'’-]*", t)); script = ' '.join(plain(l.get('text', '')) for l in (plan.get('vo') or {}).get('lines') or [])
    if gone := [x for x in PARTS if not P.get(x.lower())]: return [f'thinking.md: "## {x}" is missing or empty' for x in gone]
    ways = [(b.split('\n', 1)[0].strip(), b.split('\n', 1)[1] if '\n' in b else '') for b in re.split(r'(?m)^###[ \t]+', P['directions'])[1:]]
    if len(ways) < DIRECTIONS: p.append(f'thinking.md: {len(ways)} directions ("### name" each), at least {DIRECTIONS}: the first idea is the one everybody has')
    p += [f'thinking.md: direction "{h[:40]}" says too little, {size(b)} words, at least {NOTE}: what we see first, what happens, where the explanation is, how it ends' for h, b in ways if size(b) < NOTE]
    p += [f'thinking.md: the directions "{ways[i][0][:40]}" and "{ways[j][0][:40]}" are the same idea twice' for i in range(len(ways)) for j in range(i) if alike(ways[i][1], ways[j][1]) >= DIFFERENT]
    for h, least in (('What is true', 60), ('The one I took', 40), ('What I changed', 40), ('Heard once', 20)):
        if size(P[h.lower()]) < least: p.append(f'thinking.md: "## {h}" has {size(P[h.lower()])} words, at least {least}')
    a, b = P['draft 1'], P['draft 2']; whole = .7 * RULES[plan['kind']]['words'][0]
    p += [f'thinking.md: "## Draft {i}" is no whole script ({size(d)} words)' for i, d in ((1, a), (2, b)) if size(d) < whole]
    if alike(a, b) > .8: p.append('thinking.md: draft 2 is draft 1 again: write it anew, from another first picture')
    if alike(a, script) > .9: p.append('thinking.md: the script is draft 1 as it was: nothing got better')
    secret = [w for w in (plan.get('explain') or {}).get('secret') or [] if isinstance(w, str)]
    if secret and not any(says(P['heard once'], w) for w in secret): p.append(f'thinking.md: whoever heard it once never says {" or ".join(map(repr, secret))}: the explanation did not arrive. Rewrite it, and let somebody else hear it')
    return p
