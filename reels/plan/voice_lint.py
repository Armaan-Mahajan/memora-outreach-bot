#!/usr/bin/env python3
"""voice_lint.py — catches the habits that make a script read as written by an LLM rather than said by a person.

The same file lives in memora-teaching-bot (reels/remotion/tools/) and memora-outreach-bot (reels/plan/); keep them identical.

Used by the plan / script checks on every voice line (spoken=True: all rules), and from the command line on text that
gets posted (captions, YouTube text; spoken=False: no rhythm, colon or dash rules):
  voice_lint.py spoken <file>      one line per spoken line
  voice_lint.py caption <file>     a caption / description as it will be pasted
Exit 1 and one line per problem if anything is found.

Delivery tags: a spoken line may carry eleven_v4 audio tags in square brackets, e.g. "[deadpan] Fair enough." They are sent
to ElevenLabs but never shown or counted: untag() removes them for captions, word counts, timing and every rule below.
Only TAGS are allowed (delivery, not sound effects), at most one per line and MAX_TAGS per script, each followed by words.
Text that gets posted or shown (captions, hooks, titles, YouTube text) must have none.

Why each rule: these are the patterns people recognise as "AI voice" — contrast framing ("it's not X, it's Y"),
one-word question reveals ("The result?"), stock openers ("Ever wondered"), presenter filler ("let's dive in"), marketing
buzzwords, benefit claims instead of what's on screen, slogan triplets ("Fast, simple, free."), dashes used as pauses, and
slogan fragments ("One prompt. A whole course."), vague speed claims ("in seconds"), and every sentence being the same
length. A person talking to a friend does none of this.
"""
import re, sys

MARKUP = re.compile(r"[*_~]")
TAG = re.compile(r"\[([^\[\]\n]{1,40})\]")
TAGS = {"deadpan", "dry", "flat", "sarcastic", "unimpressed", "matter-of-fact", "sighs", "pause", "short pause", "quietly",
        "amused", "curious", "surprised", "under breath"}
MAX_TAGS = 4


def untag(text):
    """The words as heard: audio tags removed, spaces tidied."""
    return re.sub(r"\s+", " ", TAG.sub(" ", text)).strip()


def tag_problems(texts, label):
    p, n = [], 0
    for i, t in enumerate(texts):
        tags = TAG.findall(t); n += len(tags)
        for g in tags:
            if g.strip().lower() not in TAGS: p.append(f'{label(i)}: audio tag "[{g}]" is not one of: {", ".join(sorted(TAGS))}')
        if len(tags) > 1: p.append(f"{label(i)}: {len(tags)} audio tags; at most one per line")
        if tags and not re.search(r"\w", untag(MARKUP.sub("", t))): p.append(f"{label(i)}: a line can't be only an audio tag")
        if re.search(r"\]\s*$", t.strip()) and tags and tags[-1].strip().lower() not in ("sighs", "pause", "short pause"):
            p.append(f'{label(i)}: "[{tags[-1]}]" ends the line; a delivery tag goes before the words it colours')
    if n > MAX_TAGS: p.append(f"{n} audio tags in the script; at most {MAX_TAGS} (use them on the dry lines only)")
    return p
