"""ig_post.py: the SQL it prints, and the staging upload/sign/delete against a local fake of Supabase Storage."""
import json
import os
import re
import stat
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'ig_post.py')
S = '3f2b9c1e-8a4d-4c2b-9e7f-1a2b3c4d5e6f'
KEY = 'sb_publishable_TESTKEY123'
CAPTION = "It's \"8\" km/s \u26a1\n\nFalling sideways.\n\nLink in bio.\n\n#physics #memora"


def run(*args, env=None):
    e = dict(os.environ, IG_PUT_BACKOFF='0')
    e.pop('IG_STORAGE_BASE', None)
    e.update(env or {})
    return subprocess.run([sys.executable, SCRIPT, *map(str, args)], capture_output=True, text=True, env=e)


def unq(expr):
    """Evaluate what reel_sql.q() prints: 'text' literals and chr(n), joined by ||, maybe in parentheses."""
    expr = expr.strip()
    if expr.startswith('(') and expr.endswith(')'):
        expr = expr[1:-1]
    out = []
    for tok in re.findall(r"'(?:[^']|'')*'|chr\(\d+\)", expr):
        out.append(chr(int(tok[4:-1])) if tok.startswith('chr(') else tok[1:-1].replace("''", "'"))
    return ''.join(out)


@pytest.fixture
def files(tmp_path):
    cap = tmp_path / 'ig-1.txt'
    cap.write_text(CAPTION + '\n', encoding='utf-8')
    mp4 = tmp_path / 'r.mp4'
    mp4.write_bytes(os.urandom(300_000))
    jpg = tmp_path / 'r-thumbnail.jpg'
    jpg.write_bytes(b'\xff\xd8' + os.urandom(5000))
    key = tmp_path / '.ig-key'
    key.write_text(KEY + '\n')
    return tmp_path, cap, mp4, jpg, key


# ── SQL ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_reserve_sql_quotes_caption_intact(files):
    tmp, cap, *_ = files
    p = run('reserve-sql', '--bot', 'outreach', '--date', '2026-12-21', '--post', 2, '--slug', "orbit's-fall",
            '--caption-file', cap)
    assert p.returncode == 0, p.stderr
    sql = p.stdout.strip()
    assert '\\' not in sql and all(' ' <= c <= '~' for c in sql)
    m = re.fullmatch(r"select public\.instagram_reserve\('outreach', '2026-12-21', 2, (.*), (.*), NULL\);", sql)
    assert m, sql
    assert unq(m.group(1)) == "orbit's-fall"
    assert unq(m.group(2)) == CAPTION


def test_reserve_sql_backlog(files):
    tmp, cap, *_ = files
    p = run('reserve-sql', '--backlog', 'abcdefghijk', '--caption-file', cap)
    assert p.returncode == 0, p.stderr
    m = re.fullmatch(r"select public\.instagram_reserve\(NULL, NULL, NULL, NULL, (.*), 'abcdefghijk'\);",
                     p.stdout.strip())
    assert m and unq(m.group(1)) == CAPTION


@pytest.mark.parametrize('args', [
    ['--bot', 'outreach', '--date', '21-12-2026', '--post', '1', '--slug', 's'],
    ['--bot', 'outreach', '--date', '2026-12-21', '--post', '0', '--slug', 's'],
    ['--bot', 'other', '--date', '2026-12-21', '--post', '1', '--slug', 's'],
    ['--bot', 'outreach', '--date', '2026-12-21', '--post', '1'],
    ['--backlog', 'not-an-id'],
    ['--backlog', 'abcdefghijk', '--bot', 'outreach', '--date', '2026-12-21', '--post', '1', '--slug', 's'],
])
def test_reserve_sql_refuses_bad_input(files, args):
    tmp, cap, *_ = files
    p = run('reserve-sql', *args, '--caption-file', cap)
    assert p.returncode == 2 and p.stdout == ''


