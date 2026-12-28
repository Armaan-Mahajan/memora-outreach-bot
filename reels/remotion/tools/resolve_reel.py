#!/usr/bin/env python3
"""Puts a reel on the clock: resolve_reel.py PLAN_DIR VOICE_DIR [CAPTURE_DIR]

  in   plan.json, scene.ts · line-N.* with their timings and manifest.json (voice/tts.mjs) · clip.mp4 and events.json of a recording
  out  src/reels/<slug>/{resolved.json, scene.ts and the files it imports, vo/} and, for an app reel, public/reels/<slug>/clip.mp4

The rules, in beats of the track:
- Line 1 starts at 0.15 s; every other line starts on a half-beat, a breath after the line before it.
- A shot cuts on the last half-beat before the word it hangs on (or its line's first word), never after it.
- The end card comes on a bar line with the music's closing hit, 0.2 s before "To learn more, sign up today"; the reel ends
  1.1 s after the last word. The half-beats this needs are spread over the shortest pauses, one before the answer first.
- 35 to 40 s. A take that runs a little over or under is played up to 8 % faster or 5 % slower; beyond that this stops and says
  how many words to cut or add.
Places in a recording are named like click:generate-0.4, outline_open+2 or click:sidebar#2 (see anchor)."""
import json, math, re, shutil, subprocess, sys, wave
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; TRACKS = json.loads((HERE.parent.parent / 'sound/tracks/tracks.json').read_text())
SR = 48000; FIRST, GAP, CARD, TAIL, FRAME = .15, .12, .2, 1.1, 1 / 30
SHORT, LONG, SLACK = 35., 40., .26            # reel length, and how much longer than needed the average pause may get (s)
WINDOW = (5., 8.); FASTEST = 2.
bare = lambda w: re.sub(r'[^\w]', '', w.lower())
TAG = re.compile(r'\[[^\[\]\n]{1,40}\]'); shown = lambda t: ' '.join(TAG.sub(' ', t).split())      # [short pause] is for the voice only


def die(m): sys.exit(f'timing: {m}')


def probe(p): return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)], capture_output=True, text=True).stdout or 0)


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
    key, on = [], False
    for w in text.split(): on = on or w.lstrip('"“(\'').startswith('*'); key.append(on); on = on and not re.search(r'\*[^\w*]*$', w[1:] if w.startswith('*') else w)
    if [bare(w['w']) for w in out] != [bare(w) for w in text.split()]: die(f'the voice does not say the script: "{" ".join(w["w"] for w in out)}" for "{text}"')
    return [{**w, **({'key': True} if k else {})} for w, k in zip(out, key)]


def sound(p, *more):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(p), *more, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True)
    if r.returncode or not r.stdout: die(f'{p}: no sound in it ({r.stderr.decode()[-160:].strip()})')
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


def schedule(L, beat, tempo, pay):
    """→ (when each line's first word sounds, end card, length, the longest average pause needed); L: speech length of each line at normal speed"""
    half = beat / 2; bar = 4 * beat; d = [x / tempo for x in L]; at = [FIRST]; up = lambda t: math.ceil(t / half - 1e-6) * half
    for i in range(1, len(d) - 1): at.append(up(at[-1] + d[i - 1] + GAP))
    free = at[-1] + d[-2] + .1; card = math.ceil(free / bar - 1e-6) * bar
    if card + CARD + d[-1] + TAIL < SHORT: card = math.ceil((SHORT - CARD - d[-1] - TAIL) / bar - 1e-6) * bar
    left = int((card - free) / half + 1e-6); extra = left * half / max(1, len(at) - 1)
    for k in range(left):       # one more half-beat before the line that follows the shortest pause; the answer is worth a pause of its own
        gap = [at[i] - at[i - 1] - d[i - 1] - (.3 if i == pay else 0) for i in range(1, len(at))]
        if not gap: break
        i = int(np.argmin(gap)) + 1; at = at[:i] + [t + half for t in at[i:]]
    return at + [card + CARD], card, card + CARD + d[-1] + TAIL, extra


