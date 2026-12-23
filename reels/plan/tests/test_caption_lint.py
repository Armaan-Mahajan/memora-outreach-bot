"""voice_lint.py caption: what an Instagram caption needs on top of the shared voice rules (2026-12-23). The same file lives
in memora-teaching-bot (reels/remotion/tools/) and memora-outreach-bot (reels/plan/tests/)."""
import os, subprocess, sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE if os.path.exists(os.path.join(HERE, "voice_lint.py")) else os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
from voice_lint import caption_problems, lint   # noqa: E402

REST = "\n\nThe track pushes back on the cart. That's Newton's third law.\n\nLink in bio."


def problems(first, kind="image", topic="Newton's third law", rest=REST): return caption_problems(first + rest, kind, topic)


def test_the_first_line_fits_what_the_feed_shows():
    assert problems("x" * 125) == []
    for kind in ("image", "carousel", "reel"):
        p = problems("Short. " + "x" * 119, kind)
        assert len(p) == 1 and "first line is 126 characters" in p[0] and "125" in p[0], p


def test_a_reel_opens_with_a_short_sentence():
    ok, long = "x" * 43 + ".", "x" * 44 + "."
    assert problems(ok + " Then a longer second sentence that says more.", "reel") == []
    assert problems("x" * 44 + " ⚡🧊", "reel") == [], "an emoji after the sentence doesn't count"
    p = problems(long, "reel")
    assert len(p) == 1 and "first sentence is 45 characters" in p[0] and "44" in p[0], p
    assert problems(long, "carousel") == [] and problems(long, "image") == [], "only a reel cuts that early"


def test_the_topic_is_named_in_the_words():
    p = caption_problems("Push on it and it pushes back. 🛒\n\nLink in bio.\n\n#newtonsthirdlaw #physics", "reel", "Newton's third law")
    assert len(p) == 1 and "Newton's third law" in p[0] and "search" in p[0], p


@pytest.mark.parametrize("topic, words", [
    ("Newton's third law", "That’s Newton’s third law."), ("Möbius strip", "Two Mobius strips make a knot."),
    ("half-life", "One half life later."), ("permutations", "Every permutation counts."), ("work done", "The work done is zero.")])
def test_the_name_may_differ_in_accents_hyphens_and_plurals(topic, words):
    assert caption_problems("Short.\n\n" + words, "reel", topic) == []


def test_a_longer_word_is_not_the_topic():
    assert caption_problems("A powerful motor.", "image", "power")


@pytest.mark.parametrize("ask", [
    "We're still early and building this with students in mind, so tell us what you'd change. 💬",
    "We're still early, so tell us which topic you'd make a deck for first. 💬",
    "Memora built it. Tell us which genetics idea you'd want a deck on.", "Try both and tell us which one you got.",
    "Let us know how you did.", "What did you get? Answer in the comments.", "Comment your score.", "Drop your answer below.",
    "Leave a comment if you got it.", "Tag a friend who mixes these up.", "What do you think?", "Got it wrong? Tell me how."])
def test_nothing_that_needs_a_comment(ask):
    p = problems("Short.", rest="\n\nNewton's third law. " + ask)
    assert len(p) == 1 and "comments are off" in p[0], p


@pytest.mark.parametrize("fine", [
    "How many would you drop before you trusted it?", "What can starlight tell us about a star?", "Stuck? Ask Mora. 💬",
    "The spectrum lines tell us its age.", "Below 0 °C the answer changes.", "Drop your phone and it speeds up at 9.8 m/s².",
    "Tell the two forces apart by asking what each one acts on.", "Let us say the ball weighs 2 kg."])
def test_a_question_to_think_about_is_fine(fine):
    assert problems("Short.", rest="\n\nNewton's third law. " + fine) == []


def test_youtube_text_may_still_ask():
    assert lint(["Tell us in the comments which one you got."], spoken=False) == []   # comments stay on on YouTube


def run(tmp_path, text, *args):
    f = tmp_path / "caption.txt"; f.write_text(text, encoding="utf-8")
    return subprocess.run([sys.executable, os.path.join(TOOLS, "voice_lint.py"), "caption", str(f), *args], capture_output=True, text=True)


def test_command_line(tmp_path):
    good = "Push a cart. 🛒\n\nIt pushes back: Newton's third law.\n\nLink in bio."
    r = run(tmp_path, good, "--kind", "reel", "--topic", "Newton's third law")
    assert r.returncode == 0 and "voice lint ok" in r.stdout, r.stdout + r.stderr
    r = run(tmp_path, good + " Tell us what you'd push.", "--kind", "reel", "--topic", "momentum")
    assert r.returncode == 1 and "comments are off" in r.stdout and "momentum" in r.stdout
    r = run(tmp_path, "Not just a cart. Newton's third law.", "--kind", "image", "--topic", "Newton's third law")
    assert r.returncode == 1 and "contrast framing" in r.stdout, "the shared voice rules still apply"


def test_command_line_asks_for_what_is_missing(tmp_path):
    r = run(tmp_path, "Short.")
    assert r.returncode == 2 and "--kind" in r.stderr and "--topic" in r.stderr
