"""tone.py — one tone for the whole reel.

The same file lives in memora-outreach-bot (reels/plan/, field vo.tone, KIT.md "Tone") and memora-teaching-bot
(reels/remotion/tools/, field "tone" in script.json, FORMAT.md "Tone"); keep them identical.

The reel names its tone once; the voice step puts it in front of the one take ("[matter-of-fact] First line…"), and on
eleven_v4 a tag holds until the next one, so every line is said the same way. Lines can't carry their own delivery tag:
on 2026-12-09 changes of delivery between lines (separate takes, then per-line tags) made the voice audibly switch.
Only pauses stay allowed inside a line.
"""
import re

TONES = {'matter-of-fact', 'deadpan', 'dry', 'flat'}
DEFAULT = 'matter-of-fact'
PAUSES = {'pause', 'short pause'}
TAG = re.compile(r'\[([^\[\]\n]{1,40})\]')


def tone_of(vo):
    """The reel's tone: its "tone" field, or the default."""
    return (vo or {}).get('tone') or DEFAULT


def tone_problems(vo, where='vo.'):
    """vo: the dict holding "tone" and "lines" (outreach: plan["vo"]; teaching: script.json). where: how messages name it."""
    vo = vo or {}; p = []
    if 'tone' in vo and vo['tone'] not in TONES:
        p.append(f'{where}tone "{vo["tone"]}" must be one of: {", ".join(sorted(TONES))} (default {DEFAULT})')
    for i, l in enumerate(vo.get('lines') or []):
        for g in TAG.findall(l.get('text', '') if isinstance(l, dict) else ''):
            if g.strip().lower() not in PAUSES:
                p.append(f'{where}lines[{i}]: "[{g}]": the reel has one tone ({where}tone), so a line can\'t set its own; '
                         f'only [pause] / [short pause] go inside a line')
    return p
