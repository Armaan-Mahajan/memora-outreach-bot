#!/usr/bin/env python3
"""lint_scene.py PLAN_DIR: what a reel's own code may be made of. Any picture goes; the rules keep it the same at every drawing
(frames are drawn out of order, by several browsers at once, and drawn again after a restart) and keep the network out of it.
draw.mjs finds the mistakes inside the drawing; this only reads the files."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'plan'))
from script_rules import NEVER

FROM = re.compile(r"""(?:\bimport|\bexport)\b[^;'"`]*?\bfrom\s*['"]([^'"]+)['"]|\bimport\s*['"]([^'"]+)['"]""")
RULES = [(r'\bMath\.random\b|\bcrypto\b', 'different at every drawing: use rand(n) from the kit'),
         (r'\bnew\s+Date\b|\bDate\s*\.|\bperformance\s*\.|\bsetTimeout\b|\bsetInterval\b|\brequestAnimationFrame\b', 'everything is worked out from the moment s that a shot gets (s.t, s.k, s.on, s.said), never from a clock'),
         (r'\bfetch\s*\(|\bXMLHttpRequest\b|\bWebSocket\b|\bnavigator\b|\blocalStorage\b|\bsessionStorage\b|\b(?:document|window)\s*[.\[]|https?://', 'no network and no page: the kit has the places and materials, g.card paints on a canvas it is given'),
         (r'\beval\s*\(|\bnew\s+Function\b|\bimport\s*\(', 'no eval, no code loaded later'),
         (r'\brequire\s*\(|\bprocess\s*\.|\bchild_process\b|\bglobalThis\b', 'no Node')]


PEOPLE = re.compile(r'\b(human|person|astronaut|HERO|CAST)\b')            # in an education reel there is nobody (Armaan, 30 December 2026)


def bare(src):
    """the code without its comments; the strings stay"""
    return re.sub(r"""('(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`)|//[^\n]*|/\*.*?\*/""", lambda m: m.group(1) or ' ', src, flags=re.S)


def problems(d):
    d, p = Path(d), []
    for f in sorted([*d.glob('*.tsx'), *d.glob('*.js'), *d.glob('*.jsx'), *d.glob('*.mjs')]): p.append(f'{f.name} is never used: a reel\'s code is scene.ts and the .ts files it imports')
    files = {f.name: bare(f.read_text()) for f in sorted(d.glob('*.ts'))}
    if 'scene.ts' not in files: return p + ['scene.ts is missing: it says how each shot of plan.json looks (KIT.md)']
    if not re.search(r'\bexport\s+const\s+scene\b', files['scene.ts']): p.append('scene.ts has no `export const scene`')
    try: alone = json.loads((d / 'plan.json').read_text()).get('kind') == 'education'
    except (OSError, ValueError, AttributeError): alone = False
    for name, src in files.items():
        if alone and (m := PEOPLE.search(src)): p.append(f'{name}: {m.group(1)}: an education reel has no people: things, blocks and equations show it (KIT.md "The look of an education reel")')
        for m in FROM.finditer(src):
            mod = m.group(1) or m.group(2); own = re.fullmatch(r'\./([\w-]+)(\.ts|\.json)?', mod)
            if mod == '../../scene' or own and (d / (own.group(1) + (own.group(2) or '.ts'))).exists(): continue
            p.append(f'{name}: import "{mod}": ' + ('there is no such file' if own else "a scene uses '../../scene', './data.json' and its own ./files, nothing else"))
        for rule, why in RULES:
            for w in sorted({m.group(0).strip() for m in re.finditer(rule, src)}): p.append(f'{name}: {w}: {why}')
        for text in re.findall(r"""'((?:\\.|[^'\\\n])*)'|"((?:\\.|[^"\\\n])*)"|`((?:\\.|[^`\\])*)`""", src):
            for rule, why in NEVER:
                for m in re.finditer(rule, ''.join(text), re.I): p.append(f'{name}: the label says "{m.group(0)}": {why}')
    return p


if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    found = problems(sys.argv[1])
    if found: print('SCENE REFUSED'); [print('  - ' + x) for x in found]; sys.exit(1)
    print('scene files ok')
