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
                assert json.loads(body) == {'expiresIn': 3600}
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
    assert sorted(json.loads(d['body'])['prefixes']) == [f'{S}.jpg', f'{S}.mp4']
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
