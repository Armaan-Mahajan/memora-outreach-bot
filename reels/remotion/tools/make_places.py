#!/usr/bin/env python3
"""
Makes the settings and materials in public/places, public/mat and public/planets from free sources (public/places/CREDITS.md).
Run by hand when a place is added or changed; the daily run only uses the files this leaves (its network has no Poly Haven).

  make_places.py CACHE_DIR [name …]     downloads what is missing into CACHE_DIR and (re)makes everything, or just the named places

A panorama is turned so that its best side stands behind the subject for a camera at az 90 (column u = 0.25 of the picture),
shrunk, and its light is cut down to 512 x 256: enough to light a scene. Prints each place's light direction for places.ts.
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__)); PUB = os.path.join(HERE, '..', 'public')
# place: Poly Haven id, the column that goes behind the subject, picture width, JPEG quality
PLACES = {
    'desk':    ('carpentry_shop_02', .30, 2048, 82), 'lab': ('vintage_measuring_lab', .13, 2560, 78),
    'bay':     ('the_sky_is_on_fire', .53, 6144, 80), 'field': ('alps_field', .30, 6144, 66),
    'stadium': ('stadium_01', .485, 6144, 68), 'rooftop': ('rooftop_night', .50, 6144, 72),
    'night':   ('rogland_clear_night', .457, 6144, 69), 'hall': ('small_hangar_01', .47, 6144, 68),
    'desert':  ('goegap', .38, 6144, 66), 'city': ('docklands_01', .60, 6144, 66),
    'studio':  ('studio_small_08', .15, 0, 0)}
# texture: id, map, resolution to fetch, size to keep, quality
MATS = {'table': ('wood_table_worn', 'Diffuse', '4k', 2048, 78), 'table-n': ('wood_table_worn', 'nor_gl', '2k', 1024, 80), 'table-r': ('wood_table_worn', 'Rough', '2k', 1024, 75),
        'wood': ('white_maple_veneer', 'Diffuse', '1k', 1024, 80), 'stone': ('concrete_floor_worn_001', 'Diffuse', '1k', 1024, 78)}

EVEN = {'wood': 1.9, 'stone': 1.0}


def fetch(url, path):
    if not os.path.exists(path): subprocess.run(['curl', '-sSfL', '-m', '300', '-o', f'{path}.{os.getpid()}', url], check=True); os.replace(f'{path}.{os.getpid()}', path)
    return path


def files(cache, i): return json.load(open(fetch(f'https://api.polyhaven.com/files/{i}', os.path.join(cache, f'{i}.json'))))


def read_hdr(p):
    b = open(p, 'rb').read(); i = b.index(b'\n\n') + 2; j = b.index(b'\n', i); h, w = [int(x) for x in b[i:j].split()[1::2]]
    d = np.frombuffer(b, np.uint8, offset=j + 1); out = np.zeros((h, w, 4), np.uint8); k = 0
    for y in range(h):
        assert d[k] == 2 and d[k + 1] == 2, 'not a run-length coded .hdr'; k += 4
        for c in range(4):
            x = 0
            while x < w:
                n = int(d[k]); k += 1
                if n > 128: out[y, x:x + n - 128, c] = d[k]; k += 1; x += n - 128
                else: out[y, x:x + n, c] = d[k:k + n]; k += n; x += n
    e = out[..., 3:].astype(np.float32); return out[..., :3].astype(np.float32) * np.exp2(e - 136) * (e > 0)


def write_hdr(p, a):
    h, w, _ = a.shape; m = a.max(2); f, e = np.frexp(np.maximum(m, 1e-32)); s = np.where(m > 1e-32, f * 256 / np.maximum(m, 1e-32), 0)
    q = np.dstack([np.clip(a * s[..., None], 0, 255), np.where(m > 1e-32, e + 128, 0)]).astype(np.uint8)
    out = bytearray(b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n' % (h, w))
    for y in range(h):
        out += bytes([2, 2, w >> 8, w & 255])
        for c in range(4):
            r = q[y, :, c]; x = 0
            while x < w:
                n = 1
                while x + n < w and n < 127 and r[x + n] == r[x]: n += 1
                if n > 3: out += bytes([128 + n, r[x]]); x += n; continue
                n = 1
                while x + n < w and n < 127 and not (x + n + 2 < w and r[x + n] == r[x + n + 1] == r[x + n + 2]): n += 1
                out += bytes([n]) + r[x:x + n].tobytes(); x += n
    open(p, 'wb').write(out)


def sun(a):
    h, w, _ = a.shape; l = a @ np.array([.2126, .7152, .0722], np.float32); el = (.5 - (np.arange(h) + .5) / h) * 180; s = l * np.cos(np.radians(el))[:, None]
    s[h // 2 + 8:] = 0; m = s >= np.quantile(s, .9995); ys, xs = np.nonzero(m); wt = s[m]
    u = (np.angle((wt * np.exp(2j * np.pi * xs / w)).sum()) / (2 * np.pi)) % 1
    return round((u - .5) * 360), round(float(np.average(el[ys], weights=wt)))


def place(cache, name):
    i, centre, width, q = PLACES[name]; f = files(cache, i); out = os.path.join(PUB, 'places')
    a = read_hdr(fetch(f['hdri']['1k']['hdr']['url'], os.path.join(cache, f'{i}.hdr'))); a = np.roll(a, round((.25 - centre) * a.shape[1]), 1)
    az, el = sun(a); a = a.reshape(256, 2, 512, 2, 3).mean((1, 3)); write_hdr(os.path.join(out, f'{name}.hdr'), a)
    if width:
        im = Image.open(fetch(f['tonemapped']['url'], os.path.join(cache, f'{i}.jpg'))).convert('RGB').resize((width, width // 2), Image.LANCZOS)
        s = round((.25 - centre) * width) % width; t = Image.new('RGB', im.size); t.paste(im, (s, 0)); t.paste(im, (s - width, 0))
        t.save(os.path.join(out, f'{name}.jpg'), quality=q, optimize=True, progressive=True, subsampling=2)
    kb = sum(os.path.getsize(os.path.join(out, f'{name}.{x}')) for x in ('hdr', 'jpg') if os.path.exists(os.path.join(out, f'{name}.{x}'))) >> 10
    return f'{name:8s} light from az {az:4d} el {el:3d}   mean {a.mean():.2f}   {kb} KB'


def mat(cache, name):
    i, kind, res, size, q = MATS[name]; im = Image.open(fetch(files(cache, i)[kind][res]['jpg']['url'], os.path.join(cache, f'{i}-{kind}.jpg'))).convert('RGB').resize((size, size), Image.LANCZOS)
    if name in EVEN: a = np.asarray(im).astype(np.float32) / 255; m = a.mean((0, 1)); im = Image.fromarray((np.clip(.86 + (a - m) / m * .86 * EVEN[name], 0, 1) * 255).astype(np.uint8))   # only the grain: the colour comes from the look
    p = os.path.join(PUB, 'mat', f'{name}.jpg'); im.save(p, quality=q, optimize=True, progressive=True); return f'{name:8s} {os.path.getsize(p) >> 10} KB'


def noise(p, seed):
    """smooth noise at points of space (n, 3): a picture made of it has no seam round a globe"""
    i = np.floor(p).astype(np.int64); f = (p - i).astype(np.float32); f = f * f * f * (f * (f * 6 - 15) + 10); out = 0
    for c in range(8):
        d = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); h = i + d; k = (h[:, 0] * 374761393 + h[:, 1] * 668265263 + h[:, 2] * 2147483647 + seed * 1274126177) & 0xffffffff
        k = ((k ^ k >> 13) * 1274126177) & 0xffffffff; v = ((k ^ k >> 16) & 0xffff) / 65535; w = np.prod(np.where(d, f, 1 - f), 1); out = out + v * w
    return out


def octaves(p, n, seed, lift=2.1, fade=.52): return sum(noise(p * lift ** o + 17.3 * o, seed + o) * fade ** o for o in range(n)) / sum(fade ** o for o in range(n))


def sphere(w, h):
    lon = (np.arange(w) + .5) / w * 2 * np.pi; lat = (.5 - (np.arange(h) + .5) / h) * np.pi; lon, lat = np.meshgrid(lon, lat)
    return np.stack([np.cos(lat) * np.cos(lon), np.sin(lat), np.cos(lat) * np.sin(lon)], -1).reshape(-1, 3), lat.reshape(-1)


def clouds():
    """the Earth's clouds, made up: streaks along the trade winds, whorls further out, more of them at some latitudes"""
    w, h = 2048, 1024; p, lat = sphere(w, h); q = p * np.array([2.6, 4.4, 2.6]); warp = np.stack([octaves(q + o, 4, 5 + i) for i, o in enumerate((0, 9.1, 21.7))], -1) - .5
    v = octaves(q + 1.9 * warp, 7, 31) + .16 * np.cos(lat * 6.2) + .05 * np.cos(lat * 2); lo, hi = np.quantile(v, (.52, .965)); a = np.clip((v - lo) / (hi - lo), 0, 1) ** 1.15; a *= .72 + .42 * octaves(p * 34, 3, 77)
    Image.fromarray((np.clip(a, 0, 1) * 255).reshape(h, w).astype(np.uint8)).save(os.path.join(PUB, 'planets', 'clouds.jpg'), quality=78, optimize=True); return 'clouds'


