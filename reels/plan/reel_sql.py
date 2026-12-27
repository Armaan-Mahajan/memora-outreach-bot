#!/usr/bin/env python3
"""
SQL for public.outreach_reels, the record of every reel (memora-outreach). This only prints it; the routine runs it with its
Supabase connector (execute_sql), exactly as printed. Never write these statements by hand: captions and scripts hold
apostrophes and emoji, and the quoting here is what keeps them whole.

  reel_sql.py sent <summary.json>
      after stage 8: one row per delivered reel, status 'sent'. The same date and number again replaces the row. "timeline" holds
      when each line was said and each shot shown, for memora-improvement-bot.
  reel_sql.py verdict <date> <verdict.json> <summary.json>
      after Armaan's review. verdict.json:
        {"approved": [{"reel_no": 1,
                       "instagram": {"cover_title": "...", "caption": "...", "hashtags": ["#studytok", ..., "#memora"]},
                       "carousel":  {"caption": "...", "hashtags": ["#...", ..., "#memora"]},
                       "youtube":   {"title": "... #shorts #studytok", "description": "...", "hashtags": ["#...", "#...", "#memora"],
                                     "tags": ["...", ..., "memora"]}}],
         "rejected": [2, 3]}
      "carousel" is null only when Armaan approved the reel without it: the database then refuses to post one. The alt texts of the
      slides come from summary.json. It all goes into the column platforms; the reel's Instagram text also into caption and hashtags.
"""
import json, os, re, sys


def q(v, dollar=False):
    """A SQL string written in printable ASCII only, with no backslashes: other characters (emoji, newlines, non-breaking
    spaces) become chr(<code point>). This SQL is copied into an execute_sql tool call, and that trip decodes \\uXXXX escapes
    and drops invisible characters (confirmed 2026-10-14), so plain ASCII is what arrives intact. dollar=True also encodes
    "$", for values inside a dollar-quoted DO block, where text could otherwise end the block."""
    if v is None: return 'NULL'
    parts, run = [], []
    for ch in str(v):
        if ' ' <= ch <= '~' and ch != '\\' and not (dollar and ch == '$'): run.append("''" if ch == "'" else ch); continue
        if run: parts.append("'" + ''.join(run) + "'"); run = []
        parts.append(f'chr({ord(ch)})')
    if run or not parts: parts.append("'" + ''.join(run) + "'")
    return parts[0] if len(parts) == 1 else '(' + ' || '.join(parts) + ')'


arr = lambda vals: 'ARRAY[' + ', '.join(q(v) for v in vals) + ']::text[]' if vals else "'{}'::text[]"
blob = lambda d: q(json.dumps(d, ensure_ascii=False)) + '::jsonb'


def reel_type(kind, feature):
    """what an app reel makes in the app, or 'line'. Until Armaan has run reels/supabase/2026-12-one-bot.sql the table takes neither
    'course' nor 'line': they go in as 'agent' and 'overview' (history.py reads both). The kind itself is in timeline."""
    now, until = ('line', 'overview') if kind == 'line' else (feature, 'agent' if feature == 'course' else feature)
    if now == until: return q(now)
    return ("(case when exists (select 1 from pg_constraint where conname = 'outreach_reels_reel_type_check' and "
            f"pg_get_constraintdef(oid) like '%''{now}''%') then '{now}' else '{until}' end)")


def sent(summary):
    S = json.load(open(summary))
    if not S.get('date') or not S.get('reels'): sys.exit(f'{summary} holds no delivered reel (run plan.sh finish first)')
    columns = 'run_date reel_no file_name slug reel_type topic topic_subject topic_level voice hook format_summary vo_text seconds timeline'.split(); rows = []
    for r in S['reels']:
        t = r['topic']; about = f'[{r["shape"]}] {r["kind"]}{" (" + r["feature"] + ")" if r["feature"] else ""}, {r["track"]}, {r["shots"]} shots'
        rows.append('(' + ', '.join([q(S['date']), str(int(r['n'])), q(r['files']['reel']), q(r['reel']), reel_type(r['kind'], r['feature']), q(t.get('slug')), q(t.get('subject')), q(t.get('level')),
                                     q(r['voice']), q(r['hook']), q(about), q(r['script']), str(float(r['seconds'])), blob(r['timeline'])]) + ')')
    print(f'insert into public.outreach_reels ({", ".join(columns)})\nvalues\n  ' + ',\n  '.join(rows) + '\non conflict (run_date, reel_no) do update set '
          + ', '.join(f'{c} = excluded.{c}' for c in columns[2:]) + ", status = 'sent', caption = null, hashtags = '{}', platforms = null, decided_at = null\nreturning run_date, reel_no, reel_type, topic, status;")


