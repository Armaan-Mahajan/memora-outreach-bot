#!/usr/bin/env python3
"""
Post an approved reel, carousel or single image to Instagram (@get_memora) (docs/superpowers/specs/2026-12-21-instagram-autopost-design.md).
Like yt_upload.py, the *-sql commands only print SQL: run it with the Supabase connector (execute_sql). The Instagram
token never leaves the database. This script only moves bytes: it puts the MP4 (and the cover) in the private ig-staging
bucket with the project's publishable key, which the bucket's policies let touch only the files of an open reservation,
and hands the database 1-hour signed URLs for Instagram to fetch.

  ig_post.py reserve-sql --bot outreach|teaching --date YYYY-MM-DD --post N --slug S [--kind reel|carousel|image]
      --caption-file F
  ig_post.py reserve-sql --backlog VIDEO_ID --caption-file F
      prints `select public.instagram_reserve(...)` -> the staging name (a uuid). The database refuses a post that isn't
      approved, is already on Instagram, or is still processing from an earlier try.
  ig_post.py put STAGING MP4 [--cover JPG] --key-file K --out URLS_JSON
      uploads <STAGING>.mp4 (and .jpg), signs each for 1 hour and writes {"video_url", "cover_url"} to URLS_JSON
      (mode 600). Prints only "uploaded". Exit 4: Storage refused (no open reservation, wrong key). Exit 5: it kept
      failing (5 tries). Exit 6: the environment's network doesn't allow the Supabase host.
  ig_post.py put-photos STAGING (--zip ZIP | --image FILE) --key-file K --out URLS_JSON
      a carousel's slides (the .png/.jpg files in ZIP, in name order, 2-10) or one image: each becomes a JPEG (ffmpeg),
      is uploaded as <STAGING>-01.jpg, -02.jpg ... and signed for 1 hour; writes {"image_urls": [...]} (mode 600).
      Prints only "uploaded". Exits as put.
  ig_post.py start-sql STAGING URLS_JSON     prints `select public.instagram_start(...)` -> the container id (reels)
  ig_post.py start-photos-sql STAGING URLS_JSON
      prints `select public.instagram_start_photos(...)` -> the container id (carousels and images; no AI label)
  ig_post.py reserve-draft-sql --draft UUID --date YYYY-MM-DD --post N
      prints `select public.instagram_reserve_draft(...)` -> the staging name, or 'dropped' (outreach image posts:
      the caption and the images come from the approved draft in outreach_drafts)
  ig_post.py start-draft-sql STAGING         prints `select public.instagram_start_draft(...)` -> the container id
  ig_post.py status-sql STAGING              prints `select public.instagram_status(...)` -> {status_code, status}
  ig_post.py publish-sql STAGING             prints `select public.instagram_publish(...)` -> {media_id, permalink}
  ig_post.py fail-sql STAGING --note TEXT    prints `select public.instagram_mark_failed(...)`
  ig_post.py delete STAGING --key-file K     deletes every staged file of the post (missing ones are fine).
      Prints "deleted".
      Exit 4/5/6 as put.
  ig_post.py backlog-fill-sql | backlog-next-sql N | leftovers-sql
  ig_post.py comments-off-sql                prints `select public.instagram_comments_off_all();`: comments off on
      every post on the account (publish already does it for each new post)

IG_STORAGE_BASE overrides the Storage host (tests only: http://127.0.0.1:<port>). Never prints the key or a signed URL
(start-sql's SQL carries the URLs, which is what execute_sql needs).
Exit 2: bad input (nothing printed on stdout).
"""
import argparse
import http.client
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reel_sql import q  # noqa: E402  the repo's quoting: printable ASCII, chr() for the rest

BUCKET = 'ig-staging'
REAL_BASE = 'https://dtyiuknezuzqohdxicbg.supabase.co'
STAGING = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
VIDEO_ID = re.compile(r'^[A-Za-z0-9_-]{11}$')
SIGN_PATH = re.compile(r'^/object/sign/ig-staging/[0-9a-f-]{36}(-(0[1-9]|10))?\.(mp4|jpg)\?token=[A-Za-z0-9._~%-]+$')
TRIES = 5
EXPIRES = 3600
IMAGE_MAX = 8 * 1024 * 1024  # Instagram's limit for a JPEG


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def staging(s):
    if not STAGING.match(s):
        raise argparse.ArgumentTypeError('not a staging name (a lowercase uuid)')
    return s


def date(s):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):
        raise argparse.ArgumentTypeError('YYYY-MM-DD')
    return s


