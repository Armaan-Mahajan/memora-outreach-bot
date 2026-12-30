#!/usr/bin/env python3
"""Puts a reel on the clock: resolve_reel.py PLAN_DIR VOICE_DIR [CAPTURE_DIR]

  in   plan.json, scene.ts · line-N.* with their timings and manifest.json (voice/tts.mjs) · clip.mp4 and events.json of a recording
  out  src/reels/<slug>/{resolved.json, scene.ts and the files it imports, vo/} and, for an app reel, public/reels/<slug>/clip.mp4

The rules, in beats of the track:
- Line 1 starts at 0.15 s, every other line a short breath after the line before it: the same one all the way through, 0.24 to
  0.36 s. The answer waits for the next half-beat, where its hit is.
- A shot cuts on the last quarter-beat before the word it hangs on (or its line's first word), never after it.
- The end card comes on a beat with the music's closing hit, 0.2 s before "To learn more, sign up today"; the reel ends 1.1 s
  after the last word. The breath is the one that makes these two wait least.
- A silence inside a line is cut to two thirds, 0.35 s at most.
- A music reel has no voice: its lines stand on the screen, 2 s or longer each (4 beats, by their words, or "beats" in the plan), a word
  every half beat. The answer and the end card come at the start of a bar; 15 to 28 s.
- The app window is there for one line. Its piece of the recording is played as fast as it takes to be over 0.8 s before the
  window goes, so what got built still stands for a moment.
- A story reel (55 to 80 s) and an education reel (18 to 36 s) run round: no end card, no fade. The length is a whole number of bars,
  the last word is over about 1.3 s before the end, and the last shot runs into the first one.
- Before December 31, 2026: 35 to 40 s, a story 32 to 42. A take that runs a little over or under is played up to 8 % faster or 5 % slower; beyond that this stops and says
  how many words to cut or add.
Places in a recording are named like click:generate-0.4, outline_open+2 or click:sidebar#2 (see anchor)."""
import json, math, re, shutil, subprocess, sys, wave
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'plan'))
from two_kinds import RULES
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; TRACKS = json.loads((HERE.parent.parent / 'sound/tracks/tracks.json').read_text())
SR = 48000; FIRST, CARD, TAIL, FRAME = .15, .2, 1.1, 1 / 30; BREATH = [.24 + .01 * i for i in range(13)]      # the pause between two lines (s): one of these
SHORT, LONG = 35., 40.      # reel length (s)
LENGTHS = {'story': (32., 42.)}; QUICK = {'story': [.10 + .01 * i for i in range(17)]}      # a story leaves less time between two lines
ROUND = {k: v['seconds'] for k, v in RULES.items()}; START, REST, NEAR, BAR = .12, 1.35, .25, 4      # reels that run round (s): when line 1 starts · from the last word to the end · how much less will do · beats the length is a multiple of
SILENT = (15., 28.); READ, AFTER = .5, 1.4      # a reel without a voice (s) · beats a word takes to come, and beats a line still stands after its last one
QUIET, KEEP, PAUSE = .22, .65, .35           # a silence inside a line longer than this is cut to this share of it, and to this at most (s)
WINDOW = (2.5, 6.); FASTEST = 10.; HOLD = .8  # the app window (s), how much faster it may play, how long the finished thing stands
bare = lambda w: re.sub(r'[^\w]', '', w.lower())
TAG = re.compile(r'\[[^\[\]\n]{1,40}\]'); shown = lambda t: ' '.join(TAG.sub(' ', t).split())      # [short pause] is for the voice only


def die(m): sys.exit(f'timing: {m}')


def probe(p): return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)], capture_output=True, text=True).stdout or 0)


def keys(text):
    """for each word of a line: is it a *key word*?"""
    key, on = [], False
    for w in text.split(): on = on or w.lstrip('"“(\'').startswith('*'); key.append(on); on = on and not re.search(r'\*[^\w*]*$', w[1:] if w.startswith('*') else w)
    return key


