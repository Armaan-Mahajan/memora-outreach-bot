#!/usr/bin/env python3
"""How sfx/*.flac were made (run by hand, not nightly; needs scipy). python3 make_sfx.py [name...]
Everything here is computed, so there is nothing to credit. Each file peaks at 0 dB; sfx.json says where its hit is (that
moment lands on the word or cut), how loud it sits in the mix (level, dB) and, for tuned ones, the note it was made on."""
import json, subprocess, sys
import numpy as np
from pathlib import Path
from scipy.signal import butter, sosfilt
SR = 48000; HERE = Path(__file__).resolve().parent; S = lambda t: int(round(t * SR)); T = lambda d: np.arange(S(d)) / SR; hz = lambda n: 440 * 2 ** ((n - 69) / 12); pi2 = 2 * np.pi
R = np.random.default_rng(11); noise = lambda d, ch=1: R.standard_normal((S(d), ch)); flt = lambda x, kind, f, o=2: sosfilt(butter(o, f, kind, fs=SR, output='sos'), x, axis=0); st = lambda x: x if x.ndim == 2 else np.stack([x, x], 1)
sweep = lambda f: np.sin(pi2 * np.cumsum(f) / SR); norm = lambda x: x / np.abs(x).max(); env = lambda t, a, r: np.clip(t / a, 0, 1) * np.exp(-t * r)


def wide(x, d=.011):
    """a little of itself, late and dull, on each side: makes a dry sound sit in a room"""
    y = st(x).copy(); w = flt(st(x), 'low', 5000); a, b = S(d), S(d * 1.7); y[a:, 0] += .22 * w[:-a, 1]; y[b:, 1] += .22 * w[:-b, 0]; return y


def partials(f, d, parts, strike=.4, bright=9000):
    """a struck thing: its own tones, each dying at its own speed, and the knock itself"""
    t = T(d); x = sum(a * np.sin(pi2 * f * r * t + i) * np.exp(-t * k) for i, (r, a, k) in enumerate(parts)); n = flt(noise(d)[:, 0], 'low', bright) * np.exp(-t * 480); return norm(norm(x) * np.clip(t / .0006, 0, 1) + strike * norm(n))


def air(d, peak, lo, hi, q=1.0, turn=1):
    """moving air: noise whose brightness follows its loudness and that passes from one side to the other"""
    t = T(d); k = t / d; e = np.where(k < peak, (k / peak) ** 2.3, np.clip((1 - k) / (1 - peak), 0, 1) ** 1.7); n = noise(d, 2); out = np.zeros((len(t), 2)); c = np.geomspace(lo, hi, 9); pos = e * (len(c) - 1)
    for j, f in enumerate(c): out += flt(n, 'band', [f * .72, min(f * 1.38, 21000)]) * np.clip(1 - np.abs(pos - j) / (1.4 * q), 0, 1)[:, None] / (1 + .12 * j)
    p = np.clip(.5 + (k - peak) * 1.3 * turn, 0, 1); return norm(out * e[:, None] * np.stack([np.cos(p * np.pi / 2) + .35, np.sin(p * np.pi / 2) + .35], 1))


def boom(): d = 1.7; t = T(d); x = np.tanh(1.7 * sweep(40 + 95 * np.exp(-t * 20)) * np.exp(-t * 2.9)); n = flt(noise(d)[:, 0], 'low', 1100) * np.exp(-t * 26); return wide(norm(x + .75 * norm(n)) * np.clip(t / .0015, 0, 1))
def crash(): t = T(2.2); n = flt(noise(2.2, 2), 'high', 3400); return norm(n * (.75 * np.exp(-t * 2.8) + np.exp(-t * 28))[:, None] * np.clip(t / .001, 0, 1)[:, None])
def rise():
    d = 1.25; t = T(d); k = t / d; x = air(d, .985, 500, 9000, 1.2, 0); tone = sweep(hz(60) * 2 ** (k ** 1.6 * 1.0)) * .5 + sweep(hz(67) * 2 ** (k ** 1.6)) * .3; trem = .75 + .25 * np.sin(pi2 * np.cumsum(6 + 16 * k) / SR); return norm(.8 * x + st(.55 * tone * k ** 2.2 * trem * np.clip((1 - k) / .015, 0, 1)))