@pytest.mark.parametrize('text', ['a <b> c', 'x' * 2201, ' '.join('#t%d' % i for i in range(31)), '  \n'])
def test_reserve_sql_refuses_bad_captions(files, text):
    tmp, cap, *_ = files
    cap.write_text(text)
    p = run('reserve-sql', '--bot', 'teaching', '--date', '2026-12-21', '--post', 1, '--slug', 's', '--caption-file', cap)
    assert p.returncode == 2 and p.stdout == ''
    p = run('reserve-sql', '--bot', 'teaching', '--date', '2026-12-21', '--post', 1, '--slug', 's',
            '--caption-file', tmp / 'missing.txt')
    assert p.returncode == 2 and p.stdout == ''


def test_start_sql_reads_urls_file(tmp_path):
    u = tmp_path / 'urls.json'
    video = f'https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/sign/ig-staging/{S}.mp4?token=a.b-c_d'
    u.write_text(json.dumps({'video_url': video, 'cover_url': None}))
    p = run('start-sql', S, u)
    assert p.returncode == 0, p.stderr
    m = re.fullmatch(rf"select public\.instagram_start\('{S}', (.*), NULL\);", p.stdout.strip())
    assert m and unq(m.group(1)) == video
    u.write_text(json.dumps({'video_url': video.replace(S, '00000000-0000-0000-0000-000000000000'), 'cover_url': None}))
    assert run('start-sql', S, u).returncode == 2


def test_status_publish_fail_sql():
    assert run('status-sql', S).stdout.strip() == f"select public.instagram_status('{S}');"
    assert run('publish-sql', S).stdout.strip() == f"select public.instagram_publish('{S}');"
    p = run('fail-sql', S, '--note', "container ERROR: it's too long")
    m = re.fullmatch(rf"select public\.instagram_mark_failed\('{S}', (.*)\);", p.stdout.strip())
    assert m and unq(m.group(1)) == "container ERROR: it's too long"
    assert run('backlog-fill-sql').stdout.strip() == 'select public.instagram_backlog_fill();'
    assert run('backlog-next-sql', 2).stdout.strip() == 'select public.instagram_backlog_next(2);'
    assert run('backlog-next-sql', 0).returncode == 2
    assert run('leftovers-sql').stdout.strip() == 'select public.instagram_staging_leftovers();'
    assert run('comments-off-sql').returncode == 2          # comments stay on (Armaan, 29 December 2026)


def test_staging_must_be_a_uuid(files):
    tmp, cap, mp4, jpg, key = files
    for bad in ('nope', S.upper(), S + '.mp4', '../' + S):
        for args in (['status-sql', bad], ['publish-sql', bad], ['put', bad, mp4, '--key-file', key, '--out',
                                                                  tmp / 'u.json'], ['delete', bad, '--key-file', key]):
            p = run(*args)
            assert p.returncode == 2 and p.stdout == '', args


# ── Storage ─────────────────────────────────────────────────────────────────────────────────────────────────────────
class Fake:
    def __init__(self):
        self.objects = {}
        self.calls = []
        self.refuse = None        # an HTTP status to answer everything with
        self.fail_first = 0       # answer 503 this many times first


