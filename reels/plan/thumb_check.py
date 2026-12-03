#!/usr/bin/env python3
"""thumb_check.py <thumbnail.jpg> [...] — will the cover survive Instagram's profile grid?

Instagram shows a reel's cover in the profile grid cropped to 3:4: 1080×1440, centred, i.e. rows 240…1680 of the 1080×1920
frame (YouTube Shorts and the reel itself show the full 9:16). Outreach thumbnails mix designed type with app footage, so
this looks for TEXT-like ink: rows with a run of near-white pixels (the kit's text colours are #fafafa / #e4e4e7; footage UI,
grounds and glows stay well below). Any such row outside the crop means a headline would be cut off → exit 1.
It also writes <name>-grid.jpg next to each thumbnail: the 3:4 crop as the grid shows it, to look at.
"""
import os, sys
from PIL import Image

CROP = (240, 1680); WHITE = 200; MIN_PX = 6   # a row with >= 6 near-white pixels (sampled every 2 px) holds text


def text_rows(img, y0, y1):
    px = img.load(); w = img.size[0]
    return [y for y in range(y0, y1) if sum(1 for x in range(0, w, 2) if px[x, y] >= WHITE) >= MIN_PX]


def span(r):
    if not r: return 'none'
    runs, a, b = [], r[0], r[0]
    for y in r[1:]:
        if y > b + 12: runs.append((a, b)); a = y
        b = y
    runs.append((a, b))
    return ', '.join(f'y {a}–{b}' for a, b in runs[:6]) + (' …' if len(runs) > 6 else '')


bad = False
for path in sys.argv[1:]:
    im = Image.open(path).convert('RGB')
    if im.size != (1080, 1920): print(f'{path}: {im.size[0]}×{im.size[1]}, expected 1080×1920'); bad = True; continue
    g = im.convert('L')
    inside = text_rows(g, CROP[0], CROP[1]); top = text_rows(g, 0, CROP[0]); bottom = text_rows(g, CROP[1], 1920)
    grid = os.path.splitext(path)[0] + '-grid.jpg'; im.crop((0, CROP[0], 1080, CROP[1])).save(grid, quality=85)
    ok = not top and not bottom and bool(inside)
    print(f'{path}:\n  text inside the 3:4 grid crop (y {CROP[0]}–{CROP[1]}): {span(inside)}')
    if top: print(f'  CUT OFF above the crop: {span(top)}')
    if bottom: print(f'  CUT OFF below the crop: {span(bottom)}')
    if not inside: print('  NO TEXT inside the crop: the cover needs the hook, readable')
    print(f'  → {"ok" if ok else "FAILS"} (grid view: {grid})')
    bad |= not ok
sys.exit(1 if bad else 0)
