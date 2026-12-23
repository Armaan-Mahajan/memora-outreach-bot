"""deck_check.py: slide 2 has to hook someone who never saw the cover, and the slide before the closer is a recap worth
saving. The headings below are the ones our own decks have used."""
import copy
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
TOOL = os.path.join(HERE, "..", "deck_check.py")
PUBLISH = os.path.join(HERE, "..", "publish.py")
EXAMPLE = os.path.join(REPO, "post-templates", "slideshow", "content-example.json")
sys.path.insert(0, os.path.join(HERE, ".."))
from deck_check import problems  # noqa: E402

DECK = {"slides": [
    {"type": "cover", "eyebrow": "Physics", "title": "Why a steel ship floats", "sub": "The shape does it."},
    {"type": "body", "heading": "Water pushes back", "text": "Anything in water gets pushed up."},
    {"type": "body", "heading": "A solid block sinks", "text": "It moves too little water."},
    {"type": "body", "heading": "Same steel, new shape", "text": "A hollow box moves far more."},
    {"type": "list", "recap": True, "heading": "Why ships float, in three lines",
     "items": ["Water pushes up with the weight of the water moved.", "A block moves too little, so it sinks.",
               "A hull moves its own weight, so it floats."]},
    {"type": "closer", "heading": "The shape made it float.", "text": "Same steel.", "cta": "Link in bio"}]}


def deck(**changes):
    """DECK with slide <n> (1-based, s2=...) updated by a dict, or dropped with None."""
    d = copy.deepcopy(DECK)
    for key, new in sorted(changes.items(), reverse=True):
        i = int(key[1:]) - 1
        if new is None:
            del d["slides"][i]
        else:
            d["slides"][i].update(new)
    return d


def test_a_good_deck_passes():
    assert problems(DECK) == []


@pytest.mark.parametrize("heading", ["The idea", "The core idea", "The puzzle", "What it means", "The surprise", "The setup",
                                     "The problem", "The difference", "The trap", "How it works", "The basics",
                                     "The easy mistake", "Why it matters"])
def test_a_bare_label_on_slide_2_fails(heading):
    out = problems(deck(s2={"heading": heading}))
    assert len(out) == 1 and out[0].startswith("slide 2") and heading in out[0]


@pytest.mark.parametrize("heading", ["Describe", "Pavlov's dogs", "The trigger"])
def test_a_heading_of_one_or_two_words_on_slide_2_fails(heading):
    out = problems(deck(s2={"heading": heading}))
    assert len(out) == 1 and out[0].startswith("slide 2")


@pytest.mark.parametrize("heading", ["Water pushes back", "On a straight line", "Two numbers, one position",
                                     "Carbon keeps moving", "Two ways to study", "$O(1)$: the same work every time",
                                     "Pavlov's dogs drooled at a sound", "What does $K_c$ depend on?"])
def test_a_claim_or_a_question_on_slide_2_passes(heading):
    assert problems(deck(s2={"heading": heading})) == []


def test_a_label_further_in_is_fine():
    assert problems(deck(s3={"heading": "The method"})) == []


def test_the_slide_before_the_closer_must_be_marked_as_the_recap():
    d = deck()
    del d["slides"][4]["recap"]
    out = problems(d)
    assert len(out) == 1 and '"recap": true' in out[0] and "slide 5" in out[0]


def test_a_recap_anywhere_else_does_not_count():
    d = deck()
    d["slides"][3], d["slides"][4] = d["slides"][4], d["slides"][3]
    assert any('"recap": true' in p for p in problems(d))


def test_a_recap_is_a_list():
    assert any("list" in p for p in problems(deck(s5={"type": "body", "text": "All of it, in a paragraph."})))


@pytest.mark.parametrize("n", [2, 6])
def test_a_recap_has_three_to_five_lines(n):
    out = problems(deck(s5={"items": ["A short line of it."] * n}))
    assert len(out) == 1 and f"has {n}" in out[0]


