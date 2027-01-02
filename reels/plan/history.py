#!/usr/bin/env python3
"""
What the bot has made, so nothing repeats: today's reels, and a plan or a caption against everything made before
(REELS-RUNBOOK.md stage 3, stage 5 through "plan.sh validate", and "After review").

This never talks to the database itself. The routine runs the three SELECTs the runbook gives, saves each result (the plain JSON
rows, or the connector's whole output as it came) and passes the files in:

  assign        today's reels (deterministic; use its answer as given)
                  history.py assign --reels reels.json --teaching teaching.json --drafts drafts.json --topics topics.json --date 2027-01-10
  check-plan    a plan against its assignment and every earlier reel; exit 1 if it strays or repeats
                  history.py check-plan <plan_dir> <assignment.json>
  check-caption a caption against the recent ones; prints flags (exit 0), rewrite if flagged
                  history.py check-caption <caption.txt> <assignment.json>

Rules:
  - A day is one story reel and one education reel ("daily_reels" in config.json; Armaan, 30 December 2026), in that order, and out in
    that order. For each there are three topics to choose from, of different subjects: the best script wins, the others stay on the
    list. A story takes the topics marked "people" first, an education reel only those with a question ("ask").
  - A plan also fails if it is told like a reel of the last 30 days ("told").
  - Numbers from 1, or, on a second run the same day, from the next one after everything that day already has; at most 9 a day.
  - Without "daily_reels" (or with --kinds ""), the mix before that: the days take turns, two reels with people and one app reel, the next day two app reels and one with people (Armaan, 29 December
    2026; "daily_voiced_reels" in config.json, and the date decides), and two with only music every day. They are made in turn and go
    out by kind: first the one with more reels that day, then the other, then those without a voice. A reel with people is a line reel of the shape "story", and it takes the topics marked "people"
    first: those where somebody could bet, argue or fail. An app reel shows the app at work on its topic; a line reel says one "If
    you used Memora, you'd know". Music reels take the topics a line reel would take, and have no story shape.
  - Topics: those marked "reel" in topics.json. Never one either bot posted in the last 90 days (the learning bot, retired in
    December 2026, counts), never one sent in the last 14 days, whatever the verdict; the same goes for a topic's "twins", which
    teach the same thing. Unused ones first, then the longest ago. An app reel prefers the school topics ("prefer": "app"), a line
    reel the others. Never one subject twice in a row; levels alternate; a topic that only has a flat drawing ("visual": "2d") waits.
  - Topics from popular videos ("research": the day memora-improvement-bot added it) are the next ones made (Armaan, 25 December
    2026): they take every reel until each has been used once, the newest batch first, whatever their subject.
  - Shapes, music and what the app makes take turns, the longest ago first. steering.json (written weekly by
    memora-improvement-bot) holds a weight for each, 1 = neutral, clamped to 0.5–2: days since last used × weight decides.
  - feedback.md (same bot, 20 lines at most) comes along as "feedback": read it before writing.
  - A plan fails if its hook is an earlier reel's, or if its script shares too many words with one. Posted reels count for a year,
    the others for 30 days.
"""
import argparse, glob, datetime as dt, itertools, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from script_rules import EDUCATION, FEATURES, HERO, NEW, SHAPES, SPEECH, STORY
TRACKS = list(json.load(open(os.path.join(HERE, '..', 'sound', 'tracks', 'tracks.json'))))
CONFIG = json.load(open(os.path.join(HERE, '..', 'config.json')))
STEERING, FEEDBACK = os.path.join(HERE, '..', 'steering.json'), os.path.join(HERE, '..', 'feedback.md')
SUBJECTS = ('Math', 'Physics', 'Chemistry')
POSTED_DAYS, SENT_DAYS = 90, 14                          # a topic again
YEAR, MONTH = 365, 30                                    # a hook or a script again
AGAINST = ('know-it-all', 'one-off')              # who stands against the main character of a story: the rival who is always too sure (somebody else each time), or a character of a kind of their own
SAME_SCRIPT, SAME_HOOK, SAME_CAPTION = .6, .7, .6
W_MIN, W_MAX = .5, 2.
RECENT = 24
CHOICES = 3                                              # topics a reel may choose from
SAME_WAY = .5                                            # how alike two ways of telling may be
TOLD_RE = re.compile(r'\btold: (.+?) \| ')              # and how a story or an education reel is told
SHAPE_RE = re.compile(r'^\[([a-z-]+)\]')                 # reel_sql.py writes "[shape] …" as format_summary
STOP = set("a an the and or but of to in on at for with from by is are was be it its this that these those you your i my we our just so then than as into up out about how what why when it's".split())