def bell(): t = T(2.2); f = hz(72); x = sum(a * np.sin(pi2 * f * r * t) * np.exp(-t * k) for r, a, k in ((1, 1, 2.3), (2.0, .34, 4), (3.01, .2, 7), (4.17, .11, 11), (6.8, .05, 20))); return wide(norm(x * np.clip(t / .0025, 0, 1)))
def sparkle():
    out = np.zeros((S(1.9), 2)); order = [0, 4, 7, 12, 7, 12, 16, 19, 24]
    for i, n in enumerate(order): d = 1.0; t = T(d); f = hz(72 + n); v = (np.sin(pi2 * f * t) + .25 * np.sin(pi2 * 2.76 * f * t) * np.exp(-t * 14)) * env(t, .0015, 6.5) * (.5 + .06 * i); p = .5 + .38 * np.sin(i * 1.9); s = S(i * .058); out[s:s + len(v)] += (v[:, None] * [np.cos(p * np.pi / 2), np.sin(p * np.pi / 2)])[:len(out) - s]
    return norm(out)
def tick(): return wide(partials(1050, .16, ((1, 1, 60), (2.76, .5, 100), (5.4, .2, 170)), .5, 12000), .004)
def pop(): t = T(.16); return wide(norm(sweep(240 + 620 * np.clip(t / .03, 0, 1) ** .7) * env(t, .003, 34) + .12 * flt(noise(.16)[:, 0], 'high', 3000) * np.exp(-t * 400)), .005)
def knock(): return wide(partials(330, .3, ((1, 1, 34), (1.9, .6, 48), (3.3, .4, 80), (5.1, .2, 120)), .55, 3500))
def clank(): return wide(partials(505, 1.1, ((1, 1, 7), (1.006, .6, 6), (2.71, .7, 9), (5.15, .5, 13), (8.43, .3, 22), (11.6, .15, 30)), .5, 11000))
def ting(): return wide(partials(2350, 1.5, ((1, 1, 4.2), (1.004, .5, 3.8), (2.32, .4, 8), (4.25, .22, 15)), .25, 14000))
def thud(): t = T(.6); return wide(norm(np.tanh(2 * sweep(58 + 120 * np.exp(-t * 45)) * np.exp(-t * 10)) + .5 * norm(flt(noise(.6)[:, 0], 'low', 520) * np.exp(-t * 30))) * np.clip(t / .001, 0, 1))
def spring():
    d = 1.0; t = T(d); w = 11 * np.exp(-t * 1.2); f = 190 * (1 + .55 * np.exp(-t * 5)) * (1 + .12 * np.exp(-t * 3) * np.sin(pi2 * np.cumsum(w) / SR)); p = pi2 * np.cumsum(f) / SR; return wide(norm((np.sin(p) + .5 * np.sin(2.02 * p) + .3 * np.sin(3.1 * p) + .14 * np.sin(5.2 * p)) * env(t, .002, 4.6)))
def coin(): a = partials(3100, 1.0, ((1, 1, 7), (1.49, .7, 8), (2.62, .35, 12), (3.9, .2, 20)), .3, 14000); out = np.zeros(S(1.1)); out[:len(a)] += a * .8; b = a[:len(out) - S(.075)]; out[S(.075):S(.075) + len(b)] += b; return wide(norm(out))
def splash():
    d = 1.3; t = T(d); n = flt(noise(d, 2), 'band', [500, 7000]); x = norm(n * (np.clip(t / .012, 0, 1) * (np.exp(-t * 7) + .25 * np.exp(-t * 2.2)))[:, None])
    for i in range(16): at = .12 + .9 * R.random() ** 1.4; k = T(.09); v = sweep(700 + 900 * R.random() + 5200 * k) * env(k, .002, 55) * .16 * R.uniform(.4, 1); s = S(at); m = min(len(v), len(x) - s); p = R.random(); x[s:s + m] += (v[:m, None] * [1 - p, p])
    return norm(x + st(.5 * norm(np.tanh(sweep(60 + 90 * np.exp(-t * 30)) * np.exp(-t * 12)))))
