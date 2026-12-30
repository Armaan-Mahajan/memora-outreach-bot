#!/usr/bin/env python3
"""Judges a reel's pictures before the slow drawing: measure.py <reel folder with resolved.json> <out>

Reads what `draw.mjs <reel> <out> look` left: <out>/strip (a picture every half second) and <out>/facts.json (per shot: how much
of it no words cover, how long a frame takes to draw). Refuses, naming the shot:
- a shot where less than STILL % of the picture changes in half a second (the reel Armaan liked: 55 %, the old ones: 1 %)
- a shot that is nearly black or white, or one whose things are mostly behind the captions or the mark, or outside the picture
- a reel that would take more than 45 minutes to draw, a story 80
What the app window covers is not judged. Prints a table; exit 1 if something is refused."""
import json, sys
import numpy as np
from pathlib import Path
from PIL import Image
CHANGE = 16                                   # a pixel has changed when it is this much lighter or darker (of 255), on a picture 96 px wide
STILL, SLOW, DARK, BRIGHT = 1.5, 6., 14, 215   # % of the picture that changes per half second · mean brightness
HIDDEN, EDGE = .3, .5                         # share of what a shot draws that is in the free part of the picture
MINUTES, LONG, PAGES, SPARE = 45, 80, 4, 1.25     # (LONG: a story) drawing time a reel may take · frames drawn side by side · what joining up costs on top


def measure(R, out):
    out = Path(out); files = sorted((out / 'strip').glob('*.jpg')); facts = json.loads((out / 'facts.json').read_text()); bad, warn, rows = [], [], []
    if not files: return ['no strip of small pictures: run draw.mjs look first'], [], []
    a = np.stack([np.asarray(Image.open(f).convert('L').resize((96, 171), Image.BOX), np.int16) for f in files]); t = np.arange(len(a)) / 2; app = R.get('app') or {'at': 1e9, 'end': 1e9}; end = R.get('end_card', R['dur'])
    free = '150 to 1270' if R.get('kind') == 'story' else '430 to 1490'
    for s in R['shots']:
        f = facts.get(s['id'], {}); own = (t >= s['at']) & (t < min(s['end'], end)) & ~((t >= app['at']) & (t < app['end'])); i = np.flatnonzero(own); who = f'shot "{s["id"]}"'; row = {'id': s['id'], 'moves': None, 'light': None, 'inside': f.get('inside'), 'minutes': f.get('ms', 0) * f.get('frames', 0) / PAGES * SPARE / 60000}; rows.append(row)
        if not len(i): continue
        row['light'] = float(a[i].mean()); pairs = [j for j in i if j + 1 < len(a) and own[j + 1]]; m = np.array([(np.abs(a[j + 1] - a[j]) > CHANGE).mean() * 100 for j in pairs]); row['moves'] = float(m.mean()) if len(m) else None
        if len(m) and row['moves'] < STILL: bad.append(f'{who} stands still: {row["moves"]:.1f} % of the picture changes in half a second, at least {STILL} (good is over {SLOW:.0f}): move the camera, or let something happen')
        elif len(m) and row['moves'] < SLOW: warn.append(f'{who} moves little: {row["moves"]:.1f} % of the picture changes in half a second (good is over {SLOW:.0f})')
        for k in range(len(m) - 2):                # 1.5 s without anything going on
            if len(m) > 3 and (m[k:k + 3] < STILL).all() and row['moves'] >= STILL: warn.append(f'{who} stands still from {t[pairs[k]]:.1f} s on, for 1.5 s or more'); break
        if row['light'] < DARK: bad.append(f'{who} is nearly black (brightness {row["light"]:.0f} of 255, at least {DARK}): add light (g.mood lamp), or something bright')
        if row['light'] > BRIGHT: bad.append(f'{who} is nearly white, too bright for the words (brightness {row["light"]:.0f} of 255, at most {BRIGHT})')
        if row['inside'] is not None and row['inside'] < HIDDEN: bad.append(f'{who}: only {row["inside"]:.0%} of what it draws is in the free part of the picture (y {free}); the rest is behind the captions, or outside. Check its camera: the look point lands in the middle')
        elif row['inside'] is not None and row['inside'] < EDGE: warn.append(f'{who}: {row["inside"]:.0%} of what it draws is in the free part of the picture (y {free}): is the subject behind the captions?')
    total = sum(r['minutes'] for r in rows)
    most = LONG if R.get('kind') == 'story' else MINUTES
    if total > most: w = max(rows, key=lambda r: r['minutes']); bad.append(f'about {total:.0f} min to draw, {most} min at most: shot "{w["id"]}" alone takes {w["minutes"]:.0f} min. Fewer things in it, less blur, or simpler shapes')
    return bad, warn, rows


def main(argv):
    R = json.loads((Path(argv[0]) / 'resolved.json').read_text()); bad, warn, rows = measure(R, argv[1]); show = lambda x, f: '-' if x is None else f.format(x)
    print(f'{"shot":<16}{"moves":>8}{"light":>8}{"free":>8}{"draws in":>11}')
    for r in rows: print(f'{r["id"]:<16}{show(r["moves"], "{:.0f} %"):>8}{show(r["light"], "{:.0f}"):>8}{show(r["inside"], "{:.0%}"):>8}{r["minutes"]:>7.1f} min')
    print(f'about {sum(r["minutes"] for r in rows):.0f} min to draw'); [print('  look: ' + x) for x in warn]
    if bad: print('PICTURES REFUSED'); [print('  - ' + x) for x in bad]; sys.exit(1)


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1:])