def day(s):
    try: return dt.date.fromisoformat(str(s)[:10])
    except ValueError: return None


def day_in_india(s):
    """the date in India of a moment the database gives in UTC"""
    m = re.match(r'(\d{4}-\d\d-\d\d)[T ](\d\d):(\d\d)', str(s))
    return (dt.datetime.fromisoformat(f'{m[1]}T{m[2]}:{m[3]}') + dt.timedelta(hours=5, minutes=30)).date() if m else day(s)


LAST_NO = 9                                              # outreach_reels takes 1 to 9
norm = lambda t: re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', ' ', (t or '').replace('*', '').lower())).strip()
words = lambda t: {w for w in norm(t).split() if w not in STOP and len(w) > 1}


def alike(a, b):
    A, B = words(a), words(b); return len(A & B) / len(A | B) if A and B else 0.


def load(p):
    """the rows of a saved query: a plain JSON array, or the connector's output with the array between its two tags"""
    if not p: return []
    s = open(p, encoding='utf-8').read().strip()
    if not s: return []
    try: d = json.loads(s)
    except ValueError: d = s
    if isinstance(d, list) and d and all(isinstance(r, dict) and r.get('type') == 'text' and 'text' in r for r in d):       # a long result, saved as the pieces of a message
        d = ''.join(r['text'] for r in d)
        try: d = json.loads(d)
        except ValueError: pass
    if isinstance(d, dict): d = d.get('result', d.get('rows', d))
    if isinstance(d, str):
        m = re.search(r'<untrusted-data-[\w-]+>\s*(\[.*\])\s*</untrusted-data-', d, re.S)
        try: d = json.loads(m[1]) if m else None
        except ValueError: d = None
    if not isinstance(d, list) or not all(isinstance(r, (dict, str)) for r in d): sys.exit(f'{p} holds no rows of a query: run the SELECT again and save its whole output')
    return d


def weights(dim, names, path):
    """{name: weight} for one part of steering.json; what is missing or odd is 1"""
    try: raw = (json.load(open(path)).get('weights') or {}).get(dim) or {}
    except (OSError, ValueError, AttributeError): raw = {}
    out = {}
    for n in names:
        try: w = float(raw.get(n, 1))
        except (TypeError, ValueError): w = 1.
        out[n] = min(W_MAX, max(W_MIN, w)) if w == w else 1.
    return out


def turns(names, used, today, w):
    """names, the most overdue first: days since last used × weight; never used comes first of all, ties in the order of the list"""
    last = {n: max((d for x, d in used if x == n and d), default=None) for n in names}
    return sorted(names, key=lambda n: (last[n] is not None, 0 if last[n] is None else -(today - last[n]).days * w[n], names.index(n)))


def feedback_lines():
    try: return [l.rstrip() for l in open(FEEDBACK, encoding='utf-8') if l.strip() and not l.lstrip().startswith('#')]
    except OSError: return []