RULES = [  # (pattern, why, spoken_only)
    (r"\b(?:not|isn'?t|aren'?t|wasn'?t)\s+just\b|\bmore than just\b",
     "\"not just X\" contrast framing: say what it is", False),
    (r"\b(?:it'?s|this is|that'?s|this isn'?t|it isn'?t)\s+not\b[^.?!]{1,60}[,;]\s*(?:it'?s|this is|that'?s)\b|\bisn'?t (?:about|a)\b[^.?!]{1,40}[,;]\s*it'?s\b",
     "\"it's not X, it's Y\" contrast framing: say what it is", False),
    (r"\bhere'?s the (?:thing|kicker|catch|twist|secret|best part|deal|trick|crazy part|wild part)\b",
     "\"here's the thing\" set-up line: just say the thing", False),
    (r"(?:^|[.!?]\s+)(?:and\s+)?(?:the\s+)?(?:best|craziest|wildest|coolest|scariest|weirdest)\s+part\?",
     "question reveal (\"The best part?\"): just say it", False),
    (r"(?:^|[.!?]\s+)(?:and\s+)?(?:the\s+)?(?:answer|result|catch|twist|secret|kicker|truth|trick|verdict|difference|outcome|reason)\?",
     "one-word question reveal (\"The result? …\"): just say it", False),
    (r"\b(?:now|and now|but now) (?:for )?the (?:strange|weird|crazy|cool|wild|interesting|fun|surprising|best|tricky) (?:part|bit)\b|\b(?:this|here) is where it gets\b|\bbut wait\b|\bget this\b|\bplot twist\b",
     "set-up line announcing a twist: just show the twist", False),
    (r"\b(?:in (?:just )?(?:seconds|minutes|no time)|instantly|in a flash|in one click|with one click|at the click of)\b",
     "vague speed claim: say what happened, or the real time if it's on screen", False),
    (r"(?:^|[.!?]\s+)(?:one|a|an|no|zero|just|two)\s+\w+\.\s+(?:a|an|one|the|whole|every|zero|no)\s+(?:\w+\s){0,2}\w+[.!]",
     "slogan fragments (\"One prompt. A whole course.\"): end on something said, not a tagline", False),
    (r"(?:^|[.!?]\s+)(?:and\s+)?honestly\?",
     "\"Honestly?\" reveal: just say it", False),
    (r"\b(?:ever wondered|have you ever wondered|did you know|what if i told you|imagine (?:if|a world)|picture this|let that sink in|you won'?t believe)\b",
     "stock opener / filler", False),
    (r"\b(?:let'?s dive|dive (?:in|into)|deep dive|buckle up|let'?s break (?:it|this) down|without further ado|in today'?s (?:video|reel|short)|stick around|stay tuned|let'?s get into it)\b",
     "presenter filler", False),
    (r"\b(?:game[- ]?chang\w*|unlock(?:s|ed|ing)?|level(?:s|ed|ing)? up|supercharg\w*|seamless(?:ly)?|effortless(?:ly)?|revolutioni[sz]\w*|elevate (?:your|the)|next[- ]level|harness the|leverag\w*|empower\w*|cutting[- ]edge|streamlin\w*|delv(?:e|es|ing)|tapestry|unleash\w*|transformative|mind[- ]?blow\w*|study smarter|work smarter|ace (?:your|the|it)|crush (?:it|your))\b",
     "marketing buzzword", False),
    (r"\bwhether you'?re\b|\bsay (?:goodbye|hello) to\b|\bno more\b(?!\s+than)|\bin a world\b|\blook no further\b",
     "ad-copy construction", False),
    (r"\b(?:saves? you (?:hours|time)|(?:makes?|making) (?:studying|revision|revising|learning|it|everything|life) (?:so |way |much )?(?:easier|easy|faster|simple|simpler|fun)|helps? you (?:learn|study|remember|understand|revise)|so you can\b|never forget\b|better grades|boost your)",
     "benefit claim: say what's on screen instead (what it just did, with the specific thing)", False),
    (r"(?:^|[.!?]\s+)\w+(?:\s\w+)?,\s+\w+(?:\s\w+)?,?\s+and\s+\w+(?:\s\w+)?[.!]",
     "slogan triplet (\"Fast, simple, and free.\"): name one thing, the real one", False),
    (r"—|–|\s-\s",
     "dash used as a pause: use a full stop or a comma (people don't speak in dashes; the voice also stumbles on them)", True),
    (r"[A-Za-z]:\s",
     "colon set-up (\"The result: …\"): say it as two sentences", True),
]


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if re.search(r"\w", s)]


def lint(texts, spoken=True, label=lambda i: f"line {i + 1}"):
    """texts: list of strings (voice lines, or one caption). Returns a list of problems."""
    p = tag_problems(texts, label) if spoken else [f'{label(i)}: audio tag "{m.group(0)}" in text that is shown or posted; tags only go in spoken lines'
                                                    for i, t in enumerate(texts) for m in TAG.finditer(t)]
    for i, t in enumerate(texts):
        t = untag(MARKUP.sub("", t))
        for pat, why, sp_only in RULES:
            if sp_only and not spoken: continue
            for m in re.finditer(pat, t, re.I):
                p.append(f'{label(i)}: "{m.group(0).strip(" .!?,")}" — {why}')
    if spoken:
        allt = " ".join(untag(MARKUP.sub("", t)) for t in texts)
        if allt.count("!") > 1: p.append(f"{allt.count('!')} exclamation marks: at most one in a script (excitement goes in the words)")
        ss = sentences(allt); n = [len(s.split()) for s in ss]
        if len(n) >= 6:
            mean = sum(n) / len(n); sd = (sum((x - mean) ** 2 for x in n) / len(n)) ** 0.5
            if sd / mean < 0.3 or min(n) > 4:
                p.append(f"rhythm: {len(n)} sentences of {min(n)}–{max(n)} words (spread {sd / mean:.2f}); people mix very short ones "
                         "(2–4 words) with longer ones. Need a spread ≥ 0.30 and at least one sentence of ≤ 4 words")
    return p


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("spoken", "caption"): sys.exit(__doc__)
    raw = open(sys.argv[2]).read()
    texts = [l for l in raw.splitlines() if l.strip()] if sys.argv[1] == "spoken" else [raw]
    probs = lint(texts, spoken=sys.argv[1] == "spoken", label=(lambda i: f"line {i + 1}") if sys.argv[1] == "spoken" else (lambda i: "text"))
    if probs: print("SOUNDS WRITTEN, NOT SAID"); [print("  - " + x) for x in probs]; sys.exit(1)
    print("voice lint ok")