@pytest.fixture
def fake():
    f = Fake()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def _answer(self, status, doc):
            body = json.dumps(doc).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _body(self):
            return self.rfile.read(int(self.headers.get('Content-Length') or 0))

        def _gate(self, body):
            f.calls.append({'method': self.command, 'path': self.path, 'apikey': self.headers.get('apikey'),
                            'auth': self.headers.get('Authorization'), 'type': self.headers.get('Content-Type'),
                            'body': body})
            if f.fail_first:
                f.fail_first -= 1
                self._answer(503, {'error': 'busy'})
                return False
            if f.refuse:
                self._answer(f.refuse, {'statusCode': str(f.refuse), 'error': 'Unauthorized',
                                        'message': 'new row violates row-level security policy'})
                return False
            return True

        def do_POST(self):
            body = self._body()
            if not self._gate(body):
                return
            m = re.fullmatch(r'/storage/v1/object/sign/ig-staging/([^/?]+)', self.path)
            if m:
                assert json.loads(body) == {'expiresIn': f.expires}
                return self._answer(200, {'signedURL': f'/object/sign/ig-staging/{m.group(1)}?token=TOK.{m.group(1)}'})
            m = re.fullmatch(r'/storage/v1/object/ig-staging/([^/?]+)', self.path)
            if m:
                f.objects[m.group(1)] = body
                return self._answer(200, {'Key': f'ig-staging/{m.group(1)}'})
            self._answer(404, {'error': 'not found'})

        def do_DELETE(self):
            body = self._body()
            if not self._gate(body):
                return
            if self.path == '/storage/v1/object/ig-staging':
                gone = [n for n in json.loads(body)['prefixes'] if f.objects.pop(n, None) is not None]
                return self._answer(200, [{'name': n} for n in gone])
            self._answer(404, {'error': 'not found'})

    srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    f.base = f'http://127.0.0.1:{srv.server_address[1]}'
    f.env = {'IG_STORAGE_BASE': f.base}
    f.expires = 3600
    yield f
    srv.shutdown()


def test_put_uploads_both_and_signs(files, fake):
    tmp, cap, mp4, jpg, key = files
    out = tmp / 'urls.json'
    p = run('put', S, mp4, '--cover', jpg, '--key-file', key, '--out', out, env=fake.env)
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip() == 'uploaded'
    assert fake.objects == {f'{S}.mp4': mp4.read_bytes(), f'{S}.jpg': jpg.read_bytes()}
    ups = [c for c in fake.calls if '/sign/' not in c['path']]
    assert {c['type'] for c in ups} == {'video/mp4', 'image/jpeg'}
    assert all(c['apikey'] == KEY and c['auth'] == f'Bearer {KEY}' for c in fake.calls)
    urls = json.loads(out.read_text())
    sign = f'{fake.base}/storage/v1/object/sign/ig-staging/{S}.'
    assert urls['video_url'] == sign + f'mp4?token=TOK.{S}.mp4'
    assert urls['cover_url'] == sign + f'jpg?token=TOK.{S}.jpg'
    assert stat.S_IMODE(out.stat().st_mode) == 0o600


def test_a_reel_that_waits_its_turn_gets_links_for_days(files, fake):
    tmp, cap, mp4, jpg, key = files; fake.expires = 7 * 86400; args = ('put', S, mp4, '--cover', jpg, '--key-file', key, '--out', tmp / 'urls.json')
    p = run(*args, '--days', 7, env=fake.env); assert p.returncode == 0, p.stderr
    assert run(*args, '--days', 8, env=fake.env).returncode == 2


def test_put_without_cover(files, fake):
    tmp, cap, mp4, jpg, key = files
    out = tmp / 'urls.json'
    p = run('put', S, mp4, '--key-file', key, '--out', out, env=fake.env)
    assert p.returncode == 0, p.stderr
    assert json.loads(out.read_text())['cover_url'] is None
    assert list(fake.objects) == [f'{S}.mp4']


def test_put_never_prints_key_or_urls(files, fake):
    tmp, cap, mp4, jpg, key = files
    p = run('put', S, mp4, '--cover', jpg, '--key-file', key, '--out', tmp / 'u.json', env=fake.env)
    fake.refuse = 403
    p2 = run('put', S, mp4, '--key-file', key, '--out', tmp / 'u2.json', env=fake.env)
    for text in (p.stdout + p.stderr, p2.stdout + p2.stderr):
        assert KEY not in text and 'token=' not in text and 'TOK.' not in text


