#!/usr/bin/env python3
"""
Upload an approved Short to YouTube as PUBLIC and put it on the list /publish-shorts works from
(docs/superpowers/specs/2026-12-19-youtube-publish-helper-design.md). Like reel_sql.py, the SQL commands only print SQL:
run it with the Supabase connector (execute_sql) and save the result to a file. The YouTube key never leaves the database;
the database hands back a one-time upload URL for this one file, and `put` sends the file there.

  yt_upload.py start-sql <yt.json> <mp4> --bot outreach|teaching --date YYYY-MM-DD --post N
      prints `select public.youtube_start_upload(...)` (title, description and tags from yt.json; privacy and audience are
      fixed in the database). It refuses a post that is already on the waiting list, so a re-run can't upload twice.
  yt_upload.py save-url <result-file> <url-file>
      takes the upload URL out of the saved execute_sql result and writes it to <url-file> (mode 600). Prints only "saved".
  yt_upload.py put <url-file> <mp4> --out <video.json>
      sends the file in 8 MiB pieces, picking up from what YouTube says it has after a dropped connection or a 5xx
      (5 tries in a row, 2-32 s apart). Writes {"video_id", "privacy"} to --out. Exit 3: the URL expired (start again
      from start-sql). Exit 4: YouTube refused the file. Exit 5: it kept dropping (run put again once). Exit 6: the
      environment's network doesn't allow www.googleapis.com. Never prints the URL.
  yt_upload.py queue-sql <video.json> <yt.json> --bot --date --post --slug S [--topic-slug T] [--related VIDEO_ID]
      prints `select public.youtube_queue_add(...)`.
  yt_upload.py state-sql <video_id>...
      prints `select public.youtube_video_state(...)`.
  yt_upload.py live-sql <video_id>
      prints `select public.youtube_queue_mark(...)`: YouTube says this Short is public. One that YouTube held back as
      private is not marked; it stays on the waiting list.
  yt_upload.py series-sql <previous part's topic slug>
      prints `select public.youtube_series_previous(...)`: the previous series part's video id, or null.

Exit 2: bad input (nothing printed on stdout).
"""
import argparse
import http.client
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reel_sql import q  # noqa: E402  the repo's quoting: printable ASCII, chr() for the rest

CHUNK = 8 * 1024 * 1024          # a multiple of 256 KiB, as YouTube requires for every piece but the last
TRIES = 5
VIDEO_ID = re.compile(r'^[A-Za-z0-9_-]{11}$')
UPLOAD_URL = re.compile(r'https://www\.googleapis\.com/upload/youtube/v3/videos\?[A-Za-z0-9_.,=&%-]*upload_id=[A-Za-z0-9_-]+')


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def load_yt(path):
    try:
        yt = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError) as e:
        die(f'{path}: {e}')
    for k in ('title', 'description'):
        if '<' in (yt.get(k) or '') or '>' in (yt.get(k) or ''):
            die(f'{path}: the {k} has < or >, which YouTube refuses')
    if not (yt.get('title') or '').strip():
        die(f'{path}: no title')
    return yt


def video_size(path):
    try:
        n = os.path.getsize(path)
    except OSError:
        die(f'{path}: no such file')
    if n == 0:
        die(f'{path}: empty file')
    return n


def check_id(v, what):
    if not isinstance(v, str) or not VIDEO_ID.match(v):
        die(f'{what} is not a YouTube video id')
    return v


def start_sql(a):
    yt = load_yt(a.yt)
    size = video_size(a.mp4)
    meta = {k: yt[k] for k in ('title', 'description', 'tags') if k in yt}
    print(f"select public.youtube_start_upload({q(json.dumps(meta, ensure_ascii=False))}::jsonb, {size}, "
          f"'{a.bot}', '{a.date}', {a.post});")


def save_url(a):
    try:
        text = open(a.result, encoding='utf-8').read().replace('\\u0026', '&').replace('\\/', '/')
    except OSError as e:
        die(f'{a.result}: {e}')
    urls = sorted(set(UPLOAD_URL.findall(text)))
    if len(urls) != 1:
        die(f'{a.result}: expected one upload URL, found {len(urls)} (read the execute_sql error instead)')
    fd = os.open(a.url_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        f.write(urls[0] + '\n')
    os.chmod(a.url_file, 0o600)
    print('saved')


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):   # 308 means "resume incomplete" here, never a redirect
        return None


def _opener():
    ctx = ssl.create_default_context()
    ca = os.environ.get('SSL_CERT_FILE')
    if ca and os.path.exists(ca):
        ctx.load_verify_locations(ca)
    return urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=ctx))


def _put(opener, url, data, content_range):
    """One PUT. Returns (status, headers, body); raises OSError-like errors on a dropped connection."""
    req = urllib.request.Request(url, data=data, method='PUT')
    req.add_header('Content-Range', content_range)
    req.add_header('Content-Length', str(len(data)))
    if data:
        req.add_header('Content-Type', 'video/mp4')
    try:
        with opener.open(req, timeout=300) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def _next_offset(headers):
    m = re.fullmatch(r'bytes=0-(\d+)', (headers.get('Range') or '').strip())
    return int(m.group(1)) + 1 if m else 0


