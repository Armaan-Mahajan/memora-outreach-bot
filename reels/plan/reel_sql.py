#!/usr/bin/env python3
"""
SQL for the outreach_reels history table (memora-outreach Supabase). Like pipeline/publish.py, this only prints SQL; the routine
runs it with its Supabase connector (execute_sql). Never hand-write these statements: captions and voice lines contain
apostrophes, and the quoting here is what keeps them intact.

  reel_sql.py sent <plans_dir> <summary.json>
      after stage 9: one row per delivered reel (status 'sent'). Re-running for the same date/reel number replaces the row.
      Also sets timeline (when each line was said, its audio tags, when each segment played) for memora-improvement-bot,
      once that column exists (supabase/outreach_reels_timeline.sql); before that it's skipped.
  reel_sql.py verdict <date> <verdict.json>
      after Armaan's review. Approved reels go to Instagram and YouTube Shorts. verdict.json:
        {"approved": [{"reel_no": 1,
                       "instagram": {"cover_title": "...", "caption": "...", "hashtags": ["#studytok", ..., "#memora"]},
                       "youtube":   {"title": "... #shorts #studytok", "description": "...", "hashtags": ["#...", "#...", "#memora"],
                                     "tags": ["...", ..., "memora"]}}],
         "rejected": [2, 3]}
      The Instagram caption and hashtags go in their usual columns; the whole set goes in outreach_reels.platforms once that
      column exists (supabase/outreach_reels_platforms.sql, applied 2026-12-03). The SQL checks for the column itself, so it runs
      the same before and after the column is added; the final select's platforms_column says which.
"""
import json
import os
import re
import sys


def q(v, dollar=False):
    """A SQL string written in printable ASCII only, with no backslashes: other characters (emoji, newlines, non-breaking
    spaces) become chr(<code point>). This SQL is copied into an execute_sql tool call, and that trip decodes \\uXXXX escapes
    and drops invisible characters (confirmed 2026-10-14), so plain ASCII is what arrives intact. dollar=True also encodes
    "$", for values inside a dollar-quoted DO block, where text could otherwise end the block."""
    if v is None:
        return 'NULL'
    parts, run = [], []
    for ch in str(v):
        if ' ' <= ch <= '~' and ch != '\\' and not (dollar and ch == '$'):
            run.append("''" if ch == "'" else ch)
        else:
            if run:
                parts.append("'" + ''.join(run) + "'")
                run = []
            parts.append(f'chr({ord(ch)})')
    if run or not parts:
        parts.append("'" + ''.join(run) + "'")
    return parts[0] if len(parts) == 1 else '(' + ' || '.join(parts) + ')'


def arr(vals):
    return "ARRAY[" + ", ".join(q(v) for v in vals) + "]::text[]" if vals else "'{}'::text[]"


def sent(plans_dir, summary_path):
    S = json.load(open(summary_path))
    date = S.get('date')
    if not date: sys.exit('summary.json has no date (run plan.sh finish first)')
    rows = []
    for r in S.get('reels', []):
        name = r.get('delivered_as')
        if not name: continue
        no = int(name.rsplit('reel ', 1)[1].split('.')[0])
        p = json.load(open(os.path.join(plans_dir, r['reel'], 'plan.json')))
        t = p.get('topic') or {}
        vo = ' '.join(re.sub(r'\s+', ' ', re.sub(r'\[[^\[\]\n]{1,40}\]', ' ', l.get('text', ''))).strip() for l in (p.get('vo') or {}).get('lines', []))   # what was said: audio tags off
        # 'course' only once outreach_reels allows it (reels/supabase/outreach_reels_course_type.sql); before that a course reel is
        # recorded as 'agent', its old name (history.py assign reads both as course)
        rtype = ("(case when exists (select 1 from pg_constraint where conname = 'outreach_reels_reel_type_check' and "
                 "pg_get_constraintdef(oid) like '%''course''%') then 'course' else 'agent' end)") if p['feature'] == 'course' else q(p['feature'])
        hook = p.get('hook') or re.sub(r'[*_~]', '', p.get('title') or '') or None   # teach reels: the claim title is the hook
        rows.append('(' + ', '.join([q(date), str(no), q(name), q(p['slug']), rtype,
                                     q(t.get('slug')), q(t.get('subject')), q(t.get('level')), q((p.get('vo') or {}).get('voice')),
                                     q(hook), q((f"[{p['shape']}] " if p.get('shape') else '') + (p.get('format') or '')), q(vo), q(r.get('seconds'))]) + ')')
    if not rows: sys.exit('no delivered reels in summary.json')
    print('insert into public.outreach_reels (run_date, reel_no, file_name, slug, reel_type, topic, topic_subject, topic_level, '
          'voice, hook, format_summary, vo_text, seconds)\nvalues\n  ' + ',\n  '.join(rows) +
          '\non conflict (run_date, reel_no) do update set file_name = excluded.file_name, slug = excluded.slug, '
          'reel_type = excluded.reel_type, topic = excluded.topic, topic_subject = excluded.topic_subject, '
          'topic_level = excluded.topic_level, voice = excluded.voice, hook = excluded.hook, '
          'format_summary = excluded.format_summary, vo_text = excluded.vo_text, seconds = excluded.seconds, status = \'sent\', '
          'caption = null, hashtags = \'{}\', decided_at = null\nreturning run_date, reel_no, reel_type, topic, status;')
    for r in S.get('reels', []):   # timeline, for memora-improvement-bot: only once the column exists
        if not r.get('delivered_as'): continue
        no = int(r['delivered_as'].rsplit('reel ', 1)[1].split('.')[0])
        tl = timeline(json.load(open(os.path.join(plans_dir, r['reel'], 'plan.json'))), r.get('seconds'))
        print(if_column('timeline', 'update public.outreach_reels set timeline = $1::jsonb where run_date = $2::date and reel_no = $3',
                        q(json.dumps(tl, ensure_ascii=False) if tl else None, dollar=True), q(date), str(no)))
    nos = ', '.join(str(int(r['delivered_as'].rsplit('reel ', 1)[1].split('.')[0])) for r in S.get('reels', []) if r.get('delivered_as'))
    print(f"{if_platforms('update public.outreach_reels set platforms = null where run_date = $1::date and reel_no = any($2)', q(date), f'ARRAY[{nos}]::int[]')}")


