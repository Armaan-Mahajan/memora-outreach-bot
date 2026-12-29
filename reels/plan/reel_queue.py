#!/usr/bin/env python3
"""
Put approved reels on the list the database sends out: one every 4 hours 45 minutes, on Instagram and YouTube together
(reels/supabase/going_out.sql). Every command prints SQL: run it whole with the Supabase connector (execute_sql).

  reel_queue.py add-sql MP4 --date YYYY-MM-DD --post N --slug S --caption-file F --yt YT_JSON   -> the staging name (a uuid)
  reel_queue.py files-sql STAGING URLS_JSON     the signed links `ig_post.py put --days 7` wrote (never print the file)
  reel_queue.py go-sql STAGING...               gives them their times, in this order -> [{post_no, slug, goes_out}]
  reel_queue.py list-sql                        what went out in the last days, what is waiting, what failed and why
  reel_queue.py drop-sql --date --post          takes one out, until it has started
  reel_queue.py clean-sql                       names whose files can be deleted (`ig_post.py delete`)

While "youtube" is false in reels/config.json, go-sql leaves YouTube out and the reels go out on Instagram only.

Exit 2: bad input (nothing printed on stdout).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ig_post import date, die, read_caption, read_urls, staging  # noqa: E402
from reel_sql import q  # noqa: E402
from yt_upload import load_yt, video_size  # noqa: E402


def youtube_on():
    v = os.environ.get('REELS_YOUTUBE')                        # the tests set it; the daily run goes by config.json
    if v in ('on', 'off'):
        return v == 'on'
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'config.json'), encoding='utf-8') as f:
        return json.load(f)['youtube']


def add_sql(a):
    size, cap, yt = video_size(a.mp4), read_caption(a.caption_file), load_yt(a.yt)
    if size > 50 * 1024 * 1024:
        die(f'{a.mp4}: {size} bytes, the staging bucket takes 50 MB')
    meta = {k: yt[k] for k in ('title', 'description', 'tags') if k in yt}
    print(f"select public.reel_queue_add('{a.date}', {a.post}, {q(a.slug)}, {size}, {q(cap)}, {q(json.dumps(meta, ensure_ascii=False))}::jsonb);")


def files_sql(a):
    u = read_urls(a.urls)
    for k, ext in (('video_url', 'mp4'), ('cover_url', 'jpg')):
        v = u.get(k)
        if not (v is None and k == 'cover_url') and (not isinstance(v, str) or f'/ig-staging/{a.staging}.{ext}?token=' not in v):
            die(f"{a.urls}: {k} is not this reel's signed URL")
    print(f"select public.reel_queue_files('{a.staging}', {q(u['video_url'])}, {q(u.get('cover_url'))});")


def go_sql(a):
    if len(set(a.staging)) != len(a.staging):
        die('the same reel twice')
    if not youtube_on():
        # 'failed', not 'dropped': a dropped reel no longer counts for the distance between two reels
        print("update public.reel_queue set youtube = 'failed', yt_note = 'left out: YouTube is off in config.json' where staging in ("
              + ', '.join(f"'{s}'" for s in a.staging) + ") and due_at is null;")
    print("select public.reel_queue_go(ARRAY[" + ', '.join(f"'{s}'" for s in a.staging) + "]::text[]);")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)

    def which(p):
        p.add_argument('--date', required=True, type=date)
        p.add_argument('--post', required=True, type=int, choices=range(1, 100), metavar='N')

    p = sub.add_parser('add-sql'); p.add_argument('mp4'); which(p); p.add_argument('--slug', required=True)
    p.add_argument('--caption-file', required=True); p.add_argument('--yt', required=True); p.set_defaults(fn=add_sql)
    p = sub.add_parser('files-sql'); p.add_argument('staging', type=staging); p.add_argument('urls'); p.set_defaults(fn=files_sql)
    p = sub.add_parser('go-sql'); p.add_argument('staging', type=staging, nargs='+'); p.set_defaults(fn=go_sql)
    p = sub.add_parser('drop-sql'); which(p); p.set_defaults(fn=lambda a: print(f"select public.reel_queue_drop('{a.date}', {a.post});"))
    p = sub.add_parser('list-sql'); p.set_defaults(fn=lambda a: print('select public.reel_queue_list();'))
    p = sub.add_parser('clean-sql'); p.set_defaults(fn=lambda a: print('select public.reel_queue_clean();'))
    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