def silent(script, beat, pay):
    """→ (lines, end card, length) of a reel without a voice: each line stands for an even number of beats, and its words come in on the half beats"""
    T = [shown(l['text']) for l in script]; n = [l.get('beats') or max(4, 2 * math.ceil((READ * len(t.split()) + AFTER) / 2)) for l, t in zip(script, T)][:-1]
    for i in (pay, len(n)): n[i - 1] += 2 * (sum(n[:i]) % 4 > 0)          # the answer and the end card open a bar
    at = [sum(n[:i]) * beat for i in range(len(n) + 1)]; card = at[-1]; dur = card + 3.2; step = [READ * beat] * len(n) + [.2]; at[-1] += CARD; low, high = SILENT; r3 = lambda x: round(float(x), 3)
    if dur > high: die(f'{dur:.1f} s, {high:.0f} at most: fewer lines, or fewer beats on one')
    if dur < low: die(f'{dur:.1f} s, at least {low:.0f}: another line, or more "beats" where the picture needs time')
    return [{'id': l['id'], 'at': r3(a), 'dur': r3((at[i + 1] if i < len(n) else dur) - a), 'text': t.replace('*', ''), 'words': [{'w': w.replace('*', ''), 's': r3(a + j * step[i]), 'e': r3(a + (j + 1) * step[i]), **({'key': True} if k else {})} for j, (w, k) in enumerate(zip(t.split(), keys(t)))]}
            for i, (l, t, a) in enumerate(zip(script, T, at))], card, dur


def words_of(j, text):
    """the spoken words with their times in the line's file; *marked* words of the script are key words"""
    a = j['alignment']; ch = a['characters']; skip = set(); out = []; cur, s0, e0 = '', None, 0.
    text = shown(text)
    for m in TAG.finditer(''.join(ch)): skip.update(range(m.start(), m.end()))
    for k, (c, s, e) in enumerate(zip(ch, a['character_start_times_seconds'], a['character_end_times_seconds'])):
        if k in skip or c.isspace() or c == '*':
            if cur and c != '*': out.append({'w': cur, 's': s0, 'e': e0}); cur = ''
            continue
        if not cur: s0 = s
        cur += c; e0 = e
    if cur: out.append({'w': cur, 's': s0, 'e': e0})
    key = keys(text)
    if [bare(w['w']) for w in out] != [bare(w) for w in text.split()]: die(f'the voice does not say the script: "{" ".join(w["w"] for w in out)}" for "{text}"')
    return [{**w, **({'key': True} if k else {})} for w, k in zip(out, key)]


def sound(p, *more):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(p), *more, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True)
    if r.returncode or not r.stdout: die(f'{p}: no sound in it ({r.stderr.decode()[-160:].strip()})')
    return np.frombuffer(r.stdout, '<i2')


def faster(x, tempo):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-i', '-', '-af', f'atempo={tempo}', '-f', 's16le', '-'], input=x.astype('<i2').tobytes(), capture_output=True)
    if r.returncode or not r.stdout: die(f'the voice cannot be played {tempo} x: {r.stderr.decode()[-160:].strip()}')
    return np.frombuffer(r.stdout, '<i2')


def heard(x, words):
    """moves the first word's start and the last word's end to where the sound really starts and stops (timings can be 50 ms off)"""
    h = SR // 200; n = len(x) // h
    if n < 4: return
    e = 10 * np.log10(((x[:n * h].reshape(n, h) / 32768) ** 2).mean(1) + 1e-9); on = np.flatnonzero(e > np.percentile(e, 90) - 28) * h / SR
    if not len(on): return
    a, b = on[0], on[-1] + h / SR
    if abs(a - words[0]['s']) < .2 and a < words[0]['e'] - .03: words[0]['s'] = a
    if abs(b - words[-1]['e']) < .25 and b > words[-1]['s'] + .05: words[-1]['e'] = b


