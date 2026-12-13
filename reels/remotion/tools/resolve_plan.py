# resolve_plan.py <plan_dir> <capture_out_dir> <tts_dir>
#
# Turns a planner-written reel plan + the real recording into the exact clock the reel's code renders against:
#   src/reels/<slug>/resolved.json   segments (reel seconds), recording clip slice per footage segment, event marks, placed voiceover
#   src/reels/<slug>/*.tsx            the plan's own Remotion code, copied in
#   public/reels/<slug>/clip.mp4, vo/  media
#
# Anchors (used by footage segments and voiceover lines) name a moment in the RECORDING:
#   rec_start | rec_end | <event type> | click:<target>   optionally  #<n> (n-th occurrence, 1-based)  and  +<s> / -<s>
#   e.g. "rec_start+0.5", "results_open+2", "click:generate-0.4", "click:sidebar#2"
# Voiceover line timing (exactly one of):
#   "at": "seg:<id>+<s>"        seconds after segment <id> starts
#   "at": "ev:<anchor>"         when that recording moment is on screen (must fall inside a footage segment)
#   "end": "end-<s>"            the line ENDS <s> seconds before the timeline's end
#   "at": "next"                right after the line before it (GAP later): how a teach scene's lines follow each other
# A line may carry an "id" (lowercase, unique): the reel's code finds its timing by it (teach kit beats: B.line('<id>')).
# A scene's "dur" may be "fit" (optional "min", default FIT_MIN s): it lasts until the last of ITS lines ends + FIT_PAD s.
# Its lines are the ones timed "seg:<that scene>…" and the "next" lines that follow them.
# Thumbnail (the Instagram cover and the YouTube Shorts thumbnail): plan "thumbnail": {"seg": "<id>", "at": 0..1, "title": true}
# = how far through that segment; optional "thumbnail_alt" the same way. It must show the app in action: the segment is a
# FOOTAGE segment and the frame comes after the recording has done something (a click, typing, a key press or a named mark),
# never the untouched first page. "title" (default true) lays the hook over that frame, on the cover only (kit ReelShell).
# Default when "thumbnail" is left out: ACT_AFTER s after the last action in the first footage segment that has one.
# The frame must sit >= THUMB_IN s after its segment starts and >= THUMB_OUT s before it ends (entrances and the cut to
# the next segment would catch two states at once).
# Overlapping lines are pushed later (0.15 s gap). Every reel keeps >= TAIL s of picture after the last word:
# if the voice runs long, the last segment is held (footage freezes on its last frame) by up to MAX_HOLD s, else this fails.
import json, os, re, shutil, subprocess, sys

TAIL, MAX_HOLD, GAP = 1.0, 3.0, 0.15
FIT_MIN, FIT_PAD = 2.0, 0.6
THUMB_IN, THUMB_OUT = 0.5, 0.4
ACT_AFTER = 1.0                      # default cover: this long after an action, so the app has reacted
NOT_ACTION = {'rec_start', 'rec_end', 'cut', 'speed', 'nav_fallback', 'scroll'}   # recording bookkeeping, not the app in use
ROOT = os.environ.get('REEL_OUT_ROOT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')   # tests write elsewhere

def die(msg): sys.exit(f'resolve_plan: {msg}')

plan_dir, cap_dir, tts_dir = sys.argv[1:4]
plan = json.load(open(os.path.join(plan_dir, 'plan.json')))
slug = plan['slug']
if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,60}', slug): die(f'slug "{slug}" must be lowercase letters, digits and hyphens')
ev_doc = json.load(open(os.path.join(cap_dir, 'events.json')))
evs = ev_doc['events']
t0 = next(e['t'] for e in evs if e['type'] == 'rec_start'); t_end = next(e['t'] for e in evs if e['type'] == 'rec_end')
clip_dur = t_end - t0