def test_put_refused_exits_4(files, fake):
    tmp, cap, mp4, jpg, key = files
    fake.refuse = 403
    p = run('put', S, mp4, '--key-file', key, '--out', tmp / 'u.json', env=fake.env)
    assert p.returncode == 4 and p.stdout == '' and '403' in p.stderr
    assert not (tmp / 'u.json').exists()


def test_put_retries_then_exits_5(files, fake):
    tmp, cap, mp4, jpg, key = files
    fake.fail_first = 2
    p = run('put', S, mp4, '--key-file', key, '--out', tmp / 'u.json', env=fake.env)
    assert p.returncode == 0, p.stderr                 # two 503s, then it went through
    fake.fail_first = 100
    p = run('put', S, mp4, '--key-file', key, '--out', tmp / 'u2.json', env=fake.env)
    assert p.returncode == 5 and p.stdout == ''
    assert not (tmp / 'u2.json').exists()


def test_put_proxy_block_exits_6(files):
    tmp, cap, mp4, jpg, key = files

    class Refuse(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_CONNECT(self):
            self.send_response(403); self.send_header('Content-Length', '0'); self.end_headers()

    srv = ThreadingHTTPServer(('127.0.0.1', 0), Refuse)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        proxy = f'http://127.0.0.1:{srv.server_address[1]}'
        p = run('put', S, mp4, '--key-file', key, '--out', tmp / 'u.json',
                env={'HTTPS_PROXY': proxy, 'https_proxy': proxy, 'NO_PROXY': '', 'no_proxy': ''})
    finally:
        srv.shutdown()
    assert p.returncode == 6 and 'dtyiuknezuzqohdxicbg.supabase.co' in p.stderr and KEY not in p.stderr


def test_delete_removes_both(files, fake):
    tmp, cap, mp4, jpg, key = files
    assert run('put', S, mp4, '--cover', jpg, '--key-file', key, '--out', tmp / 'u.json', env=fake.env).returncode == 0
    p = run('delete', S, '--key-file', key, env=fake.env)
    assert p.returncode == 0 and p.stdout.strip() == 'deleted', p.stderr
    assert fake.objects == {}
    d = [c for c in fake.calls if c['method'] == 'DELETE'][-1]
    assert {f'{S}.jpg', f'{S}.mp4'} <= set(json.loads(d['body'])['prefixes'])
    # nothing left (or no cover) is fine too
    assert run('delete', S, '--key-file', key, env=fake.env).returncode == 0


def test_delete_refused_exits_4(files, fake):
    tmp, cap, mp4, jpg, key = files
    fake.refuse = 401
    p = run('delete', S, '--key-file', key, env=fake.env)
    assert p.returncode == 4 and p.stdout == ''


def test_refuses_foreign_storage_base(files):
    tmp, cap, mp4, jpg, key = files
    for base in ('https://example.com', 'http://dtyiuknezuzqohdxicbg.supabase.co', 'http://10.0.0.1:80'):
        p = run('put', S, mp4, '--key-file', key, '--out', tmp / 'u.json', env={'IG_STORAGE_BASE': base})
        assert p.returncode == 2 and p.stdout == '', base


def test_refuses_a_bad_key_file(files, fake):
    tmp, cap, mp4, jpg, key = files
    key.write_text('')
    p = run('put', S, mp4, '--key-file', key, '--out', tmp / 'u.json', env=fake.env)
    assert p.returncode == 2 and fake.calls == []


# ── carousels and single images (learning bot) ──────────────────────────────────────────────────────────────────────
import shutil as _shutil
import struct
import zipfile

needs_ffmpeg = pytest.mark.skipif(not _shutil.which('ffmpeg'), reason='no ffmpeg')


def png(path, w, h):
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', f'color=c=navy:s={w}x{h}',
                    '-frames:v', '1', str(path)], check=True)
    return path