def drop(): t = T(.42); a = sweep(620 + 2100 * np.clip(t / .06, 0, 1) ** 1.6) * env(t, .003, 26); u = np.clip(t - .1, 0, None); b = sweep(900 + 2600 * np.clip(u / .05, 0, 1) ** 1.6) * np.where(t > .1, env(u, .003, 32), 0) * .45; return wide(norm(a + b))
def wind(): return norm(air(2.0, .48, 180, 1500, 1.6, .6) + .5 * air(2.0, .55, 500, 2600, .8, .6))
def zap():
    d = .75; t = T(d); n = flt(noise(d)[:, 0], 'high', 1800); g = np.repeat((R.random(S(d) // 160 + 1) > .45) * R.uniform(.3, 1, S(d) // 160 + 1), 160)[:len(t)]; h = np.sign(np.sin(pi2 * 100 * t)) * .5 + np.sin(pi2 * 200 * t); return wide(norm((n * g * 1.1 + .5 * flt(h, 'high', 300) * g) * (np.exp(-t * 5) + .12) * np.clip(t / .001, 0, 1) * np.clip((d - t) / .05, 0, 1)))
def rumble(): d = 2.6; t = T(d); n = flt(noise(d, 2), 'low', 150, 3) + .12 * flt(noise(d, 2), 'band', [250, 1400]); return norm(np.tanh(1.4 * norm(n) * (np.sin(np.pi * np.clip(t / d, 0, 1)) ** .8 * (1 + .25 * np.sin(pi2 * 7.3 * t)))[:, None]))
def creak():
    d = 1.25; out = np.zeros(S(d) + S(.2)); at = 0.
    while at < d: k = at / d; v = flt(partials(230 + 170 * k + 25 * R.random(), .1, ((1, 1, 55), (2.3, .7, 70), (4.1, .4, 110)), .5, 2600), 'low', 3000) * (.35 + .65 * np.sin(np.pi * (k * .9 + .1))); s = S(at); out[s:s + len(v)] += v; at += .019 + .03 * np.exp(-((k - .5) / .4) ** 2) * R.uniform(.6, 1.2) + .05 * k ** 4
    return wide(norm(out))
def ticktock():
    out = np.zeros(S(1.0))
    for at, f in ((0, 2100), (.5, 1650)): v = partials(f, .2, ((1, 1, 45), (1.8, .5, 70), (3.4, .4, 90)), .8, 9000); out[S(at):S(at) + len(v)] += v * (1 if at == 0 else .82)
    return wide(norm(out), .006)
def heart():
    out = np.zeros(S(.8))
    for at, g, f in ((0, 1, 52), (.23, .72, 60)): t = T(.4); v = np.tanh(1.8 * sweep(f + 38 * np.exp(-t * 28)) * env(t, .008, 13)) * g; out[S(at):S(at) + len(v)] += v[:len(out) - S(at)]
    return st(norm(out))
def shutter():
    out = np.zeros(S(.3))
    for at, g, f in ((0, 1, 2600), (.018, .6, 1500), (.085, .85, 2100), (.1, .4, 3300)): v = partials(f, .09, ((1, 1, 90), (1.7, .7, 120), (2.9, .5, 160)), 1.2, 9000) * g; out[S(at):S(at) + len(v)] += v
    return wide(norm(out), .004)
def typing():
    out = np.zeros((S(1.6), 2)); at = 0.
    while at < 1.4: v = partials(R.uniform(900, 1500), .07, ((1, 1, 130), (2.4, .5, 180), (.31, .9, 90)), 1.1, 6500) * R.uniform(.45, 1); p = R.uniform(.3, .7); s = S(at); out[s:s + len(v)] += v[:, None] * [1 - p, p]; at += R.uniform(.055, .15)
    return norm(out)
def click(): return wide(partials(1900, .07, ((1, 1, 150), (2.1, .5, 200)), 1.0, 9000), .003)
def ratchet():
    out = np.zeros(S(.75))
    for i in range(9): v = partials(780 + 25 * i, .08, ((1, 1, 90), (2.4, .7, 110), (4.6, .4, 150)), .7, 7000) * (.6 + .05 * i); s = S(i * .068); out[s:s + len(v)] += v
    return wide(norm(out), .005)
def snap(): t = T(.35); n = flt(noise(.35)[:, 0], 'band', [900, 9000]) * (np.exp(-t * 90) + .15 * np.exp(-t * 20)); return wide(norm(norm(n) + .5 * partials(420, .35, ((1, 1, 60), (2.7, .5, 90)), .2)) * np.clip(t / .0006, 0, 1))
def engine(): d = 1.8; t = T(d); f = 46 * (1 + 1.5 * np.clip(t / 1.1, 0, 1) ** 1.3); p = pi2 * np.cumsum(f) / SR; x = sum(np.sin(k * p + k) / k ** .8 for k in range(1, 14)); return wide(norm(np.tanh(1.3 * flt(x, 'low', 1100)) * np.clip(t / .15, 0, 1) * np.clip((d - t) / .5, 0, 1) + .1 * flt(noise(d)[:, 0], 'low', 900) * np.clip((d - t) / .5, 0, 1)))
def swell(): d = 1.6; t = T(d); k = t / d; x = sum(np.sin(pi2 * hz(60 + n) * t * (1 + dt)) for n in (0, 7, 12, 16) for dt in (-.0016, .0017)); return wide(norm(flt(x, 'low', 2600) * k ** 2.4 * np.clip((1 - k) / .02, 0, 1)), .017)

def _hold(d, a, r): t = T(d); return np.minimum(1, t / a) * np.minimum(1, np.maximum(0, (d - t) / r))
def horn(): d = 1.1; t = T(d); x = sum(np.sign(np.sin(pi2 * q * t + .3 * i)) * .3 + np.sin(pi2 * q * t) for i, q in enumerate((92, 116, 138))); return wide(norm(flt(x * _hold(d, .06, .25), 'low', 620)))
def gull():
    out = np.zeros(S(.75))
    for at, f, g in ((0, 1500, 1), (.27, 1420, .8), (.5, 1350, .55)): d = .24; k = np.arange(S(d)) / S(d); p = pi2 * np.cumsum(f * (1 + .55 * np.sin(np.pi * k ** .6))) / SR; v = (np.sin(p) + .5 * np.sin(2 * p) + .3 * np.sin(3 * p)) * _hold(d, .02, .1) * (1 + .3 * np.sin(pi2 * 34 * k * d)) * g; out[S(at):S(at) + len(v)] += v
    return wide(norm(out))
def quack(): d = .17; k = np.arange(S(d)) / S(d); p = pi2 * np.cumsum(230 - 60 * k) / SR; return wide(norm(sum(np.sin(p * i) * (1 if 4 <= i <= 7 else .35) for i in range(1, 14)) * _hold(d, .008, .09)), .004)


# name: (how, about, level in the mix in dB, hit in s or None = its loudest moment, tuned on this note)
ALL = {
    'boom': (boom, 'a deep hit: something big arrives, an answer lands (the first frame, the answer and the end card have one already)', -8, 0, None), 'crash': (crash, 'a bright splash of cymbal on top of a boom', -19, 0, None),
    'thud': (thud, 'something heavy lands or stops', -10, 0, None), 'knock': (knock, 'wood on wood, a block set down', -12, 0, None), 'clank': (clank, 'metal on metal', -15, 0, None), 'ting': (ting, 'a glass or a thin rod rings', -19, 0, None),
    'tick': (tick, 'one small thing clicks into place; with times and climb for things that appear one by one', -14, 0, None), 'pop': (pop, 'something small appears or lets go', -13, 0, None), 'snap': (snap, 'a stick breaks, a string snaps', -13, 0, None),
    'whoosh': (lambda: air(.62, .62, 300, 4200), 'something passes by; every plain cut has one already', -17, None, None), 'swish': (lambda: air(.36, .55, 900, 8000, .9, -1), 'a light, quick move', -20, None, None), 'gust': (lambda: air(1.0, .56, 200, 3000, 1.2), 'a slow, big move', -17, None, None), 'wind': (wind, 'a gust outside, 2 s', -19, None, None),
    'rise': (rise, 'builds for 1.2 s and stops: put it on what it leads to', -19, 1.23, 60), 'swell': (swell, 'a warm chord that grows and stops: put it on what it leads to', -20, 1.55, 60),
    'bell': (bell, 'a clear bell in the key of the music: a label, a right answer (note 0 to 6 = low to high, 3 is usual)', -18, 0, 72), 'sparkle': (sparkle, 'a quick run of small bells upwards: many things light up', -21, None, 72), 'coin': (coin, 'a coin, a point won', -20, .075, None),
    'spring': (spring, 'boing', -17, 0, None), 'creak': (creak, 'wood, rope or a door turning slowly, 1.2 s', -18, None, None), 'ratchet': (ratchet, 'a gear or a winder, nine clicks', -17, 0, None), 'splash': (splash, 'something falls into water', -15, 0, None), 'drop': (drop, 'one drop of water', -15, 0, None),
    'zap': (zap, 'electricity', -20, 0, None), 'rumble': (rumble, 'a rocket, an earthquake, a landslide, 2.6 s', -12, None, None), 'engine': (engine, 'a motor speeds up, 1.8 s', -19, None, None), 'ticktock': (ticktock, 'a clock, tick and tock half a second apart', -18, 0, None), 'heart': (heart, 'one heartbeat', -10, 0, None),
    'horn': (horn, 'a ship\'s horn, 1.1 s', -17, 0, None), 'gull': (gull, 'a seagull, three cries', -21, .1, None), 'quack': (quack, 'a duck, or somebody made to look silly', -21, .06, None),
    'shutter': (shutter, 'a camera, or a still picture', -17, 0, None), 'typing': (typing, 'keys, 1.5 s (for the app window)', -24, 0, None), 'click': (click, 'a mouse click (for the app window)', -18, 0, None)}


def main(only):
    (HERE / 'sfx').mkdir(exist_ok=True); info = json.loads((HERE / 'sfx/sfx.json').read_text()) if only and (HERE / 'sfx/sfx.json').exists() else {}
    for n, (how, about, level, hit, tuned) in ALL.items():
        if only and n not in only: continue
        x = st(how()); f = S(.03); x[-f:] *= np.linspace(1, 0, f)[:, None]; x = norm(x) * .985; e = np.array([(x[i:i + 480] ** 2).mean() for i in range(0, len(x) - 480, 240)]); top = float(np.argmax(e) * 240 / SR)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-', '-compression_level', '12', str(HERE / f'sfx/{n}.flac')], input=(x * 32767).astype('<i2').tobytes(), check=True)
        info[n] = {'about': about, 'level': level, 'hit': round(top if hit is None else hit, 3), **({'tuned': tuned} if tuned else {}), **({'slack': round(abs(top - hit) + .06, 2)} if hit is not None and abs(top - hit) > .05 else {}), 'long': round(len(x) / SR, 2)}
    (HERE / 'sfx/sfx.json').write_text('{\n' + ',\n'.join(f'  {json.dumps(n)}: {json.dumps(info[n], ensure_ascii=False)}' for n in ALL if n in info) + '\n}\n')


if __name__ == '__main__': main(sys.argv[1:])
