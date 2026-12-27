#!/usr/bin/env python3
"""run.py COMMAND WORK …: what plan.sh does with the files of a run.
  print WORK SLUG       everything the finished reel is made from, in one short print: the same print, nothing to make again
  sheet WORK SLUG       check/<slug>/sheet-1.jpg … and lines.txt: what to look at before the drawing starts
  verify WORK SLUG      is the finished reel what Instagram and YouTube take? size, length, sound, cover, slides
  deliver WORK DATE     out/deliver/, a sheet of each finished reel in out/, and out/summary.json
  status WORK           where every phase and every reel stands"""
import hashlib, json, os, re, shutil, subprocess, sys, time, zipfile
from pathlib import Path
REELS = Path(__file__).resolve().parents[1]; RM = REELS / 'remotion'; sys.path.insert(0, str(REELS / 'plan'))
from tone import tone_of
MB = 1024 * 1024; LIMIT = 50 * MB             # what the bucket takes that Instagram fetches the reel from (ig_post.py)
read = lambda p, other=None: json.loads(p.read_text()) if p.exists() else other
text = lambda p: p.read_text().strip() if p.exists() else ''
plans = lambda work: {p.parent.name: read(p) for p in sorted((work / 'plans').glob('*/plan.json'))}
number = lambda slug, other: int(m[1]) if (m := re.match(r'r(\d+)-', slug)) else other


def print_of(slug):
    h = hashlib.sha1(); own = [f for f in sorted((RM / 'src/reels' / slug).rglob('*')) if f.is_file()]
    for f in [*own, *sorted((RM / 'src/scene').glob('*.ts*')), *sorted((RM / 'src/words').glob('*.ts*')), RM / 'tools/grade.txt', REELS / 'sound/sound.py']: h.update(f.name.encode() + f.read_bytes())
    for f in [RM / 'public/reels' / slug / 'clip.mp4', *sorted((REELS / 'sound').rglob('*.json'))]: h.update(f'{f.name} {f.stat().st_size}'.encode() if f.exists() else b'-')
    return h.hexdigest()[:16]


def grid(files, cols, w, h, out, names=None):
    """small pictures side by side, each with a line above it"""
    from PIL import Image, ImageDraw, ImageFont
    top = 26 if names else 0; S = Image.new('RGB', (cols * w, -(-len(files) // cols) * (h + top)), '#111'); d = ImageDraw.Draw(S); font = ImageFont.load_default(16)
    for i, f in enumerate(files):
        x, y = i % cols * w, i // cols * (h + top); S.paste(Image.open(f).convert('RGB').resize((w, h)), (x, y + top))
        if names: d.text((x + 6, y + 4), names[i], fill='#ffd27a', font=font)
    S.save(out, quality=86)


def sheet(work, slug):
    R = read(RM / 'src/reels' / slug / 'resolved.json'); made, c = work / 'draw' / slug, work / 'check' / slug; times = read(made / 'look/times.json'); names = sorted(times); out = []
    for i in range(0, len(names), 18): grid([made / 'words' / n for n in names[i:i + 18]], 6, 270, 480, c / f'sheet-{i // 18 + 1}.jpg', [f'{re.sub(r"-[0-9]+[.]jpg$", "", n)}  {times[n]:.1f} s' for n in names[i:i + 18]])
    words = [(w['s'], w['w']) for l in R['lines'] for w in l['words']]
    for s in R['shots']: said = ' '.join(w for t, w in words if s['at'] <= t < s['end']); out.append(f'{s["id"]:<16}{s["at"]:5.1f} to {s["end"]:4.1f} s  {s["place"]:<9} {f"“{said}”" if said else "(nothing said)"}')
    if R.get('app'): out.append(f'{"app window":<16}{R["app"]["at"]:5.1f} to {R["app"]["end"]:4.1f} s')
    (c / 'lines.txt').write_text('\n'.join(out) + '\n'); print('\n'.join(out))


def streams(f):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(f)], capture_output=True, text=True); j = json.loads(r.stdout or '{}'); by = {s['codec_type']: s for s in j.get('streams', [])}
    return by.get('video', {}), by.get('audio', {}), float(j.get('format', {}).get('duration', 0))


def verify(work, slug):
    from PIL import Image
    d, p = work / 'draw' / slug, []; f = d / 'reel.mp4'; R = read(RM / 'src/reels' / slug / 'resolved.json')
    if not f.exists(): return ['there is no finished reel']
    v, a, dur = streams(f)
    if (v.get('codec_name'), v.get('width'), v.get('height'), v.get('pix_fmt'), v.get('r_frame_rate')) != ('h264', 1080, 1920, 'yuv420p', '30/1'): p.append(f'the picture is {v.get("codec_name")} {v.get("width")} x {v.get("height")} {v.get("pix_fmt")} at {v.get("r_frame_rate")}, not h264 1080 x 1920 yuv420p at 30')
    if (a.get('codec_name'), a.get('sample_rate')) != ('aac', '48000'): p.append(f'the sound is {a.get("codec_name")} at {a.get("sample_rate")}, not aac at 48000')
    if abs(dur - R['dur']) > .1: p.append(f'it lasts {dur:.2f} s, the plan says {R["dur"]:.2f}')
    if f.stat().st_size >= LIMIT: p.append(f'it weighs {f.stat().st_size / MB:.0f} MB, {LIMIT / MB:.0f} at most')
    e = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(f), '-af', 'ebur128=peak=true', '-vf', 'fps=1,blackdetect=d=1:pix_th=0.05:pic_th=0.995', '-f', 'null', '-'], capture_output=True, text=True).stderr
    loud, peak = (float(m[-1]) if (m := re.findall(rx, e)) else -99. for rx in (r'I:\s+(-?[\d.]+) LUFS', r'Peak:\s+(-?[\d.]+) dBFS'))
    if not -16 <= loud <= -13: p.append(f'it is {loud:.1f} LUFS loud, about -14 is right')
    if peak > -.5: p.append(f'the sound clips (peak {peak:.1f} dB)')
    if 'black_start' in e: p.append('the picture is black for a second or more')
    for g, size in [(d / 'cover.jpg', (1080, 1920)), *((g, (1080, 1350)) for g in sorted((d / 'carousel').glob('*.jpg')))]:
        if not g.exists(): p.append(f'{g.name} is missing'); continue
        if Image.open(g).size != size or g.stat().st_size >= 8 * MB: p.append(f'{g.name} is {Image.open(g).size} and {g.stat().st_size / MB:.1f} MB, not {size} under 8 MB')
    n = len(list((d / 'carousel').glob('*.jpg'))); want = len(R['slides']) + 2 if R['slides'] else 0
    if n != want: p.append(f'the carousel has {n} slides, not {want}')
    return p