# ── assign ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def assign(a):
    today = dt.date.fromisoformat(a.date); reels, teaching, drafts = load(a.reels), load(a.teaching), load(a.drafts)
    every = [{**r, 'bot': 'outreach'} for r in reels] + [{**r, 'bot': 'learning'} for r in teaching]
    topics = [t for t in json.load(open(a.topics))['topics'] if t.get('reel') is True and t.get('subject') in SUBJECTS]
    twins = lambda t: {t['slug'], *(t.get('twins') or [])}
    posted, sent = {}, {}
    def bump(m, k, d):
        if k and d and (k not in m or d > m[k]): m[k] = d
    for r in every:
        d = day(r.get('run_date')); bump(sent, r.get('topic'), d)
        if r.get('status') == 'approved': bump(posted, r.get('topic'), d)
    for r in drafts: bump(posted, r.get('topic'), day(r.get('created_at')))
    last = lambda m, t: max((m[x] for x in twins(t) if x in m), default=None)
    def free(t):
        p, s = last(posted, t), last(sent, t); return not (p and (today - p).days < POSTED_DAYS) and not (s and (today - s).days < SENT_DAYS)
    used = lambda t: max((d for d in (last(posted, t), last(sent, t)) if d), default=None)
    def up_next(t):                                      # added from popular videos, and not used since
        r = day(t['research']) if isinstance(t.get('research'), str) else None; u = used(t); return r if r and not (u and u >= r) else None
    pool, place = [t for t in topics if free(t)], {t['slug']: i for i, t in enumerate(topics)}
    k = today.toordinal() % len(SUBJECTS); turn = SUBJECTS[k:] + SUBJECTS[:k]          # another subject leads each day

    where = {dim: weights(dim, names, a.steering) for dim, names in (('feature', FEATURES), ('shape', SHAPES), ('track', TRACKS))}
    feature_of = lambda r: 'course' if r.get('reel_type') == 'agent' else r.get('reel_type')        # its name until December 2026
    shape_of = lambda r: r.get('shape') or (m[1] if (m := SHAPE_RE.match(r.get('format_summary') or '')) else None)
    line_up = lambda dim, names, of: turns(list(names), [(of(r), day(r.get('run_date'))) for r in every], today, where[dim])
    features, shapes, tracks = line_up('feature', FEATURES, feature_of), line_up('shape', SHAPES, shape_of), line_up('track', TRACKS, lambda r: r.get('track'))
    newest = max(every, key=lambda r: (str(r.get('run_date') or ''), str(r.get('created_at') or '')), default={}); level = 'younger' if newest.get('topic_level') == 'upper' else 'upper'

    # a number is used once a day: a second run counts on from what the day already has, and makes only what there are numbers for
    first = max([int(r.get('reel_no') or 0) for r in reels if day(r.get('run_date')) == today] + [sum(day_in_india(r.get('created_at')) == today for r in drafts)])
    out, problems, done, before = [], [], [], None; kinds = [k for k in a.kinds.split(',') if k]
    if set(kinds) - set(NEW): sys.exit(f'--kinds takes {", ".join(NEW)}')
    if a.kinds: return finish(a, *two(a, today, first, pool, tracks, up_next, used, twins, turn, place, level), every, drafts, where, shape_of)
    mix = CONFIG['daily_voiced_reels'][today.toordinal() % len(CONFIG['daily_voiced_reels'])]
    people = [STORY] * (mix['people'] if a.people is None else a.people); ours = ['app'] * mix['app'] if a.n is None else [('line', 'app')[i % 2] for i in range(a.n)]
    people_lead = len(people) >= len(ours); room = max(0, LAST_NO - first)
    today_s = [k for pair in itertools.zip_longest(*((people, ours) if people_lead else (ours, people))) for k in pair if k] + ['music'] * a.music      # those with a voice first: what is dropped when the numbers run out is music
    if not room: problems.append(f'{a.date} already has {first} posts, and a day has numbers for at most {LAST_NO}: no more reels today')
    turned = len(people) == 1 and today.toordinal() // 2 % 2                 # who is against the main character: the know-it-all and somebody of their own kind take turns, over the days with one story too
    count = lambda *k: sum(x in k for x in today_s[:i - 1])                  # how many of a kind come before this one
    for i, what in enumerate(today_s[:room], 1):
        story = what == STORY; kind = 'line' if story else what; want = 'app' if kind == 'app' else 'line'; own = kind != 'music' and not story
        r = {'reel_no': first + i, 'kind': kind, 'feature': features[count('app') % len(features)] if kind == 'app' else None, 'slug_prefix': f'r{first + i}-', 'topic': None,
             'shape': STORY if story else shapes[count('line', 'app') % len(shapes)] if own else None, 'shape_alt': shapes[-1] if own else None, 'against': AGAINST[(count(STORY) + turned) % 2] if story else None, 'track': tracks[(i - 1) % len(tracks)]}
        def key(t):
            new, u = up_next(t), used(t); same = t['subject'] == before
            return (not new, -new.toordinal() if new else 0, same, u.toordinal() if u else 0, story and not t.get('people'), t.get('prefer', want) != want and not story, not story and bool(t.get('people')), done.count(t['subject']), turn.index(t['subject']),
                    t.get('level') not in (level, 'both'), t.get('visual') == '2d', place[t['slug']])
        t = min(pool, key=key, default=None)
        if t is None: problems.append(f'reel {first + i} ({"people" if story else kind}): no topic left in topics.json that was not used lately')
        else:
            new = up_next(t); r['topic'] = {x: t[x] for x in ('slug', 'subject', 'topic', 'level', 'claim', 'notes', 'seen') if t.get(x)} | ({'research': new.isoformat()} if new else {})
            pool = [x for x in pool if not twins(x) & twins(t)]; before = t['subject']; done.append(before)
            if t.get('level') == 'both' or t.get('level') == level: level = 'younger' if level == 'upper' else 'upper'
        out.append(r)

    order = [r['reel_no'] for r in sorted(out, key=lambda r: 2 if r['kind'] == 'music' else (r['shape'] == STORY) != people_lead)]      # the kind with more reels today, the other, no voice
    return finish(a, out, problems, order, every, drafts, where, shape_of)