def anchor(evs, spec):
    """rec_start | rec_end | <event> | click:<target>, then #<which one> and + or - seconds → seconds into the recording"""
    m = re.fullmatch(r'(click:[a-z0-9_]+|[a-z0-9_]+)(?:#(\d+))?([+-]\d+(?:\.\d+)?)?', str(spec).strip()); names = sorted({('click:' + e['target']) if e['type'] == 'click' and e.get('target') else e['type'] for e in evs})
    if not m: die(f'app: cannot read "{spec}" (like click:generate-0.4)')
    hit = [e for e in evs if (e['type'] == 'click' and e.get('target') == m[1][6:] if m[1].startswith('click:') else e['type'] == m[1])]; n = int(m[2] or 1)
    if len(hit) < n: die(f'app: "{spec}" happens {len(hit)} time(s) in the recording. It has: {", ".join(names)}')
    return hit[n - 1]['t'] - next(e['t'] for e in evs if e['type'] == 'rec_start') + float(m[3] or 0)


def resolve(plan_dir, voice_dir, cap_dir=None, root=ROOT):
    plan_dir, voice_dir, root = Path(plan_dir), Path(voice_dir), Path(root); plan = json.loads((plan_dir / 'plan.json').read_text()); slug = plan['slug']
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,60}', slug): die(f'slug "{slug}" must be lowercase letters, digits and hyphens')
    if plan.get('track') not in TRACKS: die(f'track {plan.get("track")!r}: there is {", ".join(TRACKS)}')
    beat = 60 / TRACKS[plan['track']]['bpm']; half = beat / 2; script = plan['vo']['lines']; man = json.loads((voice_dir / 'manifest.json').read_text())['lines']; ids = [l['id'] for l in script]
    if len(man) != len(script): die(f'the voice has {len(man)} lines, the plan {len(script)}: voice it again')
    if len(set(ids)) < len(ids): die('two lines have the same id')
    W, X = [], []
    for l, m in zip(script, man): w = words_of(json.loads((voice_dir / f'line-{m["n"]}.json').read_text()), l['text']); x = sound(voice_dir / m['file']); heard(x, w); W.append(w); X.append(x)
    if plan.get('payoff') not in ids: die(f'payoff "{plan.get("payoff")}" is not a line. Lines: {", ".join(ids)}')
    pay = ids.index(plan['payoff']); L = [w[-1]['e'] - w[0]['s'] for w in W]; rate = sum(map(len, W)) / sum(L); fit = None
    base = schedule(L, beat, 1, pay)
    for tempo in ([1, 1.02, 1.04, 1.06, 1.08] if base[2] > LONG else [1, .98, .96, .95]):
        s = schedule(L, beat, tempo, pay)
        if SHORT <= s[2] <= LONG and s[3] <= SLACK: fit = tempo, s; break
    if not fit:
        if base[2] > LONG: die(f'{base[2]:.1f} s at normal speed, over {LONG:.0f}: cut about {max(3, math.ceil((base[2] / 1.05 - LONG + 1) * rate))} words, then voice it again')
        spare = base[3] * (len(L) - 2); die(f'the voice fills only {base[2] - spare:.1f} s of at least {SHORT:.0f}: add about {max(3, math.ceil((spare - SLACK * .5 * (len(L) - 2)) * rate))} words, then voice it again')
    tempo, (at, card, dur, _) = fit; src = root / 'src/reels' / slug; shutil.rmtree(src, ignore_errors=True); (src / 'vo').mkdir(parents=True); r3 = lambda x: round(float(x), 3); lines = []
    for l, m, w, x, t in zip(script, man, W, X, at):
        s0 = w[0]['s']; f = f'line-{m["n"]}.wav'; place = t - s0 / tempo
        if tempo != 1: x = sound(voice_dir / m['file'], '-af', f'atempo={tempo}')
        if place < 0: x = x[int(-place * SR):]; place = 0.                 # line 1's own silence is longer than the time before it: the file starts later
        with wave.open(str(src / 'vo' / f), 'wb') as o: o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes(x.tobytes())
        lines.append({'id': l['id'], 'at': r3(place), 'dur': r3(len(x) / SR), 'file': f, 'text': shown(l['text'].replace('*', '')), 'words': [{**q, 's': r3(t + (q['s'] - s0) / tempo), 'e': r3(t + (q['e'] - s0) / tempo)} for q in w]})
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
        w = when(s, f'shot "{s["id"]}"'); t = 0. if i == 0 else math.floor((w + FRAME) / half + 1e-6) * half
        if i == 0 and s['on'] != ids[0]: die(f'the first shot ("{s["id"]}") must be on the first line ("{ids[0]}")')
        if shots and t < shots[-1]['at'] + half - 1e-6: die(f'shot "{s["id"]}" cuts at {t:.2f} s, before or together with "{shots[-1]["id"]}" ({shots[-1]["at"]:.2f} s): put the shots in the order they are said, at least a word or two apart')
        if t >= card - half: die(f'shot "{s["id"]}" comes with the end card ({card:.2f} s)')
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
    P = next((s['at'] for s in shots if by[plan['payoff']]['words'][0]['s'] - half - .04 <= s['at'] <= by[plan['payoff']]['words'][0]['s'] + FRAME), None)
    if P is None: die(f'the answer needs a picture of its own: start a shot on the payoff line ("{plan["payoff"]}")')
    R = {'slug': slug, 'kind': plan['kind'], 'track': plan['track'], 'bpm': TRACKS[plan['track']]['bpm'], 'beat': round(beat, 5), 'tempo': tempo, 'dur': r3(dur), 'end_card': r3(card), 'payoff': P, 'hook': plan.get('hook', ''), 'lines': lines, 'shots': shots, 'sounds': sounds,
         'cover': {'t': r3(in_shot(plan['cover'], 'cover'))}, 'slides': [{**{k: v for k, v in s.items() if k not in ('shot', 'word', 'at')}, 't': r3(in_shot(s, f'carousel slide {i + 1}'))} for i, s in enumerate(plan.get('carousel', []))]}

    if plan['kind'] == 'app':
        if not cap_dir: die('an app reel needs a recording')
        a = plan['app']; evs = json.loads((Path(cap_dir) / 'events.json').read_text())['events']; clip = probe(Path(cap_dir) / 'clip.mp4'); lo, hi = max(0., anchor(evs, a['from'])), min(clip, anchor(evs, a['to'])); names = [a['on'], *a.get('lines', [])]
        for n in names:
            if n not in by: die(f'app: there is no line "{n}". Lines: {", ".join(ids)}')
        k = max(ids.index(n) for n in names); t = math.floor((by[a['on']]['words'][0]['s'] + FRAME) / half + 1e-6) * half; end = card if k + 1 >= len(ids) - 1 else math.floor((lines[k + 1]['words'][0]['s'] + FRAME) / half + 1e-6) * half; end = max(end, min(t + WINDOW[0], card)); long = end - t
        if long > WINDOW[1]: end = max(t + WINDOW[1], lines[k]['words'][-1]['e']); long = end - t
        if long > WINDOW[1] + .6: die(f'app: the window would stay {long:.1f} s, at most {WINDOW[1]:.0f}: say less over it')
        if long < WINDOW[0] - .05: die(f'app: the window would stay only {long:.1f} s, at least {WINDOW[0]:.0f}: put it on an earlier line or add a line to it')
        if hi - lo > FASTEST * long + .05: die(f'app: {hi - lo:.1f} s of recording in {long:.1f} s would need to run {(hi - lo) / long:.1f} times faster, at most {FASTEST:.0f}: choose a shorter piece')
        if hi - lo < long - 1.2: die(f'app: {hi - lo:.1f} s of recording for a window of {long:.1f} s: choose a longer piece')
        pub = root / 'public/reels' / slug; shutil.rmtree(pub, ignore_errors=True); pub.mkdir(parents=True); shutil.copy(Path(cap_dir) / 'clip.mp4', pub / 'clip.mp4')
        R['app'] = {'at': r3(t), 'end': r3(end), 'clip': f'reels/{slug}/clip.mp4', 'from': r3(lo), 'to': r3(hi), 'rate': round(max(1., (hi - lo) / long), 3), 'length': r3(clip), 'events': evs, **({'view': a['view']} if a.get('view') else {})}
    for f in [*plan_dir.glob('*.ts'), plan_dir / 'data.json']:          # what a scene may import (lint_scene.py)
        if f.exists(): shutil.copy(f, src / f.name)
    (src / 'resolved.json').write_text(json.dumps(R, ensure_ascii=False, indent=1)); return R


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4): sys.exit(__doc__)
    R = resolve(*sys.argv[1:4]); print(f"timing: {R['dur']:.1f} s on {R['track']}{f', voice at {R['tempo']:.2f} x' if R['tempo'] != 1 else ''}; {len(R['shots'])} shots, longest {max(min(s['end'], R['end_card']) - s['at'] for s in R['shots']):.1f} s; answer at {R['payoff']:.1f} s, end card at {R['end_card']:.1f} s")