def anchor(spec):
    m = re.fullmatch(r'(click:[a-z0-9_]+|[a-z0-9_]+)(?:#(\d+))?([+-]\d+(?:\.\d+)?)?', spec.strip())
    if not m: die(f'bad anchor "{spec}"')
    name, nth, off = m.group(1), int(m.group(2) or 1), float(m.group(3) or 0)
    if name.startswith('click:'): hits = [e for e in evs if e['type'] == 'click' and e.get('target') == name[6:]]
    else: hits = [e for e in evs if e['type'] == name]
    if len(hits) < nth: die(f'anchor "{spec}": the recording has {len(hits)} "{name}" event(s); known: ' +
                            ', '.join(sorted({("click:" + e["target"]) if e["type"] == "click" and e.get("target") else e["type"] for e in evs})))
    return hits[nth - 1]['t'] - t0 + off

# ── segments ── (a function of the "fit" scenes' lengths, which depend on where their lines land: see "voiceover")
for i, s in enumerate(plan['timeline']):
    sid = s.get('id', '')
    if not re.fullmatch(r'[a-z][a-z0-9_]*', sid) or sid in [x.get('id') for x in plan['timeline'][:i]]: die(f'segment id "{sid}" must be unique, lowercase, start with a letter')
FIT = {s['id'] for s in plan['timeline'] if s['kind'] == 'scene' and s.get('dur') == 'fit'}
def fit_min(sid):
    m = float(next(s for s in plan['timeline'] if s['id'] == sid).get('min', FIT_MIN))
    if not 0.4 <= m <= 15: die(f'scene "{sid}" min {m}s outside 0.4-15 s')
    return m
def layout(fit):
    segs, t = [], 0.0
    for s in plan['timeline']:
        sid = s['id']
        if s['kind'] == 'scene':
            if sid in FIT: d = fit[sid]
            else:
                try: d = float(s['dur'])
                except (TypeError, ValueError, KeyError): die(f'scene "{sid}" dur must be seconds or "fit"')
                if not 0.4 <= d <= 15: die(f'scene "{sid}" dur {d}s outside 0.4-15 s')
            segs.append({'id': sid, 'kind': 'scene', 'start': round(t, 3), 'end': round(t + d, 3)}); t += d
        elif s['kind'] == 'footage':
            a, b = max(0.0, anchor(s['from'])), min(clip_dur, anchor(s['to']))
            if b - a < 0.5: die(f'footage "{sid}" is {b - a:.2f}s long ({s["from"]} → {s["to"]})')
            # "max": the segment may take at most this many reel seconds — a longer slice plays faster (frames dropped) to fit
            mx = s.get('max'); rate = 1.0
            if mx is not None:
                if not 1 <= float(mx) <= 30: die(f'footage "{sid}" max {mx}s outside 1-30 s')
                rate = max(1.0, (b - a) / float(mx))
                if rate > 6: die(f'footage "{sid}" is {b - a:.1f}s of recording for max {mx}s: {rate:.1f}x would be a blur (max 6x) — record it faster (speed x) or shorten the slice')
            seg = {'id': sid, 'kind': 'footage', 'start': round(t, 3), 'end': round(t + (b - a) / rate, 3), 'clipIn': round(a, 3), 'clipOut': round(b, 3)}
            if rate > 1: seg['rate'] = round(rate, 4)
            segs.append(seg); t += (b - a) / rate
        else: die(f'segment "{sid}" kind must be scene or footage')
    return segs, t
fit = {sid: fit_min(sid) for sid in FIT}
segs, total = layout(fit)
if not any(s['kind'] == 'footage' for s in segs): die('the timeline shows no app footage: every reel must show the real app')

def clip_to_reel(ct):
    for s in segs:
        if s['kind'] == 'footage' and s['clipIn'] - 1e-6 <= ct <= s['clipOut'] + 1e-6: return s['start'] + (ct - s['clipIn']) / s.get('rate', 1)
    return None

# Named page regions the director's built-in rules frame (same as the fixed reels in src/Reel.tsx). A plan may override them.
AGENT_REGIONS = {'dialog': {'x': 170, 'y': 32, 'w': 980, 'h': 796}, 'outline': {'x': 190, 'y': 90, 'w': 640, 'h': 430},
                 'toast': {'x': 900, 'y': 16, 'w': 404, 'h': 110}}   # no 'content': the course viewer is shown full-page
RESULTS_REGION = {'results': {'x': 330, 'y': 150, 'w': 660, 'h': 640}}
DEFAULT_REGIONS = {'agent': AGENT_REGIONS, 'course': AGENT_REGIONS, 'quiz': RESULTS_REGION, 'flashcards': RESULTS_REGION}