CLOSER = 'The Memora logo with the words To learn more, sign up today, and the address the-memora.com.'
plain = lambda t: re.sub(r'\s+', ' ', re.sub(r'\[[^\[\]\n]{1,40}\]', ' ', t.replace('*', ''))).strip()      # what was said, without its marks


def timeline(p, R):
    """when each line was said and each shot shown, for the database: memora-improvement-bot looks up there what viewers were seeing when they left"""
    r2 = lambda x: round(x, 2); parts = [{'id': s['id'], 'place': s['place'], 'from': r2(s['at']), 'to': r2(s['end'])} for s in R['shots']]
    if R.get('app'): parts.append({'id': 'app window', 'from': r2(R['app']['at']), 'to': r2(R['app']['end'])})
    parts.append({'id': 'end card', 'from': r2(R['end_card']), 'to': r2(R['dur'])})
    return {'kind': p['kind'], 'feature': (p.get('app') or {}).get('feature'), 'shape': p['shape'], 'track': p['track'], 'tone': tone_of(p['vo']), 'seconds': round(R['dur'], 1),
            'lines': [{'id': l['id'], 'at': r2(l['at']), 'dur': r2(l['dur']), 'text': plain(l['text'])} for l in R['lines']], 'scenes': parts}


def deliver(work, date):
    out, rows, dropped = work / 'out', [], {}; to = out / 'deliver'; shutil.rmtree(out, ignore_errors=True); to.mkdir(parents=True)
    for i, (slug, p) in enumerate(plans(work).items(), 1):
        d = work / 'draw' / slug; why = text(work / f'failed-{slug}.txt')
        if not (work / 'check' / slug / 'ok').exists(): dropped[slug] = why or 'never checked'; print(f'  DROPPED {slug}: {dropped[slug]}'); continue
        if text(d / 'made.txt') != print_of(slug): dropped[slug] = why or 'not drawn'; print(f'  DROPPED {slug}: {dropped[slug]}'); continue
        bad = verify(work, slug)
        if bad: dropped[slug] = '; '.join(bad); print(f'  DROPPED {slug}: {dropped[slug]}'); continue
        R = read(RM / 'src/reels' / slug / 'resolved.json'); n = number(slug, i); name = f'{date}-reel {n}'; files = {'reel': f'{name}.mp4', 'cover': f'{name}-cover.jpg'}; shutil.copy(d / 'reel.mp4', to / files['reel']); shutil.copy(d / 'cover.jpg', to / files['cover']); slides = sorted((d / 'carousel').glob('*.jpg'))
        if slides:
            files |= {'carousel': f'{name}-carousel.zip', 'carousel_sheet': f'{name}-carousel.jpg'}; grid(slides, min(5, len(slides)), 324, 405, to / files['carousel_sheet'])
            with zipfile.ZipFile(to / files['carousel'], 'w', zipfile.ZIP_STORED) as z: [z.write(s, s.name) for s in slides]
        frames = out / 'frames'; frames.mkdir(); subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(d / 'reel.mp4'), '-vf', f'fps=12/{R["dur"]:.3f},scale=270:-2', '-frames:v', '12', str(frames / '%02d.jpg')]); grid(sorted(frames.glob('*.jpg')), 6, 270, 480, out / f'{slug}-sheet.jpg'); shutil.rmtree(frames)
        rows.append({'n': n, 'reel': slug, 'kind': p['kind'], 'feature': (p.get('app') or {}).get('feature'), 'shape': p['shape'], 'track': p['track'], 'topic': p['topic'], 'hook': p['hook'].replace('*', ''), 'voice': p['vo']['voice'], 'tone': p['vo'].get('tone'), 'seconds': round(R['dur'], 1), 'words': sum(len(l['words']) for l in R['lines']), 'shots': len(R['shots']), 'files': files, 'ok': True,
                     'script': ' '.join(plain(l['text']) for l in p['vo']['lines']), 'alt_text': [x['alt'] for x in (p['cover'], *p['carousel'])] + [CLOSER] if slides else [], 'timeline': timeline(p, R)})
        print(f'  {files["reel"]}  {R["dur"]:.1f} s, {(to / files["reel"]).stat().st_size / MB:.0f} MB  ({slug}{", with a carousel of " + str(len(slides)) if slides else ""})')
    retries = text(work / 'retries.txt').splitlines(); (out / 'summary.json').write_text(json.dumps({'date': date, 'hardware': text(work / 'hardware.txt'), 'retries': retries, 'reels': sorted(rows, key=lambda r: r['n']), 'dropped': dropped}, indent=1, ensure_ascii=False)); return rows


