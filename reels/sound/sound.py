#!/usr/bin/env python3
"""The sound of a reel: the voice, one of the five tracks cut so that it ends on the end card, and the effects.

  python3 sound.py resolved.json VOICE_DIR out.wav     prints the levels; exit 1 with one line per mistake

resolved.json (from tools/resolve_reel.py) gives: track, beat, dur, end_card, payoff?, shots[{id, at}], lines[{id, at, dur, file}],
sounds[{play, at, gain?, pitch?, note?, pan?, times?, over?, climb?}]. See sfx/sfx.json for the names.
Only numpy and ffmpeg: every filter here is a gain curve in the frequency domain."""
import functools, json, subprocess, sys
import numpy as np
from pathlib import Path
SR = 48000; HERE = Path(__file__).resolve().parent; S = lambda t: int(round(t * SR)); db = lambda d: 10 ** (d / 20)
TRACKS = json.loads((HERE / 'tracks/tracks.json').read_text()); FX = json.loads((HERE / 'sfx/sfx.json').read_text()) if (HERE / 'sfx/sfx.json').exists() else {}
LOUD, PEAK = -14.4, -1.7
MUSIC, CLEAR = -23, 6.5      # dB: the music's level (the voice is at about -17), and how far under each line it stays where speech is


@functools.lru_cache(64)
def load(p, ch=2):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(p), '-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-'], capture_output=True)
    if r.returncode or not r.stdout: sys.exit(f'{p}: ffmpeg cannot read it ({r.stderr.decode()[-200:].strip()})')
    return np.frombuffer(r.stdout, '<f4').astype(np.float64).reshape(-1, ch)


def save(p, x):
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', str(x.shape[1]), '-i', '-', '-c:a', 'pcm_s16le', str(p)], input=x.astype('<f4').tobytes(), check=True)