def saturn():
    """Saturn's soft bands, made up in its real colours"""
    w, h = 1024, 512; p, lat = sphere(w, h); y = lat + .012 * (octaves(p * np.array([3, 9, 3]), 3, 3) - .5); band = lambda f, s: noise(np.stack([y * f, y * 0 + s, y * 0], -1), 9)
    t = .5 + .55 * (band(7, 1.5) - .5) + .30 * (band(21, 4.5) - .5) + .12 * (band(58, 7.5) - .5) - .10 * np.abs(np.sin(lat)) ** 3; t = np.clip(t, 0, 1)[:, None]
    dark, mid, pale = (np.array(c, float) for c in ((176, 138, 88), (214, 182, 128), (243, 224, 180))); c = np.where(t < .5, dark + (mid - dark) * t * 2, mid + (pale - mid) * (t * 2 - 1)); c[np.abs(lat) > 1.25] *= .93
    Image.fromarray(np.clip(c, 0, 255).reshape(h, w, 3).astype(np.uint8)).save(os.path.join(PUB, 'planets', 'saturn.jpg'), quality=82, optimize=True); return 'saturn'


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    from concurrent.futures import ProcessPoolExecutor
    cache, want = sys.argv[1], sys.argv[2:]
    for d in ('places', 'mat', 'planets'): os.makedirs(os.path.join(PUB, d), exist_ok=True)
    os.makedirs(cache, exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        jobs = [ex.submit(place, cache, n) for n in PLACES if not want or n in want] + [ex.submit(mat, cache, n) for n in MATS if not want or n in want]
        jobs += [ex.submit(f) for f in (clouds, saturn) if not want or f.__name__ in want]
        for j in jobs: print(j.result())
