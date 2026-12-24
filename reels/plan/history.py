#!/usr/bin/env python3
"""
Reel history: what's been sent and posted, so posted content never repeats (REELS-RUNBOOK.md, stages 3, 9 and "After review").

Like pipeline/history.py, this never talks to Supabase itself. The routine runs two SELECTs with its Supabase connector, saves
each result as a JSON array of row objects, and passes the files in:

  reels.json   select run_date, reel_no, slug, reel_type, topic, topic_subject, topic_level, hook, format_summary, vo_text,
                      status, caption, created_at
               from outreach_reels order by created_at desc limit 400;
  drafts.json  select topic, headline, caption, created_at from outreach_drafts
               where created_at > now() - interval '120 days' order by created_at desc;

Subcommands:
  assign        today's reel types and topics (deterministic; don't override it)
                  history.py assign --reels reels.json --drafts drafts.json --topics topics.json --date 2026-10-14 [--n 2]
  check-plan    a plan's hook and voiceover against earlier reels of its type; exit 1 if it repeats one
                  history.py check-plan <plan_dir> <assignment.json>
  check-caption a caption against recent reel and single-image captions; prints flags (exit 0), rewrite if flagged
                  history.py check-caption <caption.txt> <assignment.json>

Rules (why each exists):
  - Types: the 2 types sent least recently (ties in TYPES order), so all six come round every three days.
  - Steering (../steering.json, written weekly by memora-improvement-bot from how posted reels performed): a weight per
    type and per shape, 1 = neutral, clamped to 0.5–2. "Least recently" is really "most overdue": days since last used ×
    weight, so a type weighted 2 comes round about twice as often, and nothing ever stops coming round. With no file, or
    every weight 1, the picks are exactly plain least-recently-used.
  - Feedback (../feedback.md, same bot, 20 lines at most): adjustments to script writing and scene making, measured on
    earlier reels. The assignment carries them as "feedback"; read them before planning (REELS-RUNBOOK.md).
  - Types (2026-12-13): course / quiz / flashcards, what the app generates in the reel's bridge (REELS-RUNBOOK.md "The reel").
  - Topics: only topics.json entries marked "reel": true (basic high school Math, Physics, Chemistry), never one the learning
    bot has posted (--skip-topics; a topic's "teaching" names its learning-bot twins); never a topic posted (approved reel, or any single-image/slideshow draft) in the
    last 90 days, never one sent for review in the last 14 days (approved or not); least recently used first, never-used
    first of all, then topics.json order; levels alternate (upper / younger, "both" fits either); no two reels today share a
    subject, and subjects used in the last 3 days go last.
  - Picked topics (topics.json "research": the day Armaan picked it from memora-improvement-bot's weekly topic research) go
    first until they've been used once, one a day at most, inside the rules above: the picked one takes the reel its level
    fits, and the other reels leave its subject free. Carousels leave picked topics alone (pipeline/assign.py).
  - Shapes (KIT.md "Shapes"): each reel gets the least recently used shape (read from the "[shape]" prefix reel_sql.py
    writes on format_summary) and a fallback; none repeats today. check-plan holds the plan to them.
  - Angles: a plan fails if its hook matches an earlier reel's hook (normalized) or its voiceover shares too many words with
    an earlier reel of the same type (Jaccard ≥ 0.6 on word sets). Posted reels count for a year, unposted ones for 30 days.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from teach_rules import FEATURES, SHAPES   # teach reels (REELS-RUNBOOK.md "The reel"): what the app generates; the learning bot's shapes
TYPES = list(FEATURES)                     # course, quiz, flashcards (agent / adaptive / overview / autopilot retired 2026-12-13)
TOPIC_LED = set(TYPES)
REEL_SUBJECTS = ('Math', 'Physics', 'Chemistry')
POSTED_TOPIC_DAYS, SENT_TOPIC_DAYS, RECENT_SUBJECT_DAYS = 90, 14, 3
POSTED_ANGLE_DAYS, SENT_ANGLE_DAYS = 365, 30
VO_SIMILARITY, HOOK_SIMILARITY, CAPTION_SIMILARITY = 0.6, 0.7, 0.6
RECENT_PER_TYPE = 15
# shapes: the arc a reel takes (teach_rules.SHAPES). Recorded as a "[shape] " prefix on format_summary (reel_sql.py sent).
SHAPE_RE = re.compile(r'^\[([a-z-]+)\]')
HERE = os.path.dirname(os.path.abspath(__file__))
STEERING, FEEDBACK = os.path.join(HERE, '..', 'steering.json'), os.path.join(HERE, '..', 'feedback.md')
W_MIN, W_MAX = 0.5, 2.0

STOP = set('a an the and or but of to in on at for with from by is are was be it its this that these those you your i my we our '
           'just so then than as into up out about how what why when it\'s'.split())


def day(s):
    return dt.date.fromisoformat(str(s)[:10]) if s else None


def research_day(t):
    """the day Armaan picked this topic from the weekly topic research ("research" in topics.json), or None"""
    try: return day(t.get('research'))
    except (TypeError, ValueError): return None


def norm(text):
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', ' ', (text or '').lower())).strip()


def words(text):
    return {w for w in norm(text).split() if w not in STOP and len(w) > 1}


def jaccard(a, b):
    A, B = words(a), words(b)
    return len(A & B) / len(A | B) if A and B else 0.0


def load(p):
    if not p or not os.path.exists(p) or not open(p).read().strip(): return []
    d = json.load(open(p))
    return d if isinstance(d, list) else d.get('rows', d.get('result', []))


def steering_weights(dim, names, path=STEERING):
    """{name: weight} for one dimension of steering.json; missing, unreadable or odd values are 1, the rest clamped."""
    try: raw = (json.load(open(path)).get('weights') or {}).get(dim) or {}
    except (OSError, ValueError, AttributeError): raw = {}
    out = {}
    for n in names:
        try: w = float(raw.get(n, 1))
        except (TypeError, ValueError): w = 1.0
        out[n] = min(W_MAX, max(W_MIN, w)) if w == w else 1.0
    return out


def most_overdue(names, last, today, w):
    """names ordered most overdue first: days since last used × weight (never used = first of all), ties in list order."""
    def key(n):
        d = last.get(n)
        age = float('inf') if d in (None, dt.date.min) else (today - d).days
        return (-(age * w[n]), names.index(n))
    return sorted(names, key=key)


def feedback_lines(path=FEEDBACK):
    try: return [l.rstrip() for l in open(path, encoding='utf-8') if l.strip() and not l.lstrip().startswith('#')]
    except OSError: return []


# ── assign ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def assign(args):
    today = dt.date.fromisoformat(args.date)
    reels, drafts = load(args.reels), load(args.drafts)
    for r in reels:     # before 2026-12-13 a course reel was recorded as "agent" (the course generator): same rotation slot
        if r.get('reel_type') == 'agent': r['reel_type'] = 'course'
    # reel topics: basic high school Math / Physics / Chemistry marked "reel": true in topics.json; never one the learning bot
    # has posted (--skip-topics: its posted slugs; a topic's "teaching" lists the learning-bot slugs that teach the same thing)
    skip = {x if isinstance(x, str) else (x.get('slug') or x.get('topic')) for x in load(args.skip_topics)} if args.skip_topics else set()
    topics = [t for t in json.load(open(args.topics))['topics'] if t.get('reel') is True and t.get('subject') in REEL_SUBJECTS
              and t['slug'] not in skip and not set(t.get('teaching') or []) & skip]
    by_slug = {t['slug']: t for t in topics}

    # types: least recently sent first
    last_sent = {t: None for t in TYPES}
    for r in reels:
        d = day(r.get('run_date'))
        if r.get('reel_type') in last_sent and d and (last_sent[r['reel_type']] is None or d > last_sent[r['reel_type']]):
            last_sent[r['reel_type']] = d
    w_type, w_shape = steering_weights('type', TYPES), steering_weights('shape', SHAPES)
    order = most_overdue(TYPES, last_sent, today, w_type)
    types = sorted(order[:args.n], key=TYPES.index)

    # topic usage
    last_posted, last_sent_topic, recent_subjects = {}, {}, set()
    def bump(m, k, d):
        if k and d and (k not in m or d > m[k]): m[k] = d
    for r in reels:
        d = day(r.get('run_date'))
        bump(last_sent_topic, r.get('topic'), d)
        if r.get('status') == 'approved': bump(last_posted, r.get('topic'), d)
        if d and (today - d).days <= RECENT_SUBJECT_DAYS and r.get('topic_subject'): recent_subjects.add(r['topic_subject'])
    for r in drafts:   # single-image / slideshow posts count as posted
        bump(last_posted, r.get('topic'), day(r.get('created_at')))
    def eligible(t):
        lp, ls = last_posted.get(t['slug']), last_sent_topic.get(t['slug'])
        return not (lp and (today - lp).days < POSTED_TOPIC_DAYS) and not (ls and (today - ls).days < SENT_TOPIC_DAYS)
    def lru_key(t):
        used = max([d for d in (last_posted.get(t['slug']), last_sent_topic.get(t['slug'])) if d] or [dt.date.min])
        return (used, t['subject'] in recent_subjects, topics.index(t))
    pool = sorted([t for t in topics if eligible(t)], key=lru_key)
    def picked(t):   # by Armaan, from the weekly topic research, and not used since
        d = research_day(t)
        return d is not None and not any(used and used >= d for used in (last_posted.get(t['slug']), last_sent_topic.get(t['slug'])))
    waiting = {t['slug'] for t in pool if picked(t)}
    research = next((t for t in pool if t['slug'] in waiting), None)      # today's: one at most, the others wait for their day

    # level to start from: the opposite of the most recent topic-led reel's level
    last_level = next((r.get('topic_level') for r in sorted(reels, key=lambda r: str(r.get('created_at') or ''), reverse=True)
                       if r.get('reel_type') in TOPIC_LED and r.get('topic_level') in ('upper', 'younger')), None)
    want = 'younger' if last_level == 'upper' else 'upper'

    # shapes: least recently used first (ties in SHAPES order); each reel a shape and a fallback, all distinct today
    last_shape = {sh: dt.date.min for sh in SHAPES}
    for r in reels:
        m = SHAPE_RE.match(r.get('format_summary') or ''); d = day(r.get('run_date'))
        if m and m.group(1) in last_shape and d and d > last_shape[m.group(1)]: last_shape[m.group(1)] = d
    shape_order = most_overdue(SHAPES, last_shape, today, w_shape)

    out, used_subjects, problems = [], set(), []
    for i, ty in enumerate(types, 1):
        entry = {'reel_no': i, 'type': ty, 'slug_prefix': f'r{i}-', 'topic': None,
                 'shape': shape_order[(i - 1) % len(SHAPES)], 'shape_alt': shape_order[(i - 1 + len(types)) % len(SHAPES)]}
        if ty in TOPIC_LED:
            fits = lambda t: t.get('level') in (want, 'both')
            free = [t for t in pool if t['slug'] not in waiting and t['subject'] not in used_subjects | {(research or {}).get('subject')}]
            if research and (fits(research) or i == len(types)): pick = research
            else: pick = (next((t for t in free if fits(t)), None) or next(iter(free), None) or research
                          or next((t for t in pool if t['subject'] not in used_subjects), None))
            if not pick:
                problems.append(f'reel {i} ({ty}): no eligible topic left in topics.json — add topics or relax the windows')
            else:
                pool.remove(pick); used_subjects.add(pick['subject'])
                entry['topic'] = {k: pick.get(k) for k in ('slug', 'subject', 'topic', 'level', 'safe_for', 'notes')}
                if pick is research: entry['topic']['research'] = research_day(pick).isoformat(); research = None
                lvl = pick.get('level'); want = 'younger' if (lvl == 'upper' or (lvl == 'both' and want == 'upper')) else 'upper'
        out.append(entry)

    recent = {t: [] for t in TYPES}
    for r in sorted(reels, key=lambda r: str(r.get('created_at') or ''), reverse=True):
        t = r.get('reel_type')
        if t in recent and len(recent[t]) < RECENT_PER_TYPE:
            recent[t].append({k: r.get(k) for k in ('run_date', 'status', 'topic', 'hook', 'format_summary')})
    tilt = {d: {k: v for k, v in w.items() if v != 1} for d, w in (('type', w_type), ('shape', w_shape))}
    feedback = feedback_lines()
    result = {'date': args.date, 'reels': out, 'problems': problems,
              'feedback': feedback,                                # read before planning: measured adjustments (REELS-RUNBOOK.md)
              'steering': {d: v for d, v in tilt.items() if v},     # weights other than 1 that shaped today's picks
              'recent_by_type': {t: recent[t] for t in types},     # read these before planning: take a different angle
              # for the checks (check-plan / check-caption):
              '_history': [{k: r.get(k) for k in ('run_date', 'reel_type', 'status', 'hook', 'vo_text', 'caption', 'slug', 'topic')} for r in reels],
              '_draft_captions': [{'headline': r.get('headline'), 'caption': r.get('caption'), 'created_at': r.get('created_at')} for r in drafts[:60]]}
    json.dump(result, sys.stdout, indent=1, ensure_ascii=False, default=str)
    print(file=sys.stderr)
    for e in out:
        print(f"  reel {e['reel_no']}: {e['type']}, shape {e['shape']}" + (f" — {e['topic']['topic']} ({e['topic']['subject']}, {e['topic']['level']})" + (', picked from the topic research' if e['topic'].get('research') else '') if e['topic'] else ''), file=sys.stderr)
    if any(tilt.values()): print('  steering: ' + '; '.join(f'{d} ' + ', '.join(f'{k} ×{v:g}' for k, v in w.items()) for d, w in tilt.items() if w), file=sys.stderr)
    if feedback: print(f'  feedback.md: {len(feedback)} line(s) in "feedback" — read them before planning', file=sys.stderr)
    for p in problems: print('  PROBLEM: ' + p, file=sys.stderr)
    return 1 if problems else 0


# ── check-plan ───────────────────────────────────────────────────────────────────────────────────────────────────────
def check_plan(args):
    plan = json.load(open(os.path.join(args.plan_dir, 'plan.json')))
    A = json.load(open(args.assignment))
    today = dt.date.fromisoformat(A['date'])
    problems = []
    slug = plan.get('slug', '')
    m = re.match(r'r(\d+)-', slug)
    entry = next((e for e in A['reels'] if m and e['reel_no'] == int(m.group(1))), None)
    if not entry: problems.append(f'slug "{slug}" must start with r<n>- for one of today\'s reels ({", ".join(e["slug_prefix"] for e in A["reels"])})')
    else:
        if plan.get('feature') != entry['type']: problems.append(f'reel {entry["reel_no"]} is assigned type "{entry["type"]}", the plan says "{plan.get("feature")}"')
        if entry.get('shape') and plan.get('shape') not in (entry['shape'], entry.get('shape_alt')):
            problems.append(f'reel {entry["reel_no"]} is assigned shape "{entry["shape"]}" (or, only if the reel truly can\'t take it, '
                            f'"{entry.get("shape_alt")}"); the plan says "{plan.get("shape")}"')
        if entry['topic'] and (plan.get('topic') or {}).get('slug') != entry['topic']['slug']:
            problems.append(f'reel {entry["reel_no"]} is assigned topic "{entry["topic"]["slug"]}": set plan.topic.slug to it (and teach that topic)')
    hook = plan.get('hook') or re.sub(r'[*_~]', '', plan.get('title') or '')   # teach reels: the claim title is the hook
    vo = ' '.join(re.sub(r'\[[^\[\]\n]{1,40}\]', ' ', l.get('text', '')) for l in (plan.get('vo') or {}).get('lines', []))   # audio tags aren't words
    for r in A.get('_history', []):
        d = day(r.get('run_date'))
        if not d or r.get('slug') == slug and d == today: continue
        window = POSTED_ANGLE_DAYS if r.get('status') == 'approved' else SENT_ANGLE_DAYS
        if (today - d).days > window: continue
        label = f'{r.get("run_date")} {r.get("reel_type")} reel ({r.get("status")})'
        if hook and r.get('hook') and (norm(hook) == norm(r['hook']) or jaccard(hook, r['hook']) >= HOOK_SIMILARITY):
            problems.append(f'hook repeats the {label}: "{r["hook"]}" — find a different hook')
        if r.get('reel_type') == plan.get('feature') and r.get('vo_text'):
            s = jaccard(vo, r['vo_text'])
            if s >= VO_SIMILARITY: problems.append(f'voiceover is {s:.0%} the same words as the {label} — take a different angle, not a rewording')
    if problems:
        print('OFF-ASSIGNMENT OR REPEATS AN EARLIER REEL'); [print('  - ' + p) for p in problems]; return 1
    print('history ok (no repeat of an earlier reel)')
    return 0


# ── check-caption ────────────────────────────────────────────────────────────────────────────────────────────────────
def check_caption(args):
    cap = open(args.caption_file).read()
    A = json.load(open(args.assignment))
    flags = []
    first = norm(cap.split('\n')[0])
    for r in [x for x in A.get('_history', []) if x.get('caption')] + A.get('_draft_captions', []):
        other = r.get('caption') or ''
        if not other: continue
        s = jaccard(cap, other)
        if s >= CAPTION_SIMILARITY or (first and first == norm(other.split('\n')[0])):
            flags.append({'against': other.split('\n')[0][:90], 'score': round(s, 2)})
    print(json.dumps({'flagged': bool(flags), 'similar_to': flags}, indent=1, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('assign'); a.add_argument('--reels'); a.add_argument('--drafts'); a.add_argument('--topics', required=True)
    a.add_argument('--date', required=True); a.add_argument('--n', type=int, default=2)   # reels per run (Armaan, 2026-12-19: 2 a run, one run a day; features rotate)
    a.add_argument('--skip-topics', help='JSON array of the learning bot\'s posted topic slugs (teaching_posts), never assigned here')
    c = sub.add_parser('check-plan'); c.add_argument('plan_dir'); c.add_argument('assignment')
    k = sub.add_parser('check-caption'); k.add_argument('caption_file'); k.add_argument('assignment')
    args = ap.parse_args()
    return {'assign': assign, 'check-plan': check_plan, 'check-caption': check_caption}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
