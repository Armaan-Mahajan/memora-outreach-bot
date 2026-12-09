"""tone.py — one tone for the whole reel (KIT.md "Tone").

The plan names it once, as vo.tone; tts.mjs puts it in front of the take ("[matter-of-fact] First line…"), and on eleven_v4
a tag holds until the next one, so every line is said the same way. Lines can't carry their own delivery tag: on
2026-12-09 per-line changes of delivery (separate takes, then tags) made the voice audibly switch between lines.
Only pauses stay allowed inside a line.
"""
import re

TONES = {'matter-of-fact', 'deadpan', 'dry', 'flat'}
DEFAULT = 'matter-of-fact'
PAUSES = {'pause', 'short pause'}
TAG = re.compile(r'\[([^\[\]\n]{1,40})\]')


def tone_of(vo):
    """The reel's tone: vo.tone, or the default."""
    return (vo or {}).get('tone') or DEFAULT


def tone_problems(vo):
    vo = vo or {}; p = []
    if 'tone' in vo and vo['tone'] not in TONES:
        p.append(f'vo.tone "{vo["tone"]}" must be one of: {", ".join(sorted(TONES))} (default {DEFAULT})')
    for i, l in enumerate(vo.get('lines') or []):
        for g in TAG.findall(l.get('text', '') if isinstance(l, dict) else ''):
            if g.strip().lower() not in PAUSES:
                p.append(f'vo.lines[{i}]: "[{g}]": the reel has one tone (vo.tone), so a line can\'t set its own; '
                         f'only [pause] / [short pause] go inside a line')
    return p
