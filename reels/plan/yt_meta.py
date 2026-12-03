#!/usr/bin/env python3
"""yt_meta.py <yt.json> — check an outreach reel's YouTube Shorts title, description and tags before they're sent for
posting (REELS-RUNBOOK.md "After review"; the same rules as memora-teaching-bot).

yt.json (write it with the file tool, exactly what will be pasted):
  {"title": "One prompt, a whole course #shorts #studytok",
   "description": "Two short paragraphs…\\n\\nLearn it, then actually remember it: the-memora.com\\n\\n#studytips #revision #memora",
   "tags": "ai study tool, revision, …, memora"}          (tags: one comma-separated line, or a list)

Fails (exit 1) if:
  - the title is over 100 characters (hashtags included), or has a hashtag anywhere but at the end, or doesn't end
    with #shorts plus 1–2 more hashtags (2–3 in all);
  - the description doesn't have exactly 3 hashtags, all on its last line, the last one #memora, or lacks the
    "Learn it, then actually remember it: the-memora.com" line ("Link in bio" means nothing on YouTube);
  - any hashtag appears in both the title and the description (YouTube shows the title's above the title instead of
    the description's, so they must differ);
  - the tags, counted the way YouTube counts them (each tag's length, +2 for the quotes it adds around a tag with a
    space, plus the commas between tags), are over 480 of YouTube's 500; or "memora" isn't the last tag; or a tag repeats;
  - the title or description has a voice_lint.py habit (buzzwords, "not just X", benefit claims, slogan triplets, …);
  - any text breaks the content rules (urgency, user counts, reading the address in the title).
Prints every count either way.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from voice_lint import lint   # the written-not-said habits (contrast framing, buzzwords, benefit claims, …)

SITE_LINE = "Learn it, then actually remember it: the-memora.com"
HASHTAG = re.compile(r"(?<!\w)#[\w]+", re.UNICODE)

def tag_list(t):
    if isinstance(t, list): return [x.strip() for x in t if x.strip()]
    return [x.strip() for x in str(t).split(",") if x.strip()]

def yt_tag_count(tags):
    """YouTube's count: characters of each tag, +2 for the quotes around a tag containing a space, +1 per comma."""
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(0, len(tags) - 1)

def main(path):
    m = json.load(open(path)); p = []
    title, desc, tags = m.get("title", "").strip(), m.get("description", "").strip(), tag_list(m.get("tags", ""))
    # ── title ──
    words = title.split()
    trailing = []
    for w in reversed(words):
        if HASHTAG.fullmatch(w): trailing.insert(0, w)
        else: break
    t_tags = HASHTAG.findall(title)
    if len(title) > 100: p.append(f"title is {len(title)} characters (max 100, hashtags included)")
    if len(t_tags) != len(trailing): p.append("title: hashtags go after the text, never in the middle of it")
    if not 2 <= len(trailing) <= 3 or "#shorts" not in [t.lower() for t in trailing]:
        p.append(f"title must end with #shorts plus 1–2 content hashtags (has {len(trailing)} trailing: {' '.join(trailing) or 'none'})")
    if not " ".join(words[:len(words) - len(trailing)]).strip(): p.append("title has no text before its hashtags")
    # ── description ──
    d_tags = HASHTAG.findall(desc); last = desc.splitlines()[-1].strip() if desc else ""
    if len(d_tags) != 3: p.append(f"description has {len(d_tags)} hashtags (exactly 3)")
    if HASHTAG.findall(last) != d_tags or not re.fullmatch(r"(#\w+\s*)+", last):
        p.append("description: the 3 hashtags go together on the last line, and nowhere else")
    if not d_tags or d_tags[-1].lower() != "#memora": p.append("description: the last hashtag must be #memora")
    if SITE_LINE not in desc: p.append(f'description must include the line "{SITE_LINE}"')
    if re.search(r"link in (the )?bio", desc, re.I): p.append('description: "link in bio" means nothing on YouTube; use the site line')
    rep = sorted({t.lower() for t in t_tags} & {t.lower() for t in d_tags})
    if rep: p.append(f"hashtag(s) in both title and description: {', '.join(rep)} (YouTube would show the title's; make them differ)")
    # ── tags ──
    n = yt_tag_count(tags)
    if n > 480: p.append(f"tags count {n} as YouTube counts them (keep ≤ 480 of 500)")
    if not tags or tags[-1].lower() != "memora": p.append('tags: "memora" goes last')
    dup = sorted({t.lower() for t in tags if [x.lower() for x in tags].count(t.lower()) > 1})
    if dup: p.append(f"tags repeat: {', '.join(dup)}")
    if any(t.startswith("#") for t in tags): p.append("tags are plain words, without #")
    # ── content rules (REELS-RUNBOOK.md "Content rules") ──
    copy = f"{title}\n{desc}\n{', '.join(tags)}"
    for pat, why in [(r"\b(only|just)\s+\d+\s+(spots?|left|hours?)\b|\blimited time\b|\bact now\b|\bhurry\b", "manufactured urgency"),
                     (r"\b\d[\d,]*\+?\s+(users|students|learners)\b|\bthousands of (students|users)\b", "user/scale counts are never mentioned"),
                     (r"\bsmash\b|\bsubscribe\b", "no begging for subscribes/likes")]:
        for x in re.finditer(pat, copy, re.I): p.append(f'"{x.group(0)}": {why}')
    p += lint([title], spoken=False, label=lambda i: "title")
    p += lint([desc.replace(SITE_LINE, "")], spoken=False, label=lambda i: "description")
    print(f"title: {len(title)}/100 characters, {len(trailing)} trailing hashtags ({' '.join(trailing)})")
    print(f"description: {len(desc)} characters, {len(d_tags)} hashtags ({' '.join(d_tags)})")
    print(f"tags: {len(tags)} tags, {n}/500 as YouTube counts (limit here 480)")
    if p:
        print("YOUTUBE METADATA FAILED"); [print("  - " + x) for x in p]; sys.exit(1)
    print("youtube metadata ok")

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
