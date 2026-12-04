# UI sound effects, synthesised (no licensing question). The music is the Memora backing track, public/music/second-derivative.mp3
# (src/kit/Music.tsx), committed to the repo.
import numpy as np, wave, os
SR = 48000; rng = np.random.default_rng(7); OUT = os.path.join(os.path.dirname(__file__), '..', 'public', 'audio'); os.makedirs(OUT, exist_ok=True)
def save(name, x, peak=0.89):
    x = np.atleast_2d(x); x = np.vstack([x, x]) if x.shape[0] == 1 else x
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    with wave.open(os.path.join(OUT, name), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x.T * 32767).astype('<i2').tobytes())
def lpf(x, fc, o=2):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X /= np.sqrt(1 + (f / fc) ** (2 * o)); return np.fft.irfft(X, len(x))
def hpf(x, fc, o=2):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-9; X /= np.sqrt(1 + (fc / f) ** (2 * o)); return np.fft.irfft(X, len(x))
n2f = lambda n: 440 * 2 ** ((n - 69) / 12)
ex = lambda n, tau: np.exp(-np.arange(n) / SR / tau)
n = int(SR * .06); tt = np.arange(n) / SR
save('click.wav', hpf(lpf(rng.standard_normal(n), 5000), 800) * ex(n, .004) + .5 * np.sin(2 * np.pi * 1500 * tt) * ex(n, .008))
n = int(SR * .045); tt = np.arange(n) / SR
save('key.wav', hpf(lpf(rng.standard_normal(n), 3500), 600) * ex(n, .003) + .25 * np.sin(2 * np.pi * 700 * tt) * ex(n, .005), 0.8)
n = int(SR * 1.8); tt = np.arange(n) / SR
save('done.wav', sum(np.sin(2 * np.pi * n2f(m) * np.clip(tt - d, 0, None)) * np.exp(-np.clip(tt - d, 0, None) * 2.8) * (tt >= d) * a for m, d, a in ((76, 0, 1), (83, .09, .8), (88, .18, .5))), 0.8)
print('audio ok')
# soft keys v3: phone-speaker-audible but soft — mid "tap" (380-520 Hz body) + band-limited 900-2600 Hz click, no hiss above 3 kHz
for v in range(4):
    r = np.random.default_rng(100 + v); n = int(SR * .06); tt = np.arange(n) / SR
    body = np.sin(2 * np.pi * (390 + 40 * v) * tt) * ex(n, .007)
    top = lpf(hpf(r.standard_normal(n), 900), 2400 + 100 * v) * ex(n, .0022) * .7
    x = lpf(body * .8 + top, 3000); x *= np.minimum(1, tt / .0006)
    save(f'softkey{v+1}.wav', x, 0.7)
