"""yt_upload.py: the SQL it prints, and the resumable upload against a local fake of YouTube's upload endpoint."""
import json
import os
import re
import socket
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'yt_upload.py')
MIB = 1024 * 1024


def run(*args, env=None):
    e = dict(os.environ, YT_UPLOAD_BACKOFF='0')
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
    yt = tmp_path / 'yt-1.json'
    yt.write_text(json.dumps({'title': "It's \"8\" km/s \U0001F642 #shorts #physics",
                              'description': 'Line one\n\nthe-memora.com\n\n#a #b #memora',
                              'tags': 'orbits, memora'}))
    mp4 = tmp_path / 'r.mp4'
    mp4.write_bytes(os.urandom(20 * MIB + 12345))
    return tmp_path, yt, mp4


# ── SQL ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_start_sql_quotes_text_intact(files):
    tmp, yt, mp4 = files
    p = run('start-sql', yt, mp4, '--bot', 'outreach', '--date', '2026-12-20', '--post', 1)
    assert p.returncode == 0, p.stderr
    sql = p.stdout.strip()
    assert '\\' not in sql and all(' ' <= c <= '~' for c in sql)
    m = re.fullmatch(r"select public\.youtube_start_upload\((.*)::jsonb, (\d+), 'outreach', '2026-12-20', 1\);", sql)
    assert m, sql
    assert json.loads(unq(m.group(1))) == json.loads(yt.read_text())
    assert int(m.group(2)) == mp4.stat().st_size


def test_start_sql_refuses_angle_brackets(files):
    tmp, yt, mp4 = files
    yt.write_text(json.dumps({'title': 'a <b> c', 'description': 'd', 'tags': 'x'}))
    p = run('start-sql', yt, mp4, '--bot', 'outreach', '--date', '2026-12-20', '--post', 1)
    assert p.returncode == 2 and p.stdout == '' and '<' in p.stderr


def test_start_sql_refuses_a_missing_or_empty_video(files):
    tmp, yt, mp4 = files
    empty = tmp / 'e.mp4'
    empty.write_bytes(b'')
    for f in (tmp / 'nope.mp4', empty):
        p = run('start-sql', yt, f, '--bot', 'teaching', '--date', '2026-12-20', '--post', 2)
        assert p.returncode == 2 and p.stdout == ''


def test_queue_sql_carries_related_and_topic_slug(files):
    tmp, yt, mp4 = files
    v = tmp / 'video.json'
    v.write_text(json.dumps({'video_id': 'abcdefghijk', 'privacy': 'private'}))
    p = run('queue-sql', v, yt, '--bot', 'teaching', '--date', '2026-12-20', '--post', 2, '--slug', 'horn',
            '--topic-slug', 'gabriels-horn', '--related', 'bcdefghijkl')
    assert p.returncode == 0, p.stderr
    assert p.stdout.startswith("select public.youtube_queue_add('abcdefghijk', 'teaching', '2026-12-20', 2, 'horn', "
                               "'gabriels-horn', ")
    assert p.stdout.rstrip().endswith(", 'bcdefghijkl');")
    p = run('queue-sql', v, yt, '--bot', 'outreach', '--date', '2026-12-20', '--post', 1, '--slug', 'r1')
    assert p.stdout.rstrip().endswith(', NULL);') and ", 'r1', NULL, " in p.stdout


def test_live_sql_marks_a_short_that_went_up_public():
    assert run('live-sql', 'abcdefghijk').stdout.strip() == "select public.youtube_queue_mark('abcdefghijk', 'public', 'went up public');"
    assert run('live-sql', "x'y").returncode == 2


def test_queue_sql_refuses_bad_ids(files):
    tmp, yt, mp4 = files
    v = tmp / 'video.json'
    v.write_text(json.dumps({'video_id': "x'; drop"}))
    assert run('queue-sql', v, yt, '--bot', 'outreach', '--date', '2026-12-20', '--post', 1, '--slug', 's').returncode == 2
    v.write_text(json.dumps({'video_id': 'abcdefghijk'}))
    assert run('queue-sql', v, yt, '--bot', 'outreach', '--date', '2026-12-20', '--post', 1, '--slug', 's',
               '--related', 'short').returncode == 2


def test_state_sql(files):
    p = run('state-sql', 'abcdefghijk', 'bcdefghijkl')
    assert p.stdout.strip() == "select public.youtube_video_state(ARRAY['abcdefghijk', 'bcdefghijkl']::text[]);"
    assert run('state-sql', 'bad id').returncode == 2


GOOGLE = 'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status&upload_id=AEM5_x-Y'


def test_save_url_extracts_one_url_and_chmods_600(tmp_path):
    res = tmp_path / 'start.txt'
    res.write_text('[{"youtube_start_upload":"' + GOOGLE + '"}]')
    out = tmp_path / 'url'
    p = run('save-url', res, out)
    assert p.returncode == 0 and p.stdout.strip() == 'saved' and 'upload_id' not in p.stdout + p.stderr
    assert out.read_text().strip() == GOOGLE
    assert oct(out.stat().st_mode & 0o777) == '0o600'
    res.write_text(GOOGLE.replace('&', '\\u0026'))
    assert run('save-url', res, out).returncode == 0 and out.read_text().strip() == GOOGLE


def test_save_url_refuses_none_or_two(tmp_path):
    res, out = tmp_path / 'start.txt', tmp_path / 'url'
    res.write_text('ERROR: youtube_start_upload: already uploaded: abcdefghijk')
    assert run('save-url', res, out).returncode == 2 and not out.exists()
    res.write_text(GOOGLE + ' ' + GOOGLE + 'Z')
    assert run('save-url', res, out).returncode == 2 and not out.exists()