def put(a):
    try:
        url = open(a.url_file, encoding='utf-8').read().strip()
    except OSError as e:
        die(f'{a.url_file}: {e.strerror}')
    u = urllib.parse.urlsplit(url)
    local = u.scheme == 'http' and u.hostname in ('127.0.0.1', 'localhost')        # the tests' fake
    if not ((u.scheme == 'https' and u.hostname == 'www.googleapis.com') or local) \
            or u.path != '/upload/youtube/v3/videos' or 'upload_id' not in urllib.parse.parse_qs(u.query):
        die(f'{a.url_file}: not a YouTube upload URL')
    size = video_size(a.mp4)
    backoff = float(os.environ.get('YT_UPLOAD_BACKOFF', '1'))
    opener = _opener()
    offset, failures = 0, 0
    with open(a.mp4, 'rb') as f:
        while True:
            try:
                if failures:                       # ask how much arrived before sending more
                    status, headers, body = _put(opener, url, b'', f'bytes */{size}')
                else:
                    f.seek(offset)
                    data = f.read(CHUNK)
                    status, headers, body = _put(opener, url, data, f'bytes {offset}-{offset + len(data) - 1}/{size}')
            except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
                why = str(getattr(e, 'reason', e) or type(e).__name__)
                if 'Tunnel connection failed' in why:       # the proxy refused: not a drop, retrying won't help
                    die(f'the network blocks www.googleapis.com ({why}): add it to the environment\'s allowed hosts', 6)
                status, headers, body = None, {}, why.encode()
            if status in (200, 201):
                try:
                    v = json.loads(body)
                except ValueError:
                    die('YouTube finished the upload but sent no video id', 4)
                out = {'video_id': check_id(v.get('id'), 'the returned id'),
                       'privacy': (v.get('status') or {}).get('privacyStatus')}
                with open(a.out, 'w') as o:
                    json.dump(out, o)
                print(json.dumps(out))
                return
            if status == 308:
                offset, failures = _next_offset(headers), 0
                print(f'{offset * 100 // size}%', file=sys.stderr)
                continue
            if status in (404, 410):
                die('upload URL expired: start again from start-sql', 3)
            if status is not None and status < 500:
                die(f'YouTube refused the upload: HTTP {status} {body[:200].decode("utf-8", "replace")}', 4)
            failures += 1                          # dropped connection or 5xx
            if failures > TRIES:
                die(f'upload failed {TRIES} times in a row ({status or body[:100].decode("utf-8", "replace")}); '
                    'run put again to resume', 5)
            time.sleep(backoff * 2 ** failures)


def queue_sql(a):
    yt = load_yt(a.yt)
    try:
        v = json.load(open(a.video))
    except (OSError, ValueError) as e:
        die(f'{a.video}: {e}')
    vid = check_id(v.get('video_id'), f'{a.video} video_id')
    rel = check_id(a.related, '--related') if a.related else None
    print(f"select public.youtube_queue_add({q(vid)}, '{a.bot}', '{a.date}', {a.post}, {q(a.slug)}, "
          f"{q(a.topic_slug)}, {q(yt['title'].strip())}, {q(rel)});")


def state_sql(a):
    ids = [check_id(i, repr(i)) for i in a.ids]
    print("select public.youtube_video_state(ARRAY[" + ', '.join(q(i) for i in ids) + "]::text[]);")


def live_sql(a):
    print(f"select public.youtube_queue_mark({q(check_id(a.id, repr(a.id)))}, 'public', 'went up public');")


def series_sql(a):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', a.slug):
        die(f'{a.slug!r} is not a topic slug')
    print(f"select public.youtube_series_previous({q(a.slug)});")


def date(s):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):
        raise argparse.ArgumentTypeError('YYYY-MM-DD')
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)

    def post_args(p):
        p.add_argument('--bot', required=True, choices=['outreach', 'teaching'])
        p.add_argument('--date', required=True, type=date)
        p.add_argument('--post', required=True, type=int, choices=range(1, 100), metavar='N')

    p = sub.add_parser('start-sql'); p.add_argument('yt'); p.add_argument('mp4'); post_args(p); p.set_defaults(fn=start_sql)
    p = sub.add_parser('save-url'); p.add_argument('result'); p.add_argument('url_file'); p.set_defaults(fn=save_url)
    p = sub.add_parser('put'); p.add_argument('url_file'); p.add_argument('mp4'); p.add_argument('--out', required=True)
    p.set_defaults(fn=put)
    p = sub.add_parser('queue-sql'); p.add_argument('video'); p.add_argument('yt'); post_args(p)
    p.add_argument('--slug', required=True); p.add_argument('--topic-slug'); p.add_argument('--related')
    p.set_defaults(fn=queue_sql)
    p = sub.add_parser('state-sql'); p.add_argument('ids', nargs='+'); p.set_defaults(fn=state_sql)
    p = sub.add_parser('live-sql'); p.add_argument('id'); p.set_defaults(fn=live_sql)
    p = sub.add_parser('series-sql'); p.add_argument('slug'); p.set_defaults(fn=series_sql)
    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