told_of = lambda r: m[1].strip() if (m := TOLD_RE.search(r.get('format_summary') or '')) else None


def two(a, today, first, pool, tracks, up_next, used, twins, turn, place, level):
    """a story and an education reel, each with three topics to choose from → (reels, problems, post order)"""
    out, problems, room = [], [], max(0, LAST_NO - first); kinds = a.kinds.split(','); songs = tracks[:len(kinds)]; swap = today.toordinal() // len(kinds)      # they change places every other day: with four songs and two reels a day, a kind would only ever have the same two
    shown = {x['topic']['slug'] for f in glob.glob(os.path.join(HERE, '..', 'examples', '*', 'plan.json')) for x in [json.load(open(f))] if x['kind'] in NEW}; pool = [t for t in pool if t['slug'] not in shown]      # the worked examples: read before every reel, so nobody makes them again
    if not room: problems.append(f'{a.date} already has {first} posts, and a day has numbers for at most {LAST_NO}: no more reels today')
    for i, kind in enumerate(kinds[:room], 1):
        mark = 'people' if kind == STORY else 'ask'; mine = [t for t in pool if kind == STORY or t.get('ask')]; choices = []; shift = turn[i - 1:] + turn[:i - 1]
        while mine and len(choices) < CHOICES:
            seen = [t['subject'] for t in choices]
            # a question nobody would fight over is left to the education reel; then the newest from popular videos, for the education reel what can be built out of blocks, shapes and equations, and what people wonder about before what only a lesson asks, other subjects, what fits the kind, what was never used
            def key(t): new, u = up_next(t), used(t); return (kind == STORY and bool(t.get('ask')) and not t.get('people'), not new, -new.toordinal() if new else 0, kind == EDUCATION and (not t.get('build'), bool(t.get('lesson')) and not t.get('build')), seen.count(t['subject']), not t.get(mark), u.toordinal() if u else 0, shift.index(t['subject']), t.get('level') not in (level, 'both'), t.get('visual') == '2d', place[t['slug']])
            t = min(mine, key=key); choices.append(t); mine, pool = ([x for x in p if not twins(x) & twins(t)] for p in (mine, pool))
        if len(choices) < CHOICES: problems.append(f'reel {first + i} ({kind}): {len(choices)} topics to choose from, {CHOICES} are usual: topics.json has no others free' + (' with a question ("ask")' if kind == EDUCATION else ''))
        out.append({'reel_no': first + i, 'kind': kind, 'slug_prefix': f'r{first + i}-', 'track': songs[(i - 1 + swap) % len(songs)],
                    'choices': [{x: t[x] for x in ('slug', 'subject', 'topic', 'level', 'ask', 'claim', 'notes', 'seen') if t.get(x)} | ({'research': up_next(t).isoformat()} if up_next(t) else {}) for t in choices]})
    return out, problems, [r['reel_no'] for r in out]


