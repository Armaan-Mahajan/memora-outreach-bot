#!/usr/bin/env python3
"""Check a slideshow's slides before anything is fact-checked or rendered (RUNBOOK.md Stage 2).

  python3 pipeline/deck_check.py ~/work/post-<n>/content.json

Two slides matter more than the rest:
- Slide 2. Instagram shows a carousel's second slide to people who scrolled past the cover, so it has to hook someone who
  never saw slide 1. A heading like "The idea" can't: 11 of our first 18 decks opened slide 2 with a label like that.
- The slide before the closer. It's the one worth saving, so it's a recap: a "list" slide marked "recap": true, 3-5 short
  lines that hold the whole deck, under a heading that names what they sum up. (The renderer ignores the mark.)

Prints what to fix and exits 1, or exits 0. publish.py render-request-sql runs it too, so a deck that fails is never rendered.
"""
import json
import re
import sys

MAX_SLIDES = 10                 # Instagram's limit for a carousel
RECAP_LINES = (3, 5)
RECAP_CHARS = 70                # two lines of a list slide at its normal type size

MATHS = re.compile(r"\$[^$]*\$")
WORD = re.compile(r"[a-z0-9]+(?:['’-][a-z0-9]+)*", re.I)
# Words that say what kind of slide it is, never what it's about. A heading made only of these is a label.
GENERIC = set("""
    a an and are at but do does for from here here's how in is it it's its of on one or so that that's the there there's
    these this to we what what's when where which who why you your
    answer background basic basics big bit catch concept context core definition difference easy example examples fact facts
    first idea ideas important in-depth intro introduction key lines main matter matters mean meaning means method miss
    mistake mistakes mix-up overview part parts point points problem problems puzzle question questions quick reason reasons
    real recap remember review rule rules save second setup set-up sheet cheat short simple slide slip start step steps story
    summary surprise takeaway takeaways test theory thing things trap trick truth twist version work works
""".split())


def words(text):
    """The words of a heading; a piece of maths counts as one word of its own."""
    return [w.lower().replace("’", "'") for w in WORD.findall(MATHS.sub(" ", text))] + ["$"] * len(MATHS.findall(text))


def is_label(heading):
    return all(w in GENERIC for w in words(heading))


def visible(text):
    """Roughly what a line shows: no **, and maths without its LaTeX commands and braces."""
    maths = lambda m: re.sub(r"\\[a-zA-Z]+|\\.|[{}^_$]", "", m.group())
    return MATHS.sub(maths, text.replace("**", ""))


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, (list, dict)):
        for v in node.values() if isinstance(node, dict) else node:
            yield from strings(v)


def problems(content):
    slides = content.get("slides") if isinstance(content, dict) else None
    if not isinstance(slides, list) or len(slides) < 4:
        return ["a deck is a cover, its content slides, a recap and a closer, in \"slides\""]
    out = []
    if len(slides) > MAX_SLIDES:
        out.append(f"{len(slides)} slides: Instagram takes at most {MAX_SLIDES}")
    if slides[0].get("type") != "cover":
        out.append("slide 1 must be the cover")
    if slides[-1].get("type") != "closer":
        out.append("the last slide must be the closer")

    second = slides[1].get("heading") or ""
    if is_label(second) or len(words(second)) < 3:
        out.append(f'slide 2 is headed "{second}", a label. Instagram shows slide 2 on its own to people who scrolled past the '
                   "cover, so its heading has to hook someone who never saw slide 1: state the surprising part or ask the "
                   'question, in three words or more ("Water pushes back")')

    n, recap = len(slides) - 1, slides[-2]
    if recap.get("type") != "list" or recap.get("recap") is not True:
        out.append(f'slide {n}, just before the closer, must be the recap: a "list" slide with "recap": true, '
                   f"{RECAP_LINES[0]}-{RECAP_LINES[1]} short lines that hold the whole deck, for people to save")
    else:
        items, heading = recap.get("items") or [], recap.get("heading") or ""
        if not RECAP_LINES[0] <= len(items) <= RECAP_LINES[1]:
            out.append(f"the recap (slide {n}) has {len(items)} lines; keep it to {RECAP_LINES[0]}-{RECAP_LINES[1]}")
        for i, item in enumerate(items, 1):
            if len(visible(item)) > RECAP_CHARS:
                out.append(f"the recap's line {i} is {len(visible(item))} characters; {RECAP_CHARS} at most, so it stays on two lines")
        if is_label(heading):
            out.append(f'the recap is headed "{heading}": name what it sums up ("Why ships float, in three lines"), so the '
                       "slide makes sense on its own once it's saved")

    for s in strings(slides):       # the render worker fills its page with String.replace, which reads $' $` $& $$ as commands
        m = re.search(r"\$[^$]*\$['`&$]\S*", s)
        if m:
            out.append(f"maths followed straight by a quote mark breaks the render ({m.group()}): reword it")
    return out


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python3 pipeline/deck_check.py <content.json>")
    with open(sys.argv[1], encoding="utf-8") as f:
        found = problems(json.load(f))
    if found:
        print("REWRITE THE DECK (RUNBOOK.md Stage 2):")
        for p in found:
            print("  - " + p)
        sys.exit(1)
    print("ok")


if __name__ == "__main__":
    main()