def test_a_recap_line_fits_on_two_lines_of_the_slide():
    long = "Water pushes up with exactly the weight of all the water that was moved out of the way."
    out = problems(deck(s5={"items": ["Short one.", long, "Short two."]}))
    assert len(out) == 1 and "line 2" in out[0] and str(len(long)) in out[0]


def test_markup_and_maths_code_do_not_count_as_length():
    item = "**Only temperature** changes $K_c = \\frac{[\\ce{NH3}]^2}{[\\ce{N2}][\\ce{H2}]^3}$ here."
    assert len(item) > 70 and problems(deck(s5={"items": [item, "Two.", "Three."]})) == []


@pytest.mark.parametrize("heading", ["Recap", "The recap", "Key points", "In short", "Save this", "Quick summary"])
def test_the_recap_names_what_it_sums_up(heading):
    out = problems(deck(s5={"heading": heading}))
    assert len(out) == 1 and heading in out[0] and "recap" in out[0]


def test_cover_first_and_closer_last():
    assert any("cover" in p for p in problems(deck(s1=None)))
    assert any("closer" in p for p in problems(deck(s6=None)))


def test_more_than_ten_slides_is_refused():
    d = deck()
    d["slides"][2:2] = [copy.deepcopy(d["slides"][2]) for _ in range(5)]
    out = problems(d)
    assert len(d["slides"]) == 11 and len(out) == 1 and "11" in out[0] and "10" in out[0]


def test_maths_followed_straight_by_an_apostrophe_is_refused():
    # the render worker fills its template with String.replace, where $' means "everything after the match"
    out = problems(deck(s3={"text": "So $K_c$'s value never moves."}))
    assert len(out) == 1 and "$K_c$'s" in out[0]


def test_no_slides_at_all_is_one_plain_problem():
    assert len(problems({})) == 1 and len(problems({"slides": []})) == 1


def test_the_worked_example_passes():
    assert problems(json.load(open(EXAMPLE, encoding="utf-8"))) == []


def run(tool, *args):
    return subprocess.run([sys.executable, tool, *args], capture_output=True, text=True)


def test_the_command_says_what_to_fix_and_fails(tmp_path):
    p = tmp_path / "content.json"
    p.write_text(json.dumps(deck(s2={"heading": "The idea"})), encoding="utf-8")
    r = run(TOOL, str(p))
    assert r.returncode == 1 and "REWRITE THE DECK" in r.stdout and "The idea" in r.stdout
    p.write_text(json.dumps(DECK), encoding="utf-8")
    r = run(TOOL, str(p))
    assert r.returncode == 0 and "ok" in r.stdout


def test_no_render_is_queued_for_a_deck_that_fails(tmp_path):
    p = tmp_path / "content.json"
    p.write_text(json.dumps(deck(s2={"heading": "The idea"})), encoding="utf-8")
    r = run(PUBLISH, "render-request-sql", "--kind", "slideshow", "--content", str(p))
    assert r.returncode == 1 and r.stdout == "" and "The idea" in r.stderr
    p.write_text(json.dumps(DECK), encoding="utf-8")
    r = run(PUBLISH, "render-request-sql", "--kind", "slideshow", "--content", str(p))
    assert r.returncode == 0 and r.stdout.startswith("with v (")


def test_a_single_image_is_not_a_deck(tmp_path):
    p = tmp_path / "content.json"
    p.write_text(json.dumps({"headline": "Hi"}), encoding="utf-8")
    r = run(PUBLISH, "render-request-sql", "--kind", "single_image", "--layout", "checklist", "--content", str(p))
    assert r.returncode == 0 and r.stdout.startswith("with v (")


def test_the_runbook_runs_it_before_the_fact_check():
    book = open(os.path.join(REPO, "RUNBOOK.md"), encoding="utf-8").read()
    stage2 = book.split("### Stage 2")[1].split("### Stage 3")[0]
    assert "python3 pipeline/deck_check.py ~/work/post-<n>/content.json" in stage2
    assert "deck_check.py" in book.split("- **Shell:**")[1].split("\n")[0]          # and it's on the allowed list