# ── beats: never frame an empty part of the page ──
# A beat's region is checked against the real recording: the frame the camera settles on must show something
# (text, controls, cards). A blank area (e.g. where a third exam card would be when there are only two) fails here.
LEAD, REACT = 0.45, 0.15
cw = int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width', '-of', 'csv=p=0',
                         os.path.join(cap_dir, 'clip.mp4')], capture_output=True, text=True).stdout.strip() or 0)
def beat_hits(bt):
    pool = [e for e in evs if (e['type'] == 'click' and e.get('target') == bt['ev'][6:])] if bt['ev'].startswith('click:') else [e for e in evs if e['type'] == bt['ev']]
    if not pool: die(f'beat on "{bt["ev"]}": the recording has no such event')
    i = bt.get('i', 0)
    return pool if i == 'all' else pool[i:i + 1] if isinstance(i, int) and i < len(pool) else die(f'beat on "{bt["ev"]}": no occurrence #{i}')
def region_of(bt, e):
    r = bt['region']
    if r == 'WIDE': return None
    if r in ('box', 'click'):
        b = e.get('box')
        if not b: die(f'beat on "{bt["ev"]}" frames region "{r}" but that event recorded no box (put "box": <target> on the marked capture step)')
        if r == 'click': cx, cy = b['x'] + b['w'] / 2, b['y'] + b['h'] / 2; return {'x': cx - 300, 'y': cy - 170, 'w': 600, 'h': 340}
        return b
    if not (isinstance(r, dict) and all(isinstance(r.get(k), (int, float)) for k in 'xywh')): die(f'beat on "{bt["ev"]}": region must be "WIDE", "click", "box" or {{x,y,w,h}}')
    return r
if cw:
    import tempfile
    from PIL import Image
    import numpy as np
    k = cw / 1320
    for bt in plan.get('beats', []):
        for e in beat_hits(bt):
            r = region_of(bt, e)
            if not r: continue
            dt = bt.get('dt', -LEAD if e['type'] == 'click' else REACT)
            tt = min(max(0.0, e['t'] - t0 + dt + 0.5), clip_dur - 0.05)
            with tempfile.TemporaryDirectory() as td:
                fp = os.path.join(td, 'f.png')
                subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{tt:.3f}', '-i', os.path.join(cap_dir, 'clip.mp4'), '-frames:v', '1', fp])
                im = Image.open(fp).convert('L')
            # the middle 70% of the region, clamped to the frame
            x0, y0 = r['x'] + 0.15 * r['w'], r['y'] + 0.15 * r['h']; x1, y1 = r['x'] + 0.85 * r['w'], r['y'] + 0.85 * r['h']
            box_px = [max(0, int(x0 * k)), max(0, int(y0 * k)), min(im.width, int(x1 * k)), min(im.height, int(y1 * k))]
            if box_px[2] - box_px[0] < 8 or box_px[3] - box_px[1] < 8: die(f'beat on "{bt["ev"]}" frames {r}, which is off screen at {tt:.1f}s of the recording')
            a = np.asarray(im.crop(box_px), dtype=float)
            edges = float((np.abs(np.diff(a, axis=1)) > 18).mean() + (np.abs(np.diff(a, axis=0)) > 18).mean())
            if edges < 0.0015:     # a blank page area measures ~0; a sparse card with one line of text ~0.005
                die(f'beat on "{bt["ev"]}" frames an EMPTY area {dict((q, round(r[q])) for q in "xywh")} at {tt:.1f}s of the recording — '
                    'nothing is there on screen. Frame a real element instead: put "box": <target> on that capture step and use region "box".')

# ── voiceover ──
man = json.load(open(os.path.join(tts_dir, 'manifest.json')))
script_lines = plan['vo']['lines']
if len(man['lines']) != len(script_lines): die('voiceover audio does not match the plan (line count) — re-run the voice step')
seen_ids = set()
for k, S in enumerate(script_lines):
    if 'id' in S:
        if not (isinstance(S['id'], str) and re.fullmatch(r'[a-z][a-z0-9_-]*', S['id'])): die(f'voice line {k + 1}: id "{S["id"]}" must be lowercase letters, digits, - or _')
        if S['id'] in seen_ids: die(f'voice line {k + 1}: line id "{S["id"]}" is used twice')
        seen_ids.add(S['id'])
    if S.get('at') == 'next' and k == 0: die('voice line 1 cannot be timed "next" (there is no line before it)')
