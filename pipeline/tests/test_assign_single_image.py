"""Single images show Memora doing something (Armaan, December 2026): only the five designs that do, in turn."""
import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import assign  # noqa: E402

FIVE = {"agent": "flow-outline", "flashcards": "flashcard-mockup", "autopilot": "autopilot-plan", "adaptive": "adaptive-rebuild", "mora": "chat-mockup"}


def test_five_in_a_row_are_the_five_designs():
    last, seen = None, []
    for _ in range(10):
        a = assign.assign_single_image({"last_feature": last, "last_layout": FIVE.get(last)})
        assert a["layout"] == FIVE[a["feature"]] and a["feature"] != last and (a["format"], a["archetype"]) == ("single_image", "feature-highlight")
        last = a["feature"]; seen.append(last)
    assert set(seen[:5]) == set(FIVE) and seen[:5] == seen[5:]


@pytest.mark.parametrize("last", ["quizzes", "something-else", None])
def test_after_a_post_from_before_the_change_it_goes_on(last):
    a = assign.assign_single_image({"last_feature": last, "last_layout": "checklist", "last_generic_layout": "checklist"})
    assert a["layout"] == FIVE[a["feature"]]
    if last == "quizzes": assert a["feature"] == "adaptive"   # the one that came after it before


def test_each_design_exists():
    root = Path(__file__).resolve().parents[2] / "post-templates" / "single-image-card" / "layouts"
    for layout in FIVE.values(): assert (root / layout).is_dir()


def test_the_runbooks_two_commands_run(tmp_path):
    """history.py, then assign.py, as RUNBOOK.md's stages 0 and 1 give them; and run.py, which tries the rotation out"""
    import json, subprocess
    here = Path(__file__).resolve().parents[1]; run = lambda *a: subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True)
    rows = [{"format": "single_image", "feature": "quizzes", "layout": "checklist", "headline": "h", "caption": "c", "created_at": "2031-01-02"}, {"format": "slideshow", "feature": "general", "topic": "x", "archetype": "technique", "created_at": "2031-01-01"}]
    (tmp_path / "h.json").write_text(json.dumps(rows)); (tmp_path / "t.json").write_text("[]")
    p = run(here / "history.py", tmp_path / "h.json", "--topic-usage", tmp_path / "t.json"); assert p.returncode == 0, p.stderr
    (tmp_path / "shaped.json").write_text(p.stdout); p = run(here / "assign.py", "--format", "single_image", "--topics", here.parent / "topics.json", "--history", tmp_path / "shaped.json")
    assert p.returncode == 0 and json.loads(p.stdout)["layout"] == "adaptive-rebuild", p.stderr
    p = run(here / "run.py", "--format", "single_image", "--count", 5); assert p.returncode == 0, p.stderr
