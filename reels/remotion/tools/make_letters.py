#!/usr/bin/env python3
"""make_letters.py: the outlines behind formula() (src/scene/letters.json). Run once, by hand; needs fonttools and brotli.

Newsreader (public/newsreader*.woff2, SIL Open Font License) at a sturdy weight, so that letters cut out of a block stay readable on a
phone; Greek letters and the signs it lacks come from DejaVu Serif (free license, Bitstream Vera). Curves become short straight pieces:
the drawing has flat-sided blocks anyway. Units: 1 = the size of the type; y up, the line the letters stand on is y = 0.
  {"i": {char: [width, [[outline, hole, …], …]]}, "r": {…}}      i = slanted (what stands for a number), r = upright"""
import json, sys
from pathlib import Path
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[1]
LETTERS, SIGNS, GREEK = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ', '0123456789+−=±()[]/<>·×÷,.!?%°:|', 'πθαβλμρσφωΔΩ√≈≠≤≥∞→'
PIECES = 4
MIDDLE, ARM, THICK = .27, .2, .078            # of the drawn signs: how high their middle is, half their width, how thick a stroke


def outlines(font, ch):
    gs, name, em = font.getGlyphSet(), font.getBestCmap()[ord(ch)], font['head'].unitsPerEm; pen = DecomposingRecordingPen(gs); gs[name].draw(pen); loops, cur = [], []
    def curve(pts):
        a = cur[-1]; n = len(pts)
        for i in range(1, PIECES + 1):
            t = i / PIECES; P = [a, *pts]
            while len(P) > 1: P = [((1 - t) * p[0] + t * q[0], (1 - t) * p[1] + t * q[1]) for p, q in zip(P, P[1:])]
            cur.append(P[0])
    for op, args in pen.value:
        if op == 'moveTo': cur = [args[0]]
        elif op == 'lineTo': cur.append(args[0])
        elif op == 'curveTo': curve(args)
        elif op == 'qCurveTo':
            off = list(args[:-1]); end = args[-1]
            if end is None: off = list(args[:-1]); s = ((off[-1][0] + off[0][0]) / 2, (off[-1][1] + off[0][1]) / 2); cur = [s]; end = s
            for i, c in enumerate(off): curve([c, end if i == len(off) - 1 else ((c[0] + off[i + 1][0]) / 2, (c[1] + off[i + 1][1]) / 2)])
        elif op in ('closePath', 'endPath'):
            q = [p for i, p in enumerate(cur) if i == 0 or abs(p[0] - cur[i - 1][0]) + abs(p[1] - cur[i - 1][1]) > em * .002]
            if abs(q[0][0] - q[-1][0]) + abs(q[0][1] - q[-1][1]) <= em * .002: q.pop()
            if len(q) > 2: loops.append([[round(x / em, 4), round(y / em, 4)] for x, y in q])
    area = lambda l: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(l, l[1:] + l[:1])) / 2
    def inside(p, l):
        hit = False
        for a, b in zip(l, l[1:] + l[:1]):
            if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: hit = not hit
        return hit
    whole = max(loops, key=lambda l: abs(area(l))) if loops else None; sign = area(whole) > 0 if whole else True
    solid = [l for l in loops if (area(l) > 0) == sign]; parts = [[l] for l in solid]
    for h in loops:
        if (area(h) > 0) != sign: min((p for p in parts if inside(h[0], p[0])), key=lambda p: abs(area(p[0])), default=parts[0]).append(h)
    return [round(gs[name].width / em, 4), parts]


def signs():
    """plus, minus, equals and plus-minus, sturdier than the font's"""
    a, t, m = ARM, THICK / 2, MIDDLE; bar = lambda y: [[round(x + .28, 4), round(y + d, 4)] for x, d in ((-a, -t), (a, -t), (a, t), (-a, t))]
    cross = lambda y, h: [[round(x + .28, 4), round(y + d, 4)] for x, d in ((-a, -t), (-t, -t), (-t, -h), (t, -h), (t, -t), (a, -t), (a, t), (t, t), (t, h), (-t, h), (-t, t), (-a, t))]
    return {'−': [.56, [[bar(m)]]], '=': [.56, [[bar(m - .095)], [bar(m + .095)]]], '+': [.56, [[cross(m, a)]]], '±': [.56, [[cross(m + .08, a - .02)], [bar(m - .24)]]]}


def lean_over(glyph):
    """an upright letter, slanted by 12 degrees"""
    return [glyph[0], [[[[round(x + .21 * y, 4), y] for x, y in l] for l in part] for part in glyph[1]]]


def main(greek):
    at = {'wght': 640, 'opsz': 24}; up = instantiateVariableFont(TTFont(ROOT / 'public/newsreader.woff2'), at); lean = instantiateVariableFont(TTFont(ROOT / 'public/newsreader-italic.woff2'), at); g = TTFont(greek)
    pick = lambda first, second, ch: outlines(first if ord(ch) in first.getBestCmap() else second, ch)
    out = {'i': {c: outlines(lean, c) for c in LETTERS} | {c: lean_over(outlines(g, c)) for c in 'πθαβλμρσφω'}, 'r': {c: pick(up, g, c) for c in LETTERS + SIGNS + GREEK} | signs()}
    f = ROOT / 'src/scene/letters.json'; f.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':'))); print(f, f.stat().st_size // 1024, 'KB')


if __name__ == '__main__': main(*(sys.argv[1:2] or ['/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf']))