def tighten(x, words):
    """→ the line with its long silences shortened; the words after them move forward"""
    h = SR // 200; n = len(x) // h
    if n < 4: return x
    e = 10 * np.log10(((x[:n * h].reshape(n, h) / 32768) ** 2).mean(1) + 1e-9); on = np.flatnonzero(e > np.percentile(e, 90) - 28); f = SR // 200; ramp = np.linspace(0, 1, f)
    for a, b in reversed([(a + 1, b) for a, b in zip(on, on[1:]) if (b - a - 1) * h / SR > QUIET]):
        cut = (b - a) * h - int(min(PAUSE, KEEP * (b - a) * h / SR) * SR); m = (a + b) * h // 2; p, q = m - cut // 2, m - cut // 2 + cut; l, r = x[:p].astype(float), x[q:].astype(float); l[-f:] *= 1 - ramp; r[:f] *= ramp; x = np.concatenate([l, r]).astype('<i2')
        for w in words: w.update({k: w[k] - cut / SR if w[k] >= q / SR else min(w[k], p / SR) for k in ('s', 'e')})
    return x


def schedule(L, beat, tempo, pay, breath):
    """→ (when each line's first word sounds, end card, length, how much the answer and the end card wait for their beat); L: speech length of each line at normal speed"""
    d = [x / tempo for x in L]; at = [FIRST]; up = lambda t, s: math.ceil(t / s - 1e-6) * s; wait = 0.
    for i in range(1, len(d) - 1):
        t = at[-1] + d[i - 1] + breath
        if i == pay: wait += up(t, beat / 2) - t; t += wait
        at.append(t)
    free = at[-1] + d[-2] + breath - CARD; card = up(free, beat); return at + [card + CARD], card, card + CARD + d[-1] + TAIL, max(wait, card - free) + .5 * (wait + card - free)


def best(L, beat, tempo, pay, shape=None):
    """the breath whose reel has the right length and waits least for the beat, a middling one if there is little between them"""
    low, high = LENGTHS.get(shape, (SHORT, LONG)); usual = .16 if shape in QUICK else .3
    return min((s for g in QUICK.get(shape, BREATH) if low <= (s := schedule(L, beat, tempo, pay, g) + (g,))[2] <= high), key=lambda s: s[3] + abs(s[4] - usual), default=None)


def around(L, beat, pay, low, high):
    """a reel that runs round → (speed, when each line's first word sounds, length), or how long it is at normal speed if nothing fits. The length is
    a whole number of bars, so that the music runs into its own start; of all breaths and speeds this takes the ones that leave the least to wait"""
    bar = BAR * beat; fits = []
    for tempo in (1, 1.02, 1.04, 1.06):
        for g in [.07 + .01 * i for i in range(20)]:
            at = [START]
            for i in range(1, len(L)): t = at[-1] + L[i - 1] / tempo + g; at.append(math.ceil(t / (beat / 2) - 1e-6) * beat / 2 if i == pay else t)
            end = at[-1] + L[-1] / tempo; dur = math.ceil((end + REST - NEAR) / bar - 1e-6) * bar
            if low <= dur <= high: fits.append((abs(dur - end - REST) + 2 * abs(g - .13) + 4 * (tempo - 1), tempo, at, dur))
    return min(fits)[1:] if fits else START + sum(L) + .13 * (len(L) - 1) + REST


def anchor(evs, spec):
    """rec_start | rec_end | <event> | click:<target>, then #<which one> and + or - seconds → seconds into the recording"""
    m = re.fullmatch(r'(click:[a-z0-9_]+|[a-z0-9_]+)(?:#(\d+))?([+-]\d+(?:\.\d+)?)?', str(spec).strip()); names = sorted({('click:' + e['target']) if e['type'] == 'click' and e.get('target') else e['type'] for e in evs})
    if not m: die(f'app: cannot read "{spec}" (like click:generate-0.4)')
    hit = [e for e in evs if (e['type'] == 'click' and e.get('target') == m[1][6:] if m[1].startswith('click:') else e['type'] == m[1])]; n = int(m[2] or 1)
    if len(hit) < n: die(f'app: "{spec}" happens {len(hit)} time(s) in the recording. It has: {", ".join(names)}')
    return hit[n - 1]['t'] - next(e['t'] for e in evs if e['type'] == 'rec_start') + float(m[3] or 0)