def finish(a, out, problems, order, every, drafts, where, shape_of):
    recent = sorted(every, key=lambda r: (str(r.get('run_date') or ''), str(r.get('created_at') or '')), reverse=True); feedback = feedback_lines()
    tilt = {d: t for d, w in where.items() if (t := {k: v for k, v in w.items() if v != 1})}
    result = {'date': a.date, 'reels': out, 'problems': problems,
              'post_order': order,                       # how the approved ones go out, one every 4 hours 45 minutes, on Instagram and YouTube; they are made in the order of their numbers
              'feedback': feedback,                      # read before writing: measured on earlier reels
              'steering': tilt,                          # weights other than 1 behind today's picks
              'recent': [{'run_date': r.get('run_date'), 'topic': r.get('topic'), 'hook': r.get('hook'), 'shape': shape_of(r), **({'told': told_of(r)} if told_of(r) else {}), 'status': r.get('status')} for r in recent[:RECENT]],      # take another angle than these
              '_history': [{x: r.get(x) for x in ('run_date', 'bot', 'status', 'hook', 'vo_text', 'caption', 'slug', 'topic')} | ({'told': told_of(r)} if told_of(r) else {}) for r in every],      # for check-plan and check-caption
              '_draft_captions': [{'caption': r.get('caption')} for r in drafts[:60]]}
    json.dump(result, sys.stdout, indent=1, ensure_ascii=False, default=str); say = lambda s: print(s, file=sys.stderr)
    for r in out:
        if r['kind'] in NEW: say(f'  reel {r["reel_no"]}: {r["kind"]}, {r["track"]}, one of: ' + ' / '.join(f'{t.get("ask") if r["kind"] == EDUCATION else t["topic"]} ({t["slug"]}{", from popular videos" if t.get("research") else ""})' for t in r['choices'])); continue
        t = r['topic']; say(f'  reel {r["reel_no"]}: {"people" if r["shape"] == STORY else r["kind"]}{" (" + r["feature"] + ")" if r["feature"] else ""}, {r["shape"] or "no voice"}, {r["track"]}' + (f', against a {r["against"]}' if r['against'] else '') + (f': {t["topic"]} ({t["subject"]}, {t["level"]}{", from popular videos" if t.get("research") else ""})' if t else ''))
    if order: say('  to post: ' + ', '.join(map(str, order)))
    if tilt: say('  steering: ' + '; '.join(f'{d} ' + ', '.join(f'{k} ×{v:g}' for k, v in w.items()) for d, w in tilt.items()))
    if feedback: say(f'  feedback.md: {len(feedback)} line(s) in "feedback": read them before you write')
    for p in problems: say('  PROBLEM: ' + p)
    return 1 if problems else 0