# which fit scene each line belongs to: timed "seg:<scene>…", or "next" after a line that belongs to it
owner = []
for S in script_lines:
    m = re.match(r'seg:([a-z][a-z0-9_]*)', S.get('at') or '')
    owner.append(m.group(1) if m and m.group(1) in FIT else owner[-1] if S.get('at') == 'next' and owner else None)
durs = [float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(tts_dir, L['file'])],
                             capture_output=True, text=True).stdout) for L in man['lines']]
def place(segs, total):
    ats, prev_end = [], None
    for S, dur in zip(script_lines, durs):
        if 'end' in S:
            m = re.fullmatch(r'end([+-]\d+(?:\.\d+)?)?', S['end']); at = total + float(m.group(1) or 0) - dur if m else die(f'bad end "{S["end"]}"')
        else:
            spec = S['at']
            if spec == 'next': at = prev_end + GAP
            elif spec.startswith('seg:'):
                m = re.fullmatch(r'seg:([a-z][a-z0-9_]*)([+-]\d+(?:\.\d+)?)?', spec)
                sg = next((s for s in segs if m and s['id'] == m.group(1)), None)
                if not sg: die(f'voice line "{S["text"][:30]}…": unknown segment in "{spec}"')
                at = sg['start'] + float(m.group(2) or 0)
            elif spec.startswith('ev:'):
                at = clip_to_reel(anchor(spec[3:]))
                if at is None: die(f'voice line "{S["text"][:30]}…": "{spec}" is not on screen in any footage segment')
            else: die(f'voice line timing "{spec}" must start with seg: or ev:, be "next", or use "end"')
        at = max(0.0, at)
        if prev_end is not None: at = max(at, prev_end + GAP)
        ats.append(at); prev_end = at + dur
    return ats
for _ in range(6):     # fit scenes grow to their lines, which moves later segments and their lines: repeat until nothing moves
    ats = place(segs, total)
    new = {sid: max([fit_min(sid)] + [ats[i] + durs[i] + FIT_PAD - next(s for s in segs if s['id'] == sid)['start'] for i in range(len(ats)) if owner[i] == sid])
           for sid in FIT}
    if all(abs(new[k] - fit[k]) < 1e-3 for k in FIT): break
    fit = new; segs, total = layout(fit)
else: die('the "fit" scenes did not settle (a line timed into a fit scene also pushes it): time the lines with "seg:" / "next"')
pub = os.path.join(ROOT, 'public', 'reels', slug); os.makedirs(os.path.join(pub, 'vo'), exist_ok=True)
lines, prev_end = [], None
for L, S, at, dur in zip(man['lines'], script_lines, ats, durs):
    j = json.load(open(os.path.join(tts_dir, f'line-{L["n"]}.json'))); a = j['alignment']; words, cur, s0, pe = [], '', None, 0
    chars = a['characters']; tagged = set()     # audio tags ("[deadpan]") are sent to the voice but aren't words: skip them
    for m in re.finditer(r'\[[^\[\]\n]{1,40}\]', ''.join(chars)): tagged.update(range(m.start(), m.end()))
    for k, (c, cs, ce) in enumerate(zip(chars, a['character_start_times_seconds'], a['character_end_times_seconds'])):
        if k in tagged: c = ' '
        if c.isspace():
            if cur: words.append({'w': cur, 's': round(at + s0, 3), 'e': round(at + pe, 3)}); cur = ''
            continue
        if not cur: s0 = cs
        cur += c; pe = ce
    if cur: words.append({'w': cur, 's': round(at + s0, 3), 'e': round(at + pe, 3)})
    shutil.copy(os.path.join(tts_dir, L['file']), os.path.join(pub, 'vo', L['file']))
    lines.append({**({'id': S['id']} if 'id' in S else {}), 'at': round(at, 3), 'dur': round(dur, 3), 'file': L['file'],
                  'text': re.sub(r'\s+', ' ', re.sub(r'\[[^\[\]\n]{1,40}\]', ' ', j['text'])).strip(), 'words': words, 'shows': S.get('shows')}); prev_end = at + dur