TAG = re.compile(r'\[([^\[\]\n]{1,40})\]')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tone import tone_of   # the reel's one tone (KIT.md "Tone")


def timeline(plan, seconds):
    """When each voice line was said (and its audio tags) and when each segment played, from the render's resolved.json,
    so memora-improvement-bot can line a dip in the retention curve up with the line or scene that caused it."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'remotion', 'src', 'reels', plan['slug'], 'resolved.json')
    if not os.path.exists(path): return None
    R = json.load(open(path)); said = (plan.get('vo') or {}).get('lines', [])
    lines = [{'at': round(l['at'], 2), 'dur': round(l['dur'], 2), 'text': l.get('text'),
              'tags': [t.strip().lower() for t in TAG.findall(said[i].get('text', ''))] if i < len(said) else []}
             for i, l in enumerate(R['vo']['lines'])]
    scenes = [{'id': g.get('id'), 'kind': g.get('kind'), 'from': round(g['start'], 2), 'to': round(g['end'], 2)} for g in R.get('segments', [])]
    return {'seconds': seconds if seconds is not None else R.get('dur'), 'tone': tone_of(plan.get('vo')), 'lines': lines, 'scenes': scenes}


def if_column(col, stmt, *args):
    """Run <stmt> (with $1, $2… bound to args) only if outreach_reels.<col> exists. PL/pgSQL plans a statement when it first
    runs, so the update inside the IF never touches a missing column."""
    return ("do $rp$ begin if exists (select 1 from information_schema.columns where table_schema = 'public' and "
            f"table_name = 'outreach_reels' and column_name = '{col}') then execute " + q(stmt, dollar=True) +
            " using " + ", ".join(args) + "; end if; end $rp$;")


def if_platforms(stmt, *args):
    return if_column('platforms', stmt, *args)


def verdict(date, verdict_path):
    V = json.load(open(verdict_path))
    stmts = []
    for a in V.get('approved', []):
        n = int(a['reel_no'])
        ig = a.get('instagram') or {'caption': a.get('caption'), 'hashtags': a.get('hashtags')}   # older verdicts: top level
        tags = ig.get('hashtags') or []
        if len(tags) != 5 or tags[-1].lower() != '#memora': sys.exit(f'reel {n}: Instagram needs exactly 5 hashtags, the last one #memora')
        if not (ig.get('caption') or '').strip(): sys.exit(f'reel {n}: Instagram caption missing')
        if not (ig.get('cover_title') or '').strip(): sys.exit(f'reel {n}: instagram.cover_title missing (the hook as the thumbnail shows it)')
        yt = a.get('youtube') or {}
        for k in ('title', 'description', 'hashtags', 'tags'):
            if not yt.get(k): sys.exit(f'reel {n}: youtube.{k} missing (write it, run yt_meta.py on it, then the verdict)')
        if len(yt['hashtags']) != 3 or yt['hashtags'][-1].lower() != '#memora': sys.exit(f'reel {n}: the YouTube description needs exactly 3 hashtags, the last #memora')
        platforms = {'instagram': {k: ig[k] for k in ('cover_title', 'caption', 'hashtags')},
                     'youtube': {k: yt[k] for k in ('title', 'description', 'hashtags', 'tags')}}
        stmts.append(f"update public.outreach_reels set status = 'approved', caption = {q(ig['caption'])}, hashtags = {arr(tags)}, "
                     f"decided_at = now() where run_date = {q(date)} and reel_no = {n};")
        stmts.append(if_platforms('update public.outreach_reels set platforms = $1::jsonb where run_date = $2::date and reel_no = $3',
                                  q(json.dumps(platforms, ensure_ascii=False), dollar=True), q(date), str(n)))
    for n in V.get('rejected', []):
        stmts.append(f"update public.outreach_reels set status = 'rejected', caption = null, hashtags = '{{}}', decided_at = now() "
                     f"where run_date = {q(date)} and reel_no = {int(n)};")
        stmts.append(if_platforms('update public.outreach_reels set platforms = null where run_date = $1::date and reel_no = $2', q(date), str(int(n))))
    if not stmts: sys.exit('verdict.json lists no reels')
    print('\n'.join(stmts) + "\nselect reel_no, reel_type, status, caption is not null as captioned, exists (select 1 from "
          "information_schema.columns where table_schema = 'public' and table_name = 'outreach_reels' and column_name = 'platforms') "
          f"as platforms_column from public.outreach_reels where run_date = {q(date)} order by reel_no;")


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'sent': sent(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 4 and sys.argv[1] == 'verdict': verdict(sys.argv[2], sys.argv[3])
    else: sys.exit(__doc__)