# ── check-plan ───────────────────────────────────────────────────────────────────────────────────────────────────────
def check_plan(a):
    plan, A = json.load(open(os.path.join(a.plan_dir, 'plan.json'))), json.load(open(a.assignment)); today, bad = dt.date.fromisoformat(A['date']), []
    slug = plan.get('slug', ''); m = re.match(r'r(\d+)-.', slug); r = next((x for x in A['reels'] if m and x['reel_no'] == int(m[1])), None)
    if not r: bad.append(f'the slug "{slug}" must start with the number of one of today\'s reels: {", ".join(x["slug_prefix"] for x in A["reels"])}')
    else:
        n = f'reel {r["reel_no"]}'; feature = (plan.get('app') or {}).get('feature')
        if r['kind'] in NEW:
            if plan.get('kind') != r['kind']: bad.append(f'{n} is of kind "{r["kind"]}", the plan says "{plan.get("kind")}"')
            if (plan.get('topic') or {}).get('slug') not in (mine := [t['slug'] for t in r['choices']]): bad.append(f'{n} takes one of its topics, {", ".join(mine)}: set topic.slug to the one you chose, and explain that')
        elif plan.get('kind') != r['kind']: bad.append(f'{n} is of kind "{r["kind"]}", the plan says "{plan.get("kind")}"')
        elif feature != r['feature']: bad.append(f'{n}: app.feature is "{r["feature"]}", the plan says "{feature}"')
        if r['kind'] not in NEW and plan.get('shape') not in (r['shape'], r['shape_alt']): bad.append(f'{n} has the shape "{r["shape"]}"' + (f' (or, only if it truly can\'t take it, "{r["shape_alt"]}")' if r['shape_alt'] else '') + f', the plan says "{plan.get("shape")}"')
        if plan.get('track') != r['track']: bad.append(f'{n} has the track "{r["track"]}", the plan says "{plan.get("track")}"')
        if r.get('topic') and (plan.get('topic') or {}).get('slug') != r['topic']['slug']: bad.append(f'{n} has the topic "{r["topic"]["slug"]}": set topic.slug to it, and teach that')
    rivals = [k for k in plan.get('cast') or {} if k != HERO]
    hook = plan.get('hook') or ''; script = ' '.join(re.sub(r'\[[^\[\]\n]{1,40}\]', ' ', l.get('text', '')) for l in (plan.get('vo') or {}).get('lines', []))
    for h in A.get('_history', []):
        d = day(h.get('run_date'))
        if not d or (h.get('slug') == slug and d == today) or (today - d).days > (YEAR if h.get('status') == 'approved' else MONTH): continue
        name = f'the {h["bot"]} bot\'s reel of {h["run_date"]} ({h.get("status")})'
        if h.get('hook') and (norm(hook) == norm(h['hook']) or alike(hook, h['hook']) >= SAME_HOOK): bad.append(f'hook repeats {name}: "{h["hook"]}": find another')
        if h.get('told') and (today - d).days <= MONTH and alike(plan.get('told'), h['told']) >= SAME_WAY: bad.append(f'it is told like {name}: "{h["told"]}": find another way in, another order, another end')
        text = h.get('vo_text') or ''             # only in a story does somebody speak
        for k in rivals if SPEECH.search(text) and (today - d).days <= MONTH else ():
            if re.search(rf'\b{re.escape(k)}\b', text, re.I): bad.append(f'{name} already had a {k} in it: somebody else is against the main character every time')
        if h.get('vo_text') and (s := alike(script, h['vo_text'])) >= SAME_SCRIPT: bad.append(f'the script has {s:.0%} the same words as {name}: take another angle, a rewording is not enough')
    print('\n'.join(['OFF ITS ASSIGNMENT, OR MADE BEFORE', *('  - ' + x for x in bad)]) if bad else 'history ok (as assigned, and nothing like it before)'); return 1 if bad else 0


# ── check-caption ────────────────────────────────────────────────────────────────────────────────────────────────────
def check_caption(a):
    cap, A = open(a.caption_file, encoding='utf-8').read(), json.load(open(a.assignment)); first, flags = norm(cap.split('\n')[0]), []
    for r in [*A.get('_history', []), *A.get('_draft_captions', [])]:
        other = r.get('caption') or ''
        if other and ((s := alike(cap, other)) >= SAME_CAPTION or (first and first == norm(other.split('\n')[0]))): flags.append({'against': other.split('\n')[0][:90], 'score': round(s, 2)})
    print(json.dumps({'flagged': bool(flags), 'similar_to': flags}, indent=1, ensure_ascii=False)); return 0


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('assign'); [a.add_argument(f'--{x}') for x in ('reels', 'teaching', 'drafts')]; a.add_argument('--topics', required=True); a.add_argument('--date', required=True)
    a.add_argument('--people', type=int); a.add_argument('--n', type=int, help='line and app reels in turn'); a.add_argument('--music', type=int, default=CONFIG['daily_music_reels'])      # not said: what config.json gives that day
    a.add_argument('--kinds', default=','.join(CONFIG.get('daily_reels') or []), help='story,education; "" for the mix before December 2026')
    a.add_argument('--steering', default=STEERING)
    c = sub.add_parser('check-plan'); c.add_argument('plan_dir'); c.add_argument('assignment')
    k = sub.add_parser('check-caption'); k.add_argument('caption_file'); k.add_argument('assignment')
    a = ap.parse_args(); return {'assign': assign, 'check-plan': check_plan, 'check-caption': check_caption}[a.cmd](a)


if __name__ == '__main__': sys.exit(main())