marks = {}
for e in evs:
    key = ('click:' + e['target']) if e['type'] == 'click' and e.get('target') else e['type']
    if key in marks: continue
    r = clip_to_reel(e['t'] - t0)
    if r is not None: marks[key] = round(r, 3)

hold = round(max(0.0, (prev_end or 0) + TAIL - total), 3)
if hold > MAX_HOLD: die(f'voiceover ends {prev_end:.2f}s but the timeline is {total:.2f}s — would need a {hold:.1f}s hold (max {MAX_HOLD}); shorten the script or lengthen the timeline')
if hold:
    segs[-1]['end'] = round(segs[-1]['end'] + hold, 3)
    if segs[-1]['kind'] == 'footage': segs[-1]['clipOut'] = round(segs[-1]['clipOut'] + hold * segs[-1].get('rate', 1), 3)

# ── thumbnails: the app in action ──
actions = sorted(e['t'] - t0 for e in evs if e['type'] not in NOT_ACTION)
def window(sg): return sg['start'] + THUMB_IN, sg['end'] - THUMB_OUT
def clip_at(sg, tt): return sg['clipIn'] + (tt - sg['start']) * sg.get('rate', 1)
speeds = sorted((e['t'] - t0, float(e.get('F') or 1)) for e in evs if e['type'] == 'speed')
def sped_up(ct): return ([f for t, f in speeds if t <= ct] or [1.0])[-1] > 1     # recorded fast-forward: the "Sped up" chip shows
def default_thumb():
    for sg in (s for s in segs if s['kind'] == 'footage'):
        lo, hi = window(sg)
        inside = [sg['start'] + (ct - sg['clipIn']) / sg.get('rate', 1) for ct in actions if sg['clipIn'] <= ct <= sg['clipOut']]
        for a in (reversed(inside) if lo <= hi else []):
            tt = min(hi, max(lo, a + ACT_AFTER)); ct = clip_at(sg, tt)
            if any(x <= ct for x in actions) and not sped_up(ct): return {'seg': sg['id'], 'at': (tt - sg['start']) / (sg['end'] - sg['start'])}
    die('no footage frame shows the app in action (a click, typing or a mark) for the thumbnail: add one to the recording '
        'or show more of it, then set "thumbnail" to a footage segment')