def read_caption(path):
    try:
        cap = open(path, encoding='utf-8').read().strip()
    except OSError as e:
        die(f'{path}: {e.strerror}')
    if not cap:
        die(f'{path}: the caption is empty')
    if len(cap) > 2200:
        die(f'{path}: the caption is {len(cap)} characters, Instagram allows 2,200')
    tags = len(re.findall(r'#\w+', cap))
    if tags > 30:
        die(f'{path}: {tags} hashtags, Instagram allows 30')
    if '<' in cap or '>' in cap:
        die(f'{path}: the caption has < or >')
    return cap


# ── SQL ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def reserve_sql(a):
    cap = read_caption(a.caption_file)
    if a.backlog:
        if any((a.bot, a.date, a.post, a.slug)):
            die('--backlog takes no --bot/--date/--post/--slug')
        if not VIDEO_ID.match(a.backlog):
            die('--backlog is not a YouTube video id')
        if a.kind != 'reel':
            die('the backlog is reels only')
        print(f"select public.instagram_reserve(NULL, NULL, NULL, NULL, {q(cap)}, {q(a.backlog)});")
        return
    if not (a.bot and a.date and a.post and a.slug):
        die('a new post needs --bot, --date, --post and --slug (or --backlog VIDEO_ID)')
    kind = '' if a.kind == 'reel' else f", '{a.kind}'"
    print(f"select public.instagram_reserve('{a.bot}', '{a.date}', {a.post}, {q(a.slug)}, {q(cap)}, NULL{kind});")


def read_urls(path):
    try:
        return json.load(open(path))
    except (OSError, ValueError) as e:
        die(f'{path}: {e}')


def start_sql(a):
    u = read_urls(a.urls)
    video, cover = u.get('video_url'), u.get('cover_url')
    if not isinstance(video, str) or f'/ig-staging/{a.staging}.mp4?token=' not in video:
        die(f'{a.urls}: video_url is not this post\'s signed URL')
    if cover is not None and (not isinstance(cover, str) or f'/ig-staging/{a.staging}.jpg?token=' not in cover):
        die(f'{a.urls}: cover_url is not this post\'s signed URL')
    print(f"select public.instagram_start('{a.staging}', {q(video)}, {q(cover)});")


def start_photos_sql(a):
    u = read_urls(a.urls)
    urls = u.get('image_urls') if isinstance(u, dict) else None
    if not isinstance(urls, list) or not 1 <= len(urls) <= 10:
        die(f'{a.urls}: no image_urls (1 to 10)')
    for i, u in enumerate(urls, 1):
        if not isinstance(u, str) or f'/ig-staging/{a.staging}-{i:02d}.jpg?token=' not in u:
            die(f'{a.urls}: image {i} is not this post\'s signed URL for slide {i:02d}')
    print(f"select public.instagram_start_photos('{a.staging}', ARRAY[{', '.join(q(u) for u in urls)}]::text[]);")


def simple_sql(fn):
    def go(a):
        print(f"select public.{fn}('{a.staging}');")
    return go


def fail_sql(a):
    print(f"select public.instagram_mark_failed('{a.staging}', {q(a.note)});")


def backlog_next_sql(a):
    print(f"select public.instagram_backlog_next({a.n});")


# ── Storage ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def storage_base():
    base = os.environ.get('IG_STORAGE_BASE', REAL_BASE).rstrip('/')
    if base == REAL_BASE or re.fullmatch(r'http://127\.0\.0\.1:\d{1,5}', base):
        return base
    die('IG_STORAGE_BASE must be the memora-outreach project (or a local test server)')


def read_key(path):
    try:
        key = open(path, encoding='utf-8').read().strip()
    except OSError as e:
        die(f'{path}: {e.strerror}')
    if not re.fullmatch(r'[A-Za-z0-9._-]{20,}', key):
        die(f'{path}: not a publishable key')
    return key


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _opener():
    ctx = ssl.create_default_context()
    ca = os.environ.get('SSL_CERT_FILE')
    if ca and os.path.exists(ca):
        ctx.load_verify_locations(ca)
    return urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=ctx))


