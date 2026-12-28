#!/usr/bin/env python3
"""How tracks/*.mp3 were made (run by hand, not nightly; needs scipy). python3 make_tracks.py DIR_WITH_THE_FIVE_WAVS
Every track is brought to 120 BPM in its own key (Armaan, 28 December 2026). Each file is 16 bars that start on the first sample, a second of nothing, then the closing hit: the first beat of bar 9 (the
track's own drums and home chord) ringing out in a large room, with a low boom and two bells in the track's key under it."""
import json, subprocess, sys
import numpy as np
from pathlib import Path
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt
SR = 48000; HERE = Path(__file__).resolve().parent; S = lambda t: int(round(t * SR)); db = lambda d: 10 ** (d / 20)
BPM = 120
# the tempo it was recorded at; notes: the home chord from the middle upwards, for bells; low: the boom's note
SET = {'Orbit': (110, [60, 63, 67, 72, 75, 79, 84], 36), 'Eclipse': (116, [60, 63, 67, 72, 75, 79, 84], 36), 'Monolith': (105, [62, 65, 69, 74, 77, 81, 86], 38),
       'Rockets': (120, [66, 70, 73, 78, 82, 85, 90], 42), 'Daybreak': (115, [61, 64, 68, 73, 76, 80, 85], 37)}
hz = lambda n: 440 * 2 ** ((n - 69) / 12); T = lambda d: np.arange(S(d)) / SR
flt = lambda x, kind, f, o=2: sosfilt(butter(o, f, kind, fs=SR, output='sos'), x, axis=0)


def room(d=4.4):
    """a large room: noise that dies away, the highs first"""
    r = np.random.default_rng(3); t = T(d)[:, None]; n = r.standard_normal((len(t), 2)); low = flt(n, 'low', 900); mid = flt(n, 'band', [900, 3500]); high = flt(n, 'high', 3500)
    x = low * np.exp(-t * 1.15) + mid * np.exp(-t * 1.5) + .7 * high * np.exp(-t * 2.8); x *= np.clip(t / .02, 0, 1); return x / np.sqrt((x ** 2).sum(0))


def closing(x, bar, notes, low):
    a = S(8 * bar - .012); y = x[a:a + S(.3)].copy(); t = np.arange(len(y)) / SR; y *= np.clip(t / .004, 0, 1)[:, None]; dry = y * np.interp(t, [0, .17, .25, .3], [1, 1, 0, 0])[:, None]; L = S(4.5); out = np.zeros((L, 2)); out[:len(dry)] += dry
    wet = np.stack([fftconvolve(flt(dry, 'high', 120)[:, c], room()[:, c])[:L] for c in (0, 1)], 1); out[:len(wet)] += wet * db(-6) * np.sqrt((dry ** 2).mean()) / np.sqrt((wet[:S(.5)] ** 2).mean())
    t = T(2.2); f = hz(low) * (1 + 1.6 * np.exp(-t * 22)); b = np.tanh(1.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2)) * np.interp(t, [0, .003, 1.5, 2.2], [0, 1, 1, 0]); out[S(.012):S(.012) + len(b)] += .42 * b[:, None]
    t = T(4); env = np.clip(t / .004, 0, 1) * np.interp(t, [0, 3, 4], [1, 1, 0])
    for n, at, g, pan in ((notes[3], .012, .085, -.3), (notes[4], .10, .05, .35), (notes[5], .19, .045, 0)): v = (np.sin(2 * np.pi * hz(n) * t) + .3 * np.sin(4 * np.pi * hz(n) * t) * np.exp(-t * 3) + .15 * np.sin(2 * np.pi * hz(n) * 3.01 * t) * np.exp(-t * 7)) * np.exp(-t * 1.05) * env; q = (pan + 1) * np.pi / 4; s = S(at); out[s:s + len(v)] += (g * 1.41 * np.stack([v * np.cos(q), v * np.sin(q)], 1))[:L - s]
    return out * np.interp(np.arange(L) / SR, [0, 3.6, 4.5], [1, 1, 0])[:, None]


def at_120(p, bpm):
    """the recording at BPM: played faster at the same pitch, with the drums kept sharp"""
    if bpm == BPM: sr, x = wavfile.read(p); assert sr == SR; return x.astype(np.float64) / 32768
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-af', f'rubberband=tempo={BPM / bpm}:transients=crisp:pitchq=quality', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True); return np.frombuffer(r.stdout, '<f4').astype(np.float64).reshape(-1, 2)


def main(src):
    (HERE / 'tracks').mkdir(exist_ok=True); info = {}
    for name, (bpm, notes, low) in SET.items():
        x = at_120(Path(src) / f'{name}.wav', bpm); bar = 240 / BPM; n = S(16 * bar)
        if len(x) < n + S(.05) or name == 'Monolith':   # this one stops inside bar 16: bar 12 is the same bar
            f = S(.008); a = S(15 * bar - .012); y = x[S(11 * bar - .012) - f:S(12 * bar) + S(.012)].copy(); w = np.linspace(0, 1, f)[:, None]; head = x[:a].copy(); head[-f:] = head[-f:] * (1 - w) + y[:f] * w; x = np.concatenate([head, y[f:]])
        body = x[:n].copy(); c = closing(x, bar, notes, low); loud = np.abs(body).max(); c *= min(1, loud / np.abs(c).max()); out = 16 * bar + 1; full = np.zeros((S(out - .012) + len(c), 2)); full[:n] = body; full[n - S(.02):n] *= np.linspace(1, 0, S(.02))[:, None]; full[S(out - .012):] += c
        full *= .89 / np.abs(full).max(); p = HERE / f'tracks/{name.lower()}.mp3'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '224k', str(p)], input=full.astype('<f4').tobytes(), check=True)
        info[name] = {'file': p.name, 'bpm': BPM, 'bars': 16, 'out': round(out, 4), 'notes': notes, 'root': low}
    (HERE / 'tracks/tracks.json').write_text('{\n' + ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v)}' for k, v in info.items()) + '\n}\n')


if __name__ == '__main__': main(sys.argv[1])