def spoken(script, voice_dir, beat, pay, shape, turn=None):
    """→ (lines, end card, length, speed, the sound of each line) of a reel with a voice; turn: (shortest, longest) of one that runs round"""
    man = json.loads((voice_dir / 'manifest.json').read_text())['lines']
    if len(man) != len(script): die(f'the voice has {len(man)} lines, the plan {len(script)}: voice it again')
    W, X = [], []
    for l, m in zip(script, man): w = words_of(json.loads((voice_dir / f'line-{m["n"]}.json').read_text()), l['text']); x = sound(voice_dir / m['file']); heard(x, w); x = tighten(x, w); W.append(w); X.append(x)
    L = [w[-1]['e'] - w[0]['s'] for w in W]; rate = sum(map(len, W)) / sum(L); fit = None
    if turn:
        low, high = turn; s = around(L, beat, pay, low, high)
        if isinstance(s, tuple): fit = s[0], (s[1], s[2] + .11, s[2])
        base = (0, 0, s)
    else: low, high = LENGTHS.get(shape, (SHORT, LONG)); base = schedule(L, beat, 1, pay, .16 if shape in QUICK else .3)
    for tempo in () if turn else ([1, 1.02, 1.04, 1.06, 1.08] if base[2] > high else [1, .98, .96, .95]):
        s = best(L, beat, tempo, pay, shape)
        if s: fit = tempo, s; break
    if not fit:
        if base[2] > high: die(f'{base[2]:.1f} s at normal speed, over {high:.0f}: cut about {max(3, math.ceil((base[2] / 1.05 - high + 1) * rate))} words, then voice it again')
        die(f'the voice fills only {base[2]:.1f} s of at least {low:.0f}: add about {max(3, math.ceil((low + .8 - base[2]) * rate))} words, then voice it again')
    tempo, (at, card, dur, *_) = fit; r3 = lambda x: round(float(x), 3); lines, out = [], []
    for l, m, w, x, t in zip(script, man, W, X, at):
        s0 = w[0]['s']; f = f'line-{m["n"]}.wav'; place = t - s0 / tempo
        if tempo != 1: x = faster(x, tempo)
        if place < 0: x = x[int(-place * SR):]; place = 0.                 # line 1's own silence is longer than the time before it: the file starts later
        out.append(x)
        lines.append({'id': l['id'], 'at': r3(place), 'dur': r3(len(x) / SR), 'file': f, 'text': shown(l['text'].replace('*', '')), 'words': [{**q, 's': r3(t + (q['s'] - s0) / tempo), 'e': r3(t + (q['e'] - s0) / tempo)} for q in w]})
    return lines, card, dur, tempo, out