# ── the upload, against a local fake ────────────────────────────────────────────────────────────────────────────────
class Fake:
    def __init__(self):
        self.data = bytearray()
        self.puts = []            # (start, end, total) of each data PUT that arrived whole
        self.auth_seen = False
        self.drop_at_put = None   # drop the connection mid-body on this data PUT number (1-based)
        self.status_on = None     # answer every PUT with this status (e.g. 404)
        self.n_data = 0


def serve(fake):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_PUT(self):
            if self.headers.get('Authorization'):
                fake.auth_seen = True
            if fake.status_on:
                self.send_response(fake.status_on); self.send_header('Content-Length', '0'); self.end_headers(); return
            cr = self.headers.get('Content-Range', '')
            n = int(self.headers.get('Content-Length', '0'))
            m = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', cr)
            if m:
                fake.n_data += 1
                a, b, total = map(int, m.groups())
                if fake.drop_at_put == fake.n_data:
                    self.rfile.read(n // 2)
                    self.connection.shutdown(socket.SHUT_RDWR)
                    self.close_connection = True
                    return
                body = self.rfile.read(n)
                assert a == len(fake.data), (a, len(fake.data))
                fake.data += body
                fake.puts.append((a, b, total))
            else:
                total = int(cr.split('/')[1])
            if len(fake.data) == total:
                out = json.dumps({'id': 'abcdefghijk', 'status': {'privacyStatus': 'private'}}).encode()
                self.send_response(200); self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(out))); self.end_headers(); self.wfile.write(out)
                return
            self.send_response(308)
            if fake.data:
                self.send_header('Range', f'bytes=0-{len(fake.data) - 1}')
            self.send_header('Content-Length', '0'); self.end_headers()

    srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}/upload/youtube/v3/videos?uploadType=resumable&upload_id=T1'


@pytest.fixture
def fake(tmp_path):
    f = Fake()
    srv, url = serve(f)
    (tmp_path / 'url').write_text(url)
    yield f
    srv.shutdown()


def test_put_uploads_in_chunks_and_writes_video_id(files, fake):
    tmp, yt, mp4 = files
    p = run('put', tmp / 'url', mp4, '--out', tmp / 'video.json')
    assert p.returncode == 0, p.stderr
    size = mp4.stat().st_size
    assert bytes(fake.data) == mp4.read_bytes()
    assert fake.puts == [(0, 8 * MIB - 1, size), (8 * MIB, 16 * MIB - 1, size), (16 * MIB, size - 1, size)]
    assert not fake.auth_seen
    assert json.loads((tmp / 'video.json').read_text()) == {'video_id': 'abcdefghijk', 'privacy': 'private'}


def test_put_resumes_from_server_range_after_a_drop(files, fake):
    tmp, yt, mp4 = files
    fake.drop_at_put = 2
    p = run('put', tmp / 'url', mp4, '--out', tmp / 'video.json')
    assert p.returncode == 0, p.stderr
    assert bytes(fake.data) == mp4.read_bytes()
    assert [a for a, b, t in fake.puts] == [0, 8 * MIB, 16 * MIB]


def test_put_expired_url_exits_3_and_writes_nothing(files, fake):
    tmp, yt, mp4 = files
    fake.status_on = 404
    p = run('put', tmp / 'url', mp4, '--out', tmp / 'video.json')
    assert p.returncode == 3 and 'expired' in p.stderr
    assert not (tmp / 'video.json').exists()


def test_put_never_prints_the_url(files, fake):
    tmp, yt, mp4 = files
    fake.drop_at_put = 1
    p = run('put', tmp / 'url', mp4, '--out', tmp / 'video.json')
    assert p.returncode == 0
    assert 'upload_id' not in p.stdout + p.stderr and '127.0.0.1' not in p.stdout + p.stderr


def test_put_refuses_a_url_that_is_not_a_youtube_upload(files, tmp_path):
    tmp, yt, mp4 = files
    (tmp / 'url').write_text('https://example.com/upload?upload_id=1')
    p = run('put', tmp / 'url', mp4, '--out', tmp / 'video.json')
    assert p.returncode == 2 and 'example.com' not in p.stderr


def test_series_sql():
    p = run('series-sql', 'koch-snowflake')
    assert p.returncode == 0 and p.stdout.strip() == "select public.youtube_series_previous('koch-snowflake');"
    assert run('series-sql', "x'; drop table t; --").returncode == 2


def test_put_says_when_the_network_blocks_youtube(files, tmp_path):
    """A proxy that refuses the tunnel (the environment doesn't allow www.googleapis.com) is not a dropped connection."""
    tmp, yt, mp4 = files

    class Refuse(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_CONNECT(self):
            self.send_response(403); self.send_header('Content-Length', '0'); self.end_headers()

    srv = ThreadingHTTPServer(('127.0.0.1', 0), Refuse)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        (tmp / 'url').write_text(GOOGLE)
        proxy = f'http://127.0.0.1:{srv.server_address[1]}'
        p = run('put', tmp / 'url', mp4, '--out', tmp / 'video.json',
                env={'HTTPS_PROXY': proxy, 'https_proxy': proxy, 'NO_PROXY': '', 'no_proxy': ''})
    finally:
        srv.shutdown()
    assert p.returncode == 6 and 'www.googleapis.com' in p.stderr and 'upload_id' not in p.stderr
    assert not (tmp / 'video.json').exists()