def jpeg_size(data):
    """(width, height) from a JPEG's SOF marker."""
    assert data[:2] == b'\xff\xd8', 'not a JPEG'
    i = 2
    while i < len(data):
        marker, length = data[i + 1], struct.unpack('>H', data[i + 2:i + 4])[0]
        if 0xC0 <= marker <= 0xC3:
            h, w = struct.unpack('>HH', data[i + 5:i + 9])
            return w, h
        i += 2 + length
    raise AssertionError('no SOF')


@pytest.fixture
def slides(tmp_path):
    """A carousel zip like deliver.py's (01.png … in posting order), written out of order, each slide its own size."""
    sizes = {'01.png': (1080, 1350), '02.png': (1080, 1080), '03.png': (1080, 566)}
    z = tmp_path / 'post-carousel.zip'
    with zipfile.ZipFile(z, 'w') as zf:
        for name in ('03.png', '01.png', '02.png'):
            zf.write(png(tmp_path / name, *sizes[name]), name)
    return z, sizes


def test_reserve_sql_kinds(files):
    tmp, cap, *_ = files
    base = ['reserve-sql', '--bot', 'teaching', '--date', '2026-12-21', '--post', 2, '--slug', 's', '--caption-file', cap]
    assert run(*base).stdout.strip().endswith(', NULL);')
    assert run(*base, '--kind', 'reel').stdout.strip().endswith(', NULL);')
    for k in ('carousel', 'image'):
        assert run(*base, '--kind', k).stdout.strip().endswith(f", NULL, '{k}');")
    assert run(*base, '--kind', 'story').returncode == 2
    p = run('reserve-sql', '--backlog', 'abcdefghijk', '--kind', 'carousel', '--caption-file', cap)
    assert p.returncode == 2 and p.stdout == ''


@needs_ffmpeg
def test_put_photos_carousel_from_zip(files, fake, slides):
    tmp, cap, mp4, jpg, key = files
    z, sizes = slides
    out = tmp / 'urls.json'
    p = run('put-photos', S, '--zip', z, '--key-file', key, '--out', out, env=fake.env)
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip() == 'uploaded'
    assert sorted(fake.objects) == [f'{S}-01.jpg', f'{S}-02.jpg', f'{S}-03.jpg']
    for i, name in enumerate(('01.png', '02.png', '03.png'), 1):
        assert jpeg_size(fake.objects[f'{S}-{i:02d}.jpg']) == sizes[name]      # posting order kept, now JPEG
    ups = [c for c in fake.calls if '/sign/' not in c['path']]
    assert {c['type'] for c in ups} == {'image/jpeg'}
    urls = json.loads(out.read_text())['image_urls']
    assert urls == [f'{fake.base}/storage/v1/object/sign/ig-staging/{S}-{i:02d}.jpg?token=TOK.{S}-{i:02d}.jpg'
                    for i in (1, 2, 3)]
    assert stat.S_IMODE(out.stat().st_mode) == 0o600
    assert 'token=' not in p.stdout + p.stderr and KEY not in p.stdout + p.stderr


@needs_ffmpeg
def test_put_photos_single_image(files, fake, tmp_path):
    tmp, cap, mp4, jpg, key = files
    img = png(tmp_path / 'post-image.png', 1080, 1350)
    out = tmp / 'urls.json'
    assert run('put-photos', S, '--image', img, '--key-file', key, '--out', out, env=fake.env).returncode == 0
    assert list(fake.objects) == [f'{S}-01.jpg'] and jpeg_size(fake.objects[f'{S}-01.jpg']) == (1080, 1350)
    assert len(json.loads(out.read_text())['image_urls']) == 1


def test_put_photos_sends_a_jpeg_as_it_is(files, fake):
    tmp, cap, mp4, jpg, key = files
    assert run('put-photos', S, '--image', jpg, '--key-file', key, '--out', tmp / 'u.json', env=fake.env).returncode == 0
    assert fake.objects == {f'{S}-01.jpg': jpg.read_bytes()}