def eq(x, curve):
    """x with its spectrum multiplied by curve(f in Hz)"""
    n = 1 << int(np.ceil(np.log2(len(x) + SR // 2))); f = np.fft.rfftfreq(n, 1 / SR); return np.fft.irfft(np.fft.rfft(x, n, 0) * curve(f)[:, None], n, 0)[:len(x)]


def high(x, f0, o=2): return eq(x, lambda f: 1 / np.sqrt(1 + (f0 / np.maximum(f, 1e-3)) ** (2 * o)))
def low(x, f0, o=2): return eq(x, lambda f: 1 / np.sqrt(1 + (f / f0) ** (2 * o)))
def ramp(n, pts): return np.interp(np.arange(n) / SR, [p[0] for p in pts], [p[1] for p in pts])[:, None]


def kweight(x):
    """BS.1770's two filters (as their gain curves at 48 kHz)"""
    def c(f):
        z = np.exp(-2j * np.pi * f / SR); a = (1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z ** 2) / (1 - 1.69065929318241 * z + .73248077421585 * z ** 2); return np.abs(a * (1 - 2 * z + z ** 2) / (1 - 1.99004745483398 * z + .99007225036621 * z ** 2))
    return eq(x, c)


def loudness(x):
    """integrated loudness, LUFS"""
    p = np.concatenate([[0], np.cumsum((kweight(x) ** 2).sum(1))]); w, h = S(.4), S(.1); i = np.arange(0, len(x) - w + 1, h); e = (p[i + w] - p[i]) / w; L = lambda v: -.691 + 10 * np.log10(v.mean() + 1e-12); e = e[-.691 + 10 * np.log10(e + 1e-12) > -70]
    return L(e[-.691 + 10 * np.log10(e) > L(e) - 10]) if len(e) else -70.


def easy(n):
    """the next length made of twos, threes and fives: with others a transform can take ten times as long"""
    return min(m << max(0, int(np.ceil(np.log2(n / m)))) for a in range(9) for b in range(7) if (m := 3 ** a * 5 ** b) < 2 * n)


def over4(x):
    """|x| at four times the rate: what lies between the samples"""
    n = len(x); N = easy(n + 256); X = np.fft.rfft(x, N, 0); return np.abs(np.fft.irfft(np.concatenate([X, np.zeros((2 * N + 1 - len(X), x.shape[1]))]), 4 * N, 0))[:4 * n] * 4


def true_peak(x): return 20 * np.log10(over4(x).max() + 1e-9)


def limit(x, top):
    """turns down, 4 ms ahead, only where the true peak would pass top (dB)"""
    m = S(.001); n = len(x); k = -(-n // m); p = np.zeros(k * m * 4); q = over4(x).max(1); p[:len(q)] = q; g = np.minimum(1, db(top) / np.maximum(p.reshape(k, -1).max(1), 1e-9))
    w = 9; g = np.lib.stride_tricks.sliding_window_view(np.pad(g, w // 2, mode='edge'), w).min(1); r = g.copy()
    for i in range(1, k): r[i] = min(g[i], r[i - 1] + (1 - r[i - 1]) * .012)    # lets go again over about 80 ms
    r = np.convolve(np.pad(r, 2, mode='edge'), np.ones(5) / 5, 'valid'); r = np.minimum(r, np.lib.stride_tricks.sliding_window_view(np.pad(g, 2, mode='edge'), 5).max(1)); return x * np.interp(np.arange(n), np.arange(k) * m + m / 2, r)[:, None]


# ---------------------------------------------------------------- music
def bars(n, loop=False):
    """which of the 16 bars to play so that there are n, the last phrase always whole: fewer leaves out bars 5, 6, 7 (they repeat 1 to 3), more says the end of the third phrase twice"""
    if n <= 16: return list(range(4)) + list(range(4 + 16 - n, 16)) if n >= 12 else list(range(n))
    if loop and n > 22: return (list(range(16)) + list(range(4, 16)) + list(range(10, 16)) * 9)[:n - 6] + list(range(10, 16))
    k = min(4, n - 16); return list(range(12)) + list(range(12 - k, 12)) * ((n - 16) // k) + list(range(12, 16)) if (n - 16) % k == 0 else bars(n - 1) + [15]


def music(name, end, dur, loop=False):
    """→ (samples, times of the joints): whole bars from 0, a breath, and the closing hit exactly at end"""
    t = TRACKS[name]; x = load(HERE / 'tracks' / t['file']); bar = 240 / t['bpm']; n = S(dur); out = np.zeros((n + S(6), 2)); joints = []; pre, f = S(.012), S(.008); want = bars(int(np.ceil(end / bar - 1e-3)), loop); runs = []
    for i, b in enumerate(want):
        if runs and runs[-1][1] == b: runs[-1][1] = b + 1
        else: runs.append([b, b + 1, i])
    for a, b, at in runs:
        s, e, p = S(a * bar) - pre - f, S(b * bar) - pre, S(at * bar) - pre - f; y = x[max(0, s):e].copy(); p += max(0, -s); w = np.linspace(0, 1, f)[:, None]
        if at: y[:f] *= w; joints.append(at * bar)
        y[-f:] *= w[::-1]; out[p:p + len(y)] += y
    out *= ramp(len(out), [(0, 1), (end - .1, 1), (end - .05, 0), (end + 9, 0)]); joints.append(end); c = x[S(t['out']) - pre:]; p = S(end) - pre; c = c[:len(out) - p]; out[p:p + len(c)] += c
    return out[:n], joints


# ---------------------------------------------------------------- effects
def bend(x, semis):
    """plays faster (higher) or slower (lower)"""
    if not semis: return x
    r = 2 ** (semis / 12); y = low(x, SR / 2 / r * .9, 6) if r > 1 else x; i = np.arange(int((len(x) - 1) / r)) * r; return np.stack([np.interp(i, np.arange(len(x)), y[:, c]) for c in range(x.shape[1])], 1)


FIELDS = {'play', 'at', 'gain', 'pitch', 'note', 'pan', 'times', 'over', 'climb', 'on', 'word', 'after', 'auto'}
def wrong(R):
    e = [f"track {R.get('track')!r}: there is {', '.join(TRACKS)}"] if R.get('track') not in TRACKS else []
    for i, s in enumerate(R.get('sounds', [])):
        w = f'sound {i + 1} ({s.get("play")})'
        if s.get('play') not in FX: e.append(f'{w}: no such sound. There is {", ".join(FX)}'); continue
        if set(s) - FIELDS: e.append(f'{w}: does not know {", ".join(sorted(set(s) - FIELDS))}; it takes {", ".join(sorted(FIELDS - {"at", "auto"}))}')
        if not 0 <= s['at'] <= R['dur']: e.append(f'{w}: at {s["at"]:.2f} s, but the reel is {R["dur"]:.1f} s long')
    return e


def effects(R):
    n = S(R['dur']); fx = np.zeros((n, 2)); notes = TRACKS[R['track']]['notes']; r = np.random.default_rng(5)
    def put(s, at, semis, g, pan):
        d = FX[s['play']]; x = load(HERE / f'sfx/{s["play"]}.flac'); tune = notes[int(s.get('note', 3)) % 7] + 12 * (int(s.get('note', 3)) // 7) - d['tuned'] if d.get('tuned') else 0; q = tune + semis; x = bend(x, q); p = S(at - d['hit'] / 2 ** (q / 12)); q = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        if p < 0: x = x[-p:].copy(); k = min(len(x), S(.004)); x[:k] *= np.linspace(0, 1, k)[:, None]; p = 0
        if R.get('loop') and p + len(x) > n: tail = x[max(0, n - p):][:n]; fx[:len(tail)] += tail * db(d['level'] + g)      # what rings past the end rings on at the start
        x = x[:max(0, n - p)]; fx[p:p + len(x)] += x * db(d['level'] + g) * 1.414 * np.array([np.cos(q), np.sin(q)])
    for s in R.get('sounds', []):
        t = int(s.get('times', 1)); over = s.get('over', .08 * t)
        for i in range(t): k = i / max(1, t - 1); put(s, s['at'] + over * k, s.get('pitch', 0) + s.get('climb', 0) * k, s.get('gain', 0) + (r.uniform(-1.5, .5) if t > 1 else 0), s.get('pan', .6 * np.sin(6.28 * k) if t > 1 else 0))
    return fx


def automatic(R):
    """what every reel gets: a hit on the first frame and on the answer, and air moving into every cut that goes to another place (a rise if that is the answer). A cut that stays in its place is silent, and so is one that already has a sound of its own."""
    own = [s['at'] for s in R.get('sounds', [])]; free = lambda t, r=.2: all(abs(t - o) > r for o in own); out = [{'play': 'boom', 'at': .012}, {'play': 'crash', 'at': .012}]; k = 0; pay = R.get('payoff')
    for was, s in zip(R['shots'], R['shots'][1:]):
        moves = s.get('place') != was.get('place')
        if s['at'] >= R['end_card'] - .05: continue
        if pay and abs(s['at'] - pay) < .02: out += [{'play': 'rise', 'at': pay}] * moves + [{'play': 'boom', 'at': pay}, {'play': 'crash', 'at': pay, 'gain': -3}]; continue
        if moves and free(s['at']): out.append({'play': ('whoosh', 'swish', 'whoosh', 'gust')[k % 4], 'at': s['at'], 'pan': .35 * (-1) ** k, 'pitch': (0, 2, -3, 0, 3)[k % 5]}); k += 1
    return [{**s, 'auto': True} for s in out]


# ---------------------------------------------------------------- the mix
def speech(R, vdir):
    n = S(R['dur']); v = np.zeros((n, 1)); talk = np.zeros(n)
    for l in R['lines']:
        x = high(load(Path(vdir) / l['file'], 1), 75).copy(); k = S(.005); m = len(x) // k; e = np.sqrt((x[:m * k].reshape(m, k) ** 2).mean(1)); on = e[e > e.max() * db(-30)]; ref = np.sqrt((on ** 2).mean()); lift = np.maximum(e, ref * db(-26)) / ref
        g = np.minimum(1, lift ** -.45) ; s = np.empty(m); y = 1.
        for i in range(m): y += (g[i] - y) * (.5 if g[i] < y else .06); s[i] = y                                   # evens the loud syllables out, 1.8 to 1
        x[:m * k] *= np.interp(np.arange(m * k), np.arange(m) * k + k / 2, s)[:, None]; q = x[:m * k].reshape(m, k); e = np.sqrt((q ** 2).mean(1)); x *= db(-17) / np.sqrt((e[e > e.max() * db(-30)] ** 2).mean())
        f = min(len(x) // 4, S(.01)); x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f:] *= np.linspace(1, 0, f)[:, None]; p = S(l['at']); x = x[:n - p]; v[p:p + len(x)] += x; talk[max(0, p - S(.08)):p + S(l['dur']) + S(.06)] = 1
    return v, talk


def alone(R):
    """a reel without a voice: its track, which goes under water for the bar before the answer, and nothing else"""
    n = S(R['dur']); m, _ = music(R['track'], R['end_card'], R['dur']); m = under(m, R, 4); x = m * np.interp(np.arange(n) / SR, [0, R['dur'] - .35, R['dur']], [1, 1, 0])[:, None]
    for _ in range(3): x = limit(x * db(LOUD - loudness(x)), PEAK)
    return {'mix': x, 'music': m, 'clear': {}}


def under(m, R, beats=2):
    """the music goes under water for the beats before the answer, then opens up with it"""
    n = len(m); beat = R['beat']; pay = R.get('payoff')
    if not pay or pay <= 4 * beat: return m
    e = ramp(n, [(0, 0), (pay - beats * beat - .1, 0), (pay - beats * beat, 1), (pay - .03, 1), (pay, 0), (n, 0)]); return m * (1 - e) + low(m, 480, 3) * e * .85


def mix(R, vdir):
    if R.get('kind') == 'music': return alone(R)
    n = S(R['dur']); v, talk = speech(R, vdir); k = S(.11); w = np.hanning(k); duck = np.convolve(talk, w / w.sum(), 'same')[:n, None]; m, _ = music(R['track'], R['end_card'], R['dur'], R.get('loop')); body = m[S(4):S(R['end_card'] - 2)]; m = m * db(MUSIC) / np.sqrt((body ** 2).mean())
    m = under(m, R)
    if R.get('hush'): a, b = R['hush']; m = m * ramp(n, [(0, 1), (max(0, a - .06), 1), (a, 0), (b - .02, 0), (b, 1), (n, 1)])      # silence before the joke
    mids = lambda f: 1 - .3 * np.exp(-(np.log2(np.maximum(f, 1) / 1500) / 1.1) ** 2); m = eq(m, mids)          # one level from the first frame to the last, also while the voice pauses, with room for the voice in the middle of the music
    fx = effects({**R, 'sounds': automatic(R) + R.get('sounds', [])}); fx = fx * db(-4.5 * duck); out = 1. if R.get('loop') else np.interp(np.arange(n) / SR, [0, R['dur'] - .35, R['dur']], [1, 1, 0])[:, None]      # a reel that runs round doesn't fade: its last bar leads into its first
    band = lambda x: eq(x.mean(1, keepdims=True), lambda f: ((f > 300) & (f < 3400)).astype(float)); vb, mb = band(v), band(m); at = lambda x, l: 20 * np.log10(np.sqrt((x[S(l['at']):S(l['at'] + l['dur'])] ** 2).mean()) + 1e-9)
    m = m * db(-max(0, *(CLEAR - at(vb, l) + at(mb, l) for l in R['lines']))); bb = band(m + fx)      # the music is quiet enough for the line that needs it most, all the way through
    for l in R['lines']:      # and effects that would drown a line are turned down for it
        d = at(vb, l) - at(bb, l); need = max(0, CLEAR - .5 - d) * 2
        if need: a, b = l['at'], l['at'] + l['dur']; g = db(-need * ramp(n, [(0, 0), (a - .15, 0), (a - .03, 1), (b, 1), (b + .15, 0), (n, 0)]) if a > .15 else -need * ramp(n, [(0, 1), (b, 1), (b + .15, 0), (n, 0)])); fx = fx * g
    bed = m + fx; bb = band(bed); clear = {l['id']: round(at(vb, l) - at(bb, l), 1) for l in R['lines']}; x = (bed + v) * out
    for _ in range(3): x = limit(x * db(LOUD - loudness(x)), PEAK)
    return {'mix': x, 'voice': v, 'music': m, 'bed': bed, 'clear': clear}


def main(a):
    R = json.loads(Path(a[0]).read_text()); e = wrong(R)
    if e: sys.exit('\n'.join('sound: ' + x for x in e))
    m = mix(R, a[1]); save(a[2], m['mix']); print(f"sound: {R['dur']:.2f} s, {R['track']}, {loudness(m['mix']):.1f} LUFS, peak {true_peak(m['mix']):.1f} dB" + (f"; voice over the rest: least {min(m['clear'].values()):.0f} dB" if m['clear'] else ', music only'))


if __name__ == '__main__': main(sys.argv[1:])