def status(work):
    clock = lambda p: time.strftime('%H:%M', time.gmtime(p.stat().st_mtime)); print(f'(times are UTC, now {time.strftime("%H:%M", time.gmtime())})')
    for phase in ('prepare', 'record', 'voice', 'check', 'draw', 'finish'):
        s = read(work / f'status-{phase}.json')
        if s: print(f'{phase:<9}{s["state"]:<9}{clock(work / f"status-{phase}.json")}  {s["message"][:200]}')
    for slug, p in plans(work).items():
        d, c = work / 'draw' / slug, work / 'check' / slug; have = []
        if (work / 'recordings' / slug / 'clip.mp4').exists(): have.append('recorded')
        if (work / 'voice' / slug / 'manifest.json').exists(): have.append('voiced')
        if (c / 'ok').exists(): have.append('checked')
        if have[-1:] == ['checked']:
            if text(d / 'made.txt') and text(d / 'made.txt') == print_of(slug): have.append('made')
            elif list((d / 'seg').glob('*.mp4')): have.append(f'{sum(".part." not in f.name for f in (d / "seg").glob("*.mp4"))} of {len(p["shots"])} shots drawn')
        why = text(work / f'failed-{slug}.txt'); print(f'{slug:<30} {p.get("kind", "?"):<5} {", ".join(have) or "planned"}{f"  FAILED: {why[:260]}" if why else ""}')


def main(a):
    work = Path(a[1])
    if a[0] == 'print': print(print_of(a[2]))
    elif a[0] == 'sheet': sheet(work, a[2])
    elif a[0] == 'verify':
        bad = verify(work, a[2]); [print('  - ' + x) for x in bad]; sys.exit(bool(bad))
    elif a[0] == 'deliver': sys.exit(not deliver(work, a[2]))
    elif a[0] == 'status': status(work)


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('print', 'sheet', 'verify', 'deliver', 'status'): sys.exit(__doc__)
    main(sys.argv[1:])