@needs_ffmpeg
def test_put_photos_refuses_bad_input(files, fake, tmp_path):
    tmp, cap, mp4, jpg, key = files
    one = tmp_path / 'one.zip'
    with zipfile.ZipFile(one, 'w') as zf:
        zf.write(png(tmp_path / 'a.png', 100, 100), '01.png')
    eleven = tmp_path / 'eleven.zip'
    with zipfile.ZipFile(eleven, 'w') as zf:
        for i in range(1, 12):
            zf.write(tmp_path / 'a.png', f'{i:02d}.png')
    empty = tmp_path / 'empty.zip'
    with zipfile.ZipFile(empty, 'w') as zf:
        zf.writestr('readme.txt', 'x')
    for args in (['--zip', one], ['--zip', eleven], ['--zip', empty], ['--zip', tmp_path / 'missing.zip'],
                 ['--image', tmp_path / 'missing.png'], ['--zip', one, '--image', jpg], []):
        p = run('put-photos', S, *args, '--key-file', key, '--out', tmp / 'u.json', env=fake.env)
        assert p.returncode == 2 and p.stdout == '', args
    assert fake.calls == []


def test_start_photos_sql(tmp_path):
    u = tmp_path / 'urls.json'
    base = f'https://dtyiuknezuzqohdxicbg.supabase.co/storage/v1/object/sign/ig-staging/{S}'
    urls = [f'{base}-{i:02d}.jpg?token=t.{i}' for i in (1, 2)]
    u.write_text(json.dumps({'image_urls': urls}))
    p = run('start-photos-sql', S, u)
    assert p.returncode == 0, p.stderr
    m = re.fullmatch(rf"select public\.instagram_start_photos\('{S}', ARRAY\[(.*), (.*)\]::text\[\]\);", p.stdout.strip())
    assert m and [unq(m.group(1)), unq(m.group(2))] == urls
    u.write_text(json.dumps({'image_urls': [urls[1], urls[0]]}))
    assert run('start-photos-sql', S, u).returncode == 2
    u.write_text(json.dumps({'video_url': 'x'}))
    assert run('start-photos-sql', S, u).returncode == 2


def test_delete_removes_photos_too(files, fake):
    tmp, cap, mp4, jpg, key = files
    assert run('put-photos', S, '--image', jpg, '--key-file', key, '--out', tmp / 'u.json', env=fake.env).returncode == 0
    assert run('delete', S, '--key-file', key, env=fake.env).returncode == 0
    assert fake.objects == {}
    prefixes = json.loads([c for c in fake.calls if c['method'] == 'DELETE'][-1]['body'])['prefixes']
    assert set(prefixes) == {f'{S}.mp4', f'{S}.jpg'} | {f'{S}-{i:02d}.jpg' for i in range(1, 11)}


# ── outreach image posts, posted from their drafts ───────────────────────────────────────────────────────────────────
D = '0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d'


def test_draft_sql():
    p = run('reserve-draft-sql', '--draft', D, '--date', '2026-12-21', '--post', 3)
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip() == f"select public.instagram_reserve_draft('{D}', '2026-12-21', 3);"
    assert run('start-draft-sql', S).stdout.strip() == f"select public.instagram_start_draft('{S}');"


@pytest.mark.parametrize('args', [
    ['--draft', D.upper(), '--date', '2026-12-21', '--post', '1'],
    ['--draft', D[:-1], '--date', '2026-12-21', '--post', '1'],
    ['--draft', D, '--date', '21-12-2026', '--post', '1'],
    ['--draft', D, '--date', '2026-12-21', '--post', '0'],
    ['--draft', D, '--date', '2026-12-21'],
])
def test_reserve_draft_sql_refuses(args):
    p = run('reserve-draft-sql', *args)
    assert p.returncode == 2 and p.stdout == ''


def test_start_draft_sql_refuses_a_bad_staging_name():
    p = run('start-draft-sql', 'nope')
    assert p.returncode == 2 and p.stdout == ''
