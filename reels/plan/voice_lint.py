#!/usr/bin/env python3
"""voice_lint.py — catches the habits that make a script read as written by an LLM rather than said by a person.

The same file lives in memora-teaching-bot (reels/remotion/tools/) and memora-outreach-bot (reels/plan/); keep them identical.

Used by the plan / script checks on every voice line (spoken=True: all rules), on YouTube text (yt_meta.py; spoken=False: no
rhythm, colon or dash rules), and from the command line:
  voice_lint.py spoken <file>      one line per spoken line
  voice_lint.py caption <file> --kind reel|carousel|image --topic "<name>"
                                   an Instagram caption as it will be posted, without its hashtags (spoken=False, plus
                                   caption_problems below). --topic: the name a student would type into search to find this
                                   post ("Newton's third law", "collision theory", "flashcards"), not a description.
                                   A caption that goes out as a reel and a carousel: --kind reel.
Exit 1 and one line per problem if anything is found. Exit 2: --kind or --topic is missing.
Alt text (alt_problems) has no command: publish.py insert-sql and teach_sql.py verdict check it before they print any SQL.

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
import argparse, re, sys, unicodedata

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


# ── Instagram captions (Armaan, 2026-12-23) ──────────────────────────────────────────────────────────────────────────
# What people see before "… more". Meta gives no figure for ordinary posts; these are its ad guides' for feed images and Reels.
FEED_CUT, REEL_CUT = 125, 44
# Comments are off on every Instagram post, so nothing may ask for one. A question to think about is fine, and so is
# "what starlight can tell us": "tell us" only counts at the start of a clause, or with a "you" after it.
ASKS = re.compile(r"(?:^\W*|[,;:]\s+|\b(?:so|please|just)\s+)tell us\b|\btell us\b.*\byou(?:['’]\w+|rs?)?\b"
                  r"|\btell me (?:which|what|how|if|your|when|where|why)\b|\blet (?:us|me) know\b|\bcomments?\b"
                  r"|\b(?:drop|share) your (?:answers?|guess|scores?|thoughts|picks?)\b"
                  r"|\b(?:answers?|guess(?:es)?|scores?|thoughts|votes?|picks?) below\b"
                  r"|\btag (?:a|your|that|some)\s?(?:one|friend|mate|classmate|buddy|lab partner|teacher)\b|\bwhat do you think\?", re.I)


def name_words(text):
    """Lower-case words without accents, apostrophes, hyphens or a plural s: "Möbius strips" and "mobius strip" are the same."""
    t = unicodedata.normalize("NFKD", text.lower().replace("'", "").replace("’", ""))
    ws = re.findall(r"[^\W_]+", "".join(c for c in t if not unicodedata.combining(c)))
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in ws]


def caption_problems(text, kind, topic):
    """What an Instagram caption needs besides the shared rules. Never for YouTube text: comments are on there."""
    p, lines = [], [l.strip() for l in text.strip().splitlines()]
    first = lines[0] if lines else ""
    if len(first) > FEED_CUT:
        p.append(f"the first line is {len(first)} characters and the feed cuts it at about {FEED_CUT}: start a new paragraph sooner")
    if kind == "reel":
        sent = re.split(r"(?<=[.!?…])\s+|(?<=[.!?…][\"”’)])\s+", first)[0]
        sent = re.sub(r"[^\w.!?…%°)\"'”’]+$", "", sent)     # an emoji after it doesn't count
        if len(sent) > REEL_CUT:
            p.append(f"the first sentence is {len(sent)} characters and a reel shows about {REEL_CUT} before \"more\": open with a short one")
    name = " ".join(name_words(topic))
    if f" {name} " not in f" {' '.join(name_words(re.sub(r'#[^\s#]+', ' ', text)))} ":
        p.append(f'"{topic}" is nowhere in the words (a hashtag doesn\'t count): Instagram search reads the caption, so call it by its name')
    for s in sentences(text):
        if ASKS.search(s): p.append(f'"{" ".join(s.split())[:90]}": comments are off on Instagram, so don\'t ask people to answer')
    return p


ALT_MIN, ALT_MAX = 20, 1000     # 1,000 is Instagram's limit for one image
NOT_WORDS = re.compile(r"[*_~$\\^{}<>`]")


def alt_problems(texts, images=None):
    """Alt text for a post: one text per image, in posting order. images: how many there are, if known."""
    if not isinstance(texts, list) or not texts or any(not isinstance(t, str) for t in texts):
        return ["it has to be a list of texts, one per image, in posting order"]
    p, seen = [], {}
    if images and len(texts) != images:
        p.append(f"{len(texts)} text{'s' * (len(texts) > 1)} for {images} image{'s' * (images > 1)}: one each, the last slide too")
    for i, t in enumerate((" ".join(t.split()) for t in texts), 1):
        noise = NOT_WORDS.search(t) or next((m for m in TAG.finditer(t) if m[1].strip().lower() in TAGS), None)
        if len(t) < ALT_MIN: p.append(f'text {i} ("{t}") says too little: what the picture shows, then the words on it')
        elif len(t) > ALT_MAX: p.append(f"text {i} is {len(t)} characters, Instagram takes 1,000")
        elif noise: p.append(f'text {i} has "{noise[0]}": alt text is read out, so write maths and markup as words ("x squared")')
        if t.lower() in seen: p.append(f"texts {seen[t.lower()]} and {i} are the same: say what changed")
        seen.setdefault(t.lower(), i)
    return p


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("spoken").add_argument("file")
    c = sub.add_parser("caption"); c.add_argument("file")
    c.add_argument("--kind", required=True, choices=["reel", "carousel", "image"]); c.add_argument("--topic", required=True)
    a = ap.parse_args()
    raw = open(a.file, encoding="utf-8").read()
    if a.cmd == "spoken": probs = lint([l for l in raw.splitlines() if l.strip()])
    else: probs = lint([raw], spoken=False, label=lambda i: "text") + caption_problems(raw, a.kind, a.topic)
    if probs: print("SOUNDS WRITTEN, NOT SAID" if a.cmd == "spoken" else "REWRITE THE CAPTION"); [print("  - " + x) for x in probs]; sys.exit(1)
    print("voice lint ok")