thumbs = []
# teach reels (a "teach" segment and a title): the cover is a scene frame, the title block over the payoff picture (the hook
# shows the teach scene frozen on it); default: halfway through the hook
TEACH = any(s['id'].startswith('teach') for s in segs) and isinstance(plan.get('title'), str)
footage_ids = ', '.join(s['id'] for s in segs if s['kind'] == 'footage')
for key, name in (('thumbnail', 'thumbnail'), ('thumbnail_alt', 'thumbnail-alt')):
    spec = plan.get(key)
    if spec is None:
        if key == 'thumbnail_alt': continue
        spec = {'seg': 'hook', 'at': 0.5} if TEACH else default_thumb()
    sg = next((s for s in segs if s['id'] == spec.get('seg')), None)
    if not sg: die(f'{key}: unknown segment "{spec.get("seg")}" (one of: {", ".join(s["id"] for s in segs)})')
    if TEACH:
        if not (sg['kind'] == 'scene' and (sg['id'] == 'hook' or sg['id'].startswith('teach'))):
            die(f'{key}: segment "{sg["id"]}": a teach reel\'s cover is the title block over the payoff picture: "hook" or a teach scene')
        f = float(spec.get('at', 0.5)); tt = sg['start'] + f * (sg['end'] - sg['start']); lo, hi = window(sg)
        if not 0 <= f <= 1 or not lo <= tt <= hi: die(f'{key}: "at" {f} puts the frame in a transition of "{sg["id"]}" (keep it {lo:.2f}–{hi:.2f} s)')
        thumbs.append({'name': name, 't': round(tt, 3), 'seg': sg['id']}); continue
    if sg['kind'] != 'footage':
        die(f'{key}: segment "{sg["id"]}" is a designed scene; the cover must show the app in action, so pick a footage '
            f'segment ({footage_ids}) at a moment something is happening (the hook goes on top automatically)')
    f = float(spec.get('at', 0.85))
    if not 0 <= f <= 1: die(f'{key}: "at" {f} must be 0..1 (how far through segment "{sg["id"]}")')
    tt = sg['start'] + f * (sg['end'] - sg['start'])
    lo, hi = window(sg)
    if lo > hi: die(f'{key}: segment "{sg["id"]}" is {sg["end"] - sg["start"]:.2f}s, too short for a still (needs > {THUMB_IN + THUMB_OUT}s)')
    if not lo <= tt <= hi:
        die(f'{key}: frame at {tt:.2f}s lands in a transition of segment "{sg["id"]}" ({sg["start"]:.2f}–{sg["end"]:.2f}s): '
            f'"at" must put it between {lo:.2f} and {hi:.2f}s, i.e. at {(lo - sg["start"]) / (sg["end"] - sg["start"]):.2f}–{(hi - sg["start"]) / (sg["end"] - sg["start"]):.2f}')
    ct = clip_at(sg, tt)
    if not any(a <= ct for a in actions):
        first = next((a for a in actions if a > ct), None)
        die(f'{key}: at {tt:.2f}s the recording hasn\'t done anything yet (the untouched page); the cover must show the app in '
            f'action: pick a later moment' + (f' (the first action is at recording {first:.2f}s)' if first is not None else ''))
    if sped_up(ct): die(f'{key}: at {tt:.2f}s the recording is fast-forwarded (the "Sped up" chip is on screen); pick a moment at normal speed')
    title = plan.get('hook') if spec.get('title', True) else None
    thumbs.append({'name': name, 't': round(tt, 3), 'seg': sg['id'], **({'title': title} if title else {})})

# ── write ──
shutil.copy(os.path.join(cap_dir, 'clip.mp4'), os.path.join(pub, 'clip.mp4'))
src = os.path.join(ROOT, 'src', 'reels', slug)
if os.path.isdir(src): shutil.rmtree(src)
os.makedirs(src)
for f in os.listdir(plan_dir):
    if f.endswith('.tsx') or f.endswith('.ts') or f == 'data.json': shutil.copy(os.path.join(plan_dir, f), os.path.join(src, f))
if os.path.isdir(os.path.join(plan_dir, 'content')): shutil.copytree(os.path.join(plan_dir, 'content'), os.path.join(src, 'content'))
resolved = {'slug': slug, 'dur': round(total + hold, 3), 'hold': hold, 'segments': segs,
            'footage': {'clip': f'reels/{slug}/clip.mp4', 'events': ev_doc, 'regions': {**DEFAULT_REGIONS.get(plan.get('feature'), {}), **plan.get('regions', {})}, 'beats': plan.get('beats', []), 'clipDur': round(clip_dur, 3)},
            'marks': marks, 'vo': {'lines': lines}, 'voDir': f'reels/{slug}/vo/', 'thumbs': thumbs}
if TEACH: resolved['meta'] = {k: plan[k] for k in ('kicker', 'title', 'subtitle', 'reveal') if isinstance(plan.get(k), str)}
json.dump(resolved, open(os.path.join(src, 'resolved.json'), 'w'), indent=1)
print(f'  {slug}: {len(segs)} segments, {total:.2f}s + {hold:.2f}s hold = {total + hold:.2f}s')
for s in segs: print(f'    {s["start"]:6.2f}–{s["end"]:6.2f}  {s["kind"]:7s} {s["id"]}' + (f'  (clip {s["clipIn"]:.2f}–{s["clipOut"]:.2f}' + (f', {s["rate"]:.2f}x' if s.get('rate') else '') + ')' if s['kind'] == 'footage' else ''))
for l in lines: print(f'    {l["at"]:6.2f}→{l["at"] + l["dur"]:6.2f}  "{l["text"]}"')
for th in thumbs: print(f'    {th["name"]}: {th["t"]:.2f}s (segment {th["seg"]})')