def tags_ok(n, what, tags, count):
    if not isinstance(tags, list) or len(tags) != count or any(not re.fullmatch(r'#\w+', str(t)) for t in tags) or tags[-1].lower() != '#memora': sys.exit(f'reel {n}: {what} needs exactly {count} hashtags, the last one #memora')


def verdict(date, path, summary):
    V = json.load(open(path)); made = {r['n']: r for r in json.load(open(summary))['reels']} if os.path.exists(summary) else {}; out = []
    for a in V.get('approved', []):
        n = int(a['reel_no']); ig, yt = a.get('instagram') or {}, a.get('youtube') or {}
        if not (ig.get('caption') or '').strip(): sys.exit(f'reel {n}: the Instagram caption is missing')
        if not (ig.get('cover_title') or '').strip(): sys.exit(f'reel {n}: instagram.cover_title is missing (the hook as the cover shows it)')
        tags_ok(n, 'the Instagram text', ig.get('hashtags'), 5)
        for k in ('title', 'description', 'hashtags', 'tags'):
            if not yt.get(k): sys.exit(f'reel {n}: youtube.{k} is missing (write it, run yt_meta.py on it, then the verdict)')
        tags_ok(n, 'the YouTube description', yt['hashtags'], 3); platforms = {'instagram': {k: ig[k] for k in ('cover_title', 'caption', 'hashtags')}, 'youtube': {k: yt[k] for k in ('title', 'description', 'hashtags', 'tags')}}
        if 'carousel' not in a: sys.exit(f'reel {n}: "carousel" is missing: its caption and hashtags, or null if Armaan approved the reel without it')
        c = a['carousel']
        if c is not None:
            if not (c.get('caption') or '').strip(): sys.exit(f'reel {n}: the carousel\'s caption is missing')
            if c['caption'].strip().split('\n')[0] == ig['caption'].strip().split('\n')[0]: sys.exit(f'reel {n}: the carousel opens with the same line as the reel, and both go up today: write it another first line')
            tags_ok(n, 'the carousel', c.get('hashtags'), 5); alt = (made.get(n) or {}).get('alt_text')
            if not alt: print(f'reel {n}: no alt texts ({summary} is gone): its carousel goes up without them', file=sys.stderr)
            platforms['instagram']['carousel'] = {'caption': c['caption'], 'hashtags': c['hashtags'], **({'alt_text': alt} if alt else {})}
        out.append(f"update public.outreach_reels set status = 'approved', caption = {q(ig['caption'])}, hashtags = {arr(ig['hashtags'])}, platforms = {blob(platforms)}, decided_at = now() where run_date = {q(date)} and reel_no = {n};")
    for n in V.get('rejected', []): out.append(f"update public.outreach_reels set status = 'rejected', caption = null, hashtags = '{{}}', platforms = null, decided_at = now() where run_date = {q(date)} and reel_no = {int(n)};")
    if not out: sys.exit('verdict.json lists no reels')
    print('\n'.join(out) + "\nselect reel_no, reel_type, status, caption is not null as captioned, platforms#>'{instagram,carousel}' is not null as carousel "
          f'from public.outreach_reels where run_date = {q(date)} order by reel_no;')


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'sent': sent(sys.argv[2])
    elif len(sys.argv) == 5 and sys.argv[1] == 'verdict': verdict(*sys.argv[2:])
    else: sys.exit(__doc__)