class Storage:
    def __init__(self, key):
        self.base, self.key, self.opener = storage_base(), key, _opener()
        self.backoff = float(os.environ.get('IG_PUT_BACKOFF', '1'))

    def _clean(self, text):
        return text.replace(self.key, '***')

    def call(self, method, path, data, ctype, what):
        """One Storage request, retried on a drop or a 5xx. Returns (status, body) for a 2xx; exits otherwise."""
        failures = 0
        while True:
            req = urllib.request.Request(self.base + path, data=data, method=method)
            req.add_header('apikey', self.key)
            req.add_header('Authorization', 'Bearer ' + self.key)
            req.add_header('Content-Type', ctype)
            try:
                with self.opener.open(req, timeout=300) as r:
                    status, body = r.status, r.read()
            except urllib.error.HTTPError as e:
                status, body = e.code, e.read()
            except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
                why = str(getattr(e, 'reason', e) or type(e).__name__)
                if 'Tunnel connection failed' in why:
                    host = urllib.parse.urlsplit(self.base).hostname
                    die(f'the network blocks {host} ({why}): add it to the environment\'s allowed hosts', 6)
                status, body = None, why.encode()
            if status is not None and 200 <= status < 300:
                return status, body
            text = self._clean(body[:200].decode('utf-8', 'replace'))
            if status is not None and status < 500:
                # an object already there is ours: only this reservation may write that name
                if what.startswith('upload') and ('"409"' in text or status == 409) and 'Duplicate' in text:
                    return status, body
                die(f'Storage refused the {what}: HTTP {status} {text}', 4)
            failures += 1
            if failures >= TRIES:
                die(f'the {what} failed {TRIES} times in a row ({status or text})', 5)
            time.sleep(self.backoff * 2 ** failures)

    def upload(self, name, path, ctype):
        try:
            data = open(path, 'rb').read()
        except OSError as e:
            die(f'{path}: {e.strerror}')
        if not data:
            die(f'{path}: empty file')
        if len(data) > 50 * 1024 * 1024:
            die(f'{path}: {len(data)} bytes, the staging bucket takes 50 MB')
        self.call('POST', f'/storage/v1/object/{BUCKET}/{name}', data, ctype, f'upload of {name}')

    def sign(self, name):
        _, body = self.call('POST', f'/storage/v1/object/sign/{BUCKET}/{name}',
                            json.dumps({'expiresIn': EXPIRES}).encode(), 'application/json', f'signing of {name}')
        try:
            path = json.loads(body).get('signedURL') or ''
        except ValueError:
            path = ''
        if path.startswith('/storage/v1'):
            path = path[len('/storage/v1'):]
        if not SIGN_PATH.match(path) or f'/{name}?' not in path:
            die(f'Storage sent no signed URL for {name}', 4)
        return self.base + '/storage/v1' + path


def put(a):
    key = read_key(a.key_file)
    st = Storage(key)
    st.upload(f'{a.staging}.mp4', a.mp4, 'video/mp4')
    if a.cover:
        st.upload(f'{a.staging}.jpg', a.cover, 'image/jpeg')
    urls = {'video_url': st.sign(f'{a.staging}.mp4'), 'cover_url': st.sign(f'{a.staging}.jpg') if a.cover else None}
    fd = os.open(a.out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump(urls, f)
    os.chmod(a.out, 0o600)
    print('uploaded')


def as_jpeg(src, dst):
    """Copy a JPEG as it is; anything else becomes one with ffmpeg. Returns dst."""
    try:
        head = open(src, 'rb').read(2)
    except OSError as e:
        die(f'{src}: {e.strerror}')
    if head == b'\xff\xd8':
        shutil.copyfile(src, dst)
    else:
        if not shutil.which('ffmpeg'):
            die('ffmpeg is not installed')
        p = subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', src, '-frames:v', '1',
                            '-q:v', '2', dst], capture_output=True, text=True)
        if p.returncode or not os.path.exists(dst):
            die(f'{os.path.basename(src)}: ffmpeg could not make a JPEG ({p.stderr.strip()[:200]})')
    size = os.path.getsize(dst)
    if not size:
        die(f'{os.path.basename(src)}: empty')
    if size > IMAGE_MAX:
        die(f'{os.path.basename(src)}: {size} bytes as a JPEG, Instagram takes 8 MB')
    return dst


def slides_from_zip(path, tmp):
    """The zip's images in name order, written out under names of our own (never the member's path)."""
    try:
        zf = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as e:
        die(f'{path}: {e}')
    with zf:
        names = sorted(n for n in zf.namelist()
                       if not n.endswith('/') and not n.startswith('__MACOSX/')
                       and not os.path.basename(n).startswith('.')
                       and re.search(r'\.(png|jpe?g)$', n, re.I))
        if not 2 <= len(names) <= 10:
            die(f'{path}: {len(names)} slides, a carousel takes 2 to 10')
        out = []
        for i, n in enumerate(names, 1):
            raw = os.path.join(tmp, f'raw-{i:02d}{os.path.splitext(n)[1].lower()}')
            with zf.open(n) as src, open(raw, 'wb') as dst:
                shutil.copyfileobj(src, dst)
            out.append(raw)
    return out