def resolve(plan_dir, voice_dir, cap_dir=None, root=ROOT):
    plan_dir, voice_dir, root = Path(plan_dir), Path(voice_dir), Path(root); plan = json.loads((plan_dir / 'plan.json').read_text()); slug = plan['slug']
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,60}', slug): die(f'slug "{slug}" must be lowercase letters, digits and hyphens')
    if plan.get('track') not in TRACKS: die(f'track {plan.get("track")!r}: there is {", ".join(TRACKS)}')
    beat = 60 / TRACKS[plan['track']]['bpm']; step = beat / 4; script = plan['vo']['lines']; ids = [l['id'] for l in script]; shape = plan.get('shape'); r3 = lambda x: round(float(x), 3)
    if len(set(ids)) < len(ids): die('two lines have the same id')
    if plan.get('payoff') not in ids: die(f'payoff "{plan.get("payoff")}" is not a line. Lines: {", ".join(ids)}')
    pay = ids.index(plan['payoff']); src = root / 'src/reels' / slug; music = plan['kind'] == 'music'; loop = plan['kind'] in ROUND
    if music: (lines, card, dur), tempo = silent(script, beat, pay), 1
    else: lines, card, dur, tempo, X = spoken(script, voice_dir, beat, pay, shape, ROUND.get(plan['kind']))
    shutil.rmtree(src, ignore_errors=True); (src / 'vo').mkdir(parents=True)
    for l, x in zip(lines, [] if music else X):
        with wave.open(str(src / 'vo' / l['file']), 'wb') as o: o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes(x.tobytes())
    by = {l['id']: l for l in lines}

    def when(x, who):
        """the start of the word (or line) something hangs on"""
        l = by.get(x.get('on'))
        if not l: die(f'{who}: there is no line "{x.get("on")}". Lines: {", ".join(ids)}')
        if 'word' not in x: return l['words'][0]['s']
        hit = [w for w in l['words'] if bare(w['w']) == bare(x['word'])]; n = int(x.get('n', 1))
        if len(hit) < n: die(f'{who}: "{x["word"]}" is said {len(hit)} time(s) in line "{l["id"]}": {" ".join(bare(w["w"]) for w in l["words"])}')
        return hit[n - 1]['s']

    shots = []
    for i, s in enumerate(plan['shots']):
        w = when(s, f'shot "{s["id"]}"'); t = 0. if i == 0 else math.floor((w + FRAME) / step + 1e-6) * step
        if i == 0 and s['on'] != ids[0]: die(f'the first shot ("{s["id"]}") must be on the first line ("{ids[0]}")')
        if shots and t < shots[-1]['at'] + step - 1e-6: die(f'shot "{s["id"]}" cuts at {t:.2f} s, before or together with "{shots[-1]["id"]}" ({shots[-1]["at"]:.2f} s): put the shots in the order they are said, at least a word or two apart')
        if t >= card - step: die(f'shot "{s["id"]}" comes with the end card ({card:.2f} s)')
        shots.append({'id': s['id'], 'place': s['place'], 'at': r3(t)})
    if len({s['id'] for s in shots}) < len(shots): die('two shots have the same id')
    for a, b in zip(shots, shots[1:] + [{'at': r3(dur)}]): a['end'] = b['at']
    sid = {s['id']: s for s in shots}

    def in_shot(x, who):
        s = sid.get(x.get('shot'))
        if not s: die(f'{who}: there is no shot "{x.get("shot")}". Shots: {", ".join(sid)}')
        end = min(s['end'], card)
        if 'word' in x:
            hit = [w for l in lines for w in l['words'] if bare(w['w']) == bare(x['word']) and s['at'] - .05 <= w['s'] < s['end']]
            if not hit: die(f'{who}: "{x["word"]}" is not said during shot "{s["id"]}"')
            return min(hit[0]['s'] + .45, end - .05)
        return min(max(s['at'] + float(x.get('at', .6)) * (end - s['at']), s['at'] + .05), end - .05)

    sounds = []
    for i, s in enumerate(plan.get('sounds', [])):
        who = f'sound {i + 1} ({s.get("play")})'
        if 'shot' in s and s['shot'] not in sid: die(f'{who}: there is no shot "{s["shot"]}". Shots: {", ".join(sid)}')
        t = (sid[s['shot']]['at'] if 'shot' in s else when(s, who)) + float(s.get('after', 0)); sounds.append({**{k: v for k, v in s.items() if k not in ('on', 'word', 'n', 'shot', 'after')}, 'at': r3(t)})
    P = next((s['at'] for s in shots if by[plan['payoff']]['words'][0]['s'] - beat / 2 - .04 <= s['at'] <= by[plan['payoff']]['words'][0]['s'] + FRAME), None)
    if P is None: die(f'the answer needs a picture of its own: start a shot on the payoff line ("{plan["payoff"]}")')
    hush = [r3(max(0, when(h, f'hush.{k}') + float(h.get('after', 0)))) for k in ('from', 'to') for h in [plan['hush'][k]]] if plan.get('hush') else None      # the music stops here: a joke lands better in silence
    R = {'slug': slug, 'kind': plan['kind'], 'shape': shape, 'track': plan['track'], 'bpm': TRACKS[plan['track']]['bpm'], 'beat': round(beat, 5), 'tempo': tempo, 'dur': r3(dur), **({'loop': True} if loop else {}), 'end_card': r3(card), 'payoff': P, 'hook': plan.get('hook', ''), **({'hush': hush} if hush else {}), 'lines': lines, 'shots': shots, 'sounds': sounds,
         'cover': {'t': r3(in_shot(plan['cover'], 'cover'))}}

    if plan['kind'] == 'app':
        if not cap_dir: die('an app reel needs a recording')
        a = plan['app']; evs = json.loads((Path(cap_dir) / 'events.json').read_text())['events']; clip = probe(Path(cap_dir) / 'clip.mp4'); lo, hi = max(0., anchor(evs, a['from'])), min(clip, anchor(evs, a['to']))
        if a['on'] not in by: die(f'app: there is no line "{a["on"]}". Lines: {", ".join(ids)}')
        k = ids.index(a['on']); t = math.floor((by[a['on']]['words'][0]['s'] + FRAME) / step + 1e-6) * step; end = card if k + 1 >= len(ids) - 1 else math.floor((lines[k + 1]['words'][0]['s'] + FRAME) / step + 1e-6) * step; long = end - t; play = long - HOLD
        if long > WINDOW[1]: die(f'app: the window would stay {long:.1f} s, at most {WINDOW[1]:.0f}: say less over it')
        if long < WINDOW[0] - .05: die(f'app: the window would stay only {long:.1f} s, at least {WINDOW[0]}: say a little more over it')
        if hi - lo > FASTEST * play + .05: die(f'app: {hi - lo:.1f} s of recording in {play:.1f} s would need to run {(hi - lo) / play:.1f} times faster, at most {FASTEST:.0f}: choose a shorter piece')
        if hi - lo < play - .8: die(f'app: {hi - lo:.1f} s of recording for a window of {long:.1f} s: choose a longer piece')
        pub = root / 'public/reels' / slug; shutil.rmtree(pub, ignore_errors=True); pub.mkdir(parents=True); shutil.copy(Path(cap_dir) / 'clip.mp4', pub / 'clip.mp4')
        R['app'] = {'at': r3(t), 'end': r3(end), 'clip': f'reels/{slug}/clip.mp4', 'from': r3(lo), 'to': r3(hi), 'rate': round(max(1., (hi - lo) / play), 3), 'length': r3(clip), 'events': evs, **({'view': a['view']} if a.get('view') else {})}
    for f in [*plan_dir.glob('*.ts'), plan_dir / 'data.json']:          # what a scene may import (lint_scene.py)
        if f.exists(): shutil.copy(f, src / f.name)
    (src / 'resolved.json').write_text(json.dumps(R, ensure_ascii=False, indent=1)); return R


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4): sys.exit(__doc__)
    R = resolve(*sys.argv[1:4]); print(f"timing: {R['dur']:.1f} s on {R['track']}{f', voice at {R['tempo']:.2f} x' if R['tempo'] != 1 else ''}; {len(R['shots'])} shots, longest {max(min(s['end'], R['end_card']) - s['at'] for s in R['shots']):.1f} s; answer at {R['payoff']:.1f} s, {'and it runs into its own start' if R.get('loop') else 'end card at %.1f s' % R["end_card"]}")