def put_photos(a):
    key = read_key(a.key_file)
    with tempfile.TemporaryDirectory() as tmp:
        if a.zip:
            raws = slides_from_zip(a.zip, tmp)
        else:
            if not os.path.isfile(a.image):
                die(f'{a.image}: no such file')
            raws = [a.image]
        jpgs = [as_jpeg(r, os.path.join(tmp, f'{i:02d}.jpg')) for i, r in enumerate(raws, 1)]
        st = Storage(key)
        names = [f'{a.staging}-{i:02d}.jpg' for i in range(1, len(jpgs) + 1)]
        for name, jpg in zip(names, jpgs):
            st.upload(name, jpg, 'image/jpeg')
        urls = {'image_urls': [st.sign(n) for n in names]}
    fd = os.open(a.out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump(urls, f)
    os.chmod(a.out, 0o600)
    print('uploaded')


def delete(a):
    st = Storage(read_key(a.key_file))
    st.call('DELETE', f'/storage/v1/object/{BUCKET}',
            json.dumps({'prefixes': [f'{a.staging}.mp4', f'{a.staging}.jpg']
                        + [f'{a.staging}-{i:02d}.jpg' for i in range(1, 11)]}).encode(), 'application/json',
            f'delete of {a.staging}')
    print('deleted')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('reserve-sql')
    p.add_argument('--bot', choices=['outreach', 'teaching'])
    p.add_argument('--date', type=date)
    p.add_argument('--post', type=int, choices=range(1, 100), metavar='N')
    p.add_argument('--slug')
    p.add_argument('--backlog', metavar='VIDEO_ID')
    p.add_argument('--kind', choices=['reel', 'carousel', 'image'], default='reel')
    p.add_argument('--caption-file', required=True)
    p.set_defaults(fn=reserve_sql)

    p = sub.add_parser('put'); p.add_argument('staging', type=staging); p.add_argument('mp4')
    p.add_argument('--cover'); p.add_argument('--key-file', required=True); p.add_argument('--out', required=True)
    p.set_defaults(fn=put)
    p = sub.add_parser('put-photos'); p.add_argument('staging', type=staging)
    g = p.add_mutually_exclusive_group(required=True); g.add_argument('--zip'); g.add_argument('--image')
    p.add_argument('--key-file', required=True); p.add_argument('--out', required=True)
    p.set_defaults(fn=put_photos)
    p = sub.add_parser('delete'); p.add_argument('staging', type=staging); p.add_argument('--key-file', required=True)
    p.set_defaults(fn=delete)

    p = sub.add_parser('start-sql'); p.add_argument('staging', type=staging); p.add_argument('urls')
    p.set_defaults(fn=start_sql)
    p = sub.add_parser('start-photos-sql'); p.add_argument('staging', type=staging); p.add_argument('urls')
    p.set_defaults(fn=start_photos_sql)
    p = sub.add_parser('reserve-draft-sql')
    p.add_argument('--draft', type=staging, required=True, metavar='UUID')
    p.add_argument('--date', type=date, required=True)
    p.add_argument('--post', type=int, choices=range(1, 100), metavar='N', required=True)
    p.set_defaults(fn=lambda a: print(f"select public.instagram_reserve_draft('{a.draft}', '{a.date}', {a.post});"))
    p = sub.add_parser('start-draft-sql'); p.add_argument('staging', type=staging)
    p.set_defaults(fn=simple_sql('instagram_start_draft'))
    for cmd, fn in (('status-sql', 'instagram_status'), ('publish-sql', 'instagram_publish')):
        p = sub.add_parser(cmd); p.add_argument('staging', type=staging); p.set_defaults(fn=simple_sql(fn))
    p = sub.add_parser('fail-sql'); p.add_argument('staging', type=staging); p.add_argument('--note', required=True)
    p.set_defaults(fn=fail_sql)

    p = sub.add_parser('backlog-fill-sql'); p.set_defaults(fn=lambda a: print('select public.instagram_backlog_fill();'))
    p = sub.add_parser('backlog-next-sql'); p.add_argument('n', type=int, choices=range(1, 11), metavar='N')
    p.set_defaults(fn=backlog_next_sql)
    p = sub.add_parser('leftovers-sql')
    p.set_defaults(fn=lambda a: print('select public.instagram_staging_leftovers();'))
    p = sub.add_parser('comments-off-sql')
    p.set_defaults(fn=lambda a: print('select public.instagram_comments_off_all();'))

    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
