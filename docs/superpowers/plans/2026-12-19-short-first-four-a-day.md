# Short-first, four a day — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Both bots make 2 short-first posts a day (4 in all); the learning bot makes a long one only every other day.

**Architecture:** Change the defaults and limits the bots already enforce: `history.py assign` counts, the learning
bot's `config.json` length table, the outreach `teach_rules.SECONDS`. Docs follow. Schedules are changed by Armaan.

**Tech Stack:** Python 3 (pytest), JSON config, Markdown runbooks.

**Spec:** docs/superpowers/specs/2026-12-19-short-first-four-a-day-design.md

## Global Constraints
- Learning short: 25–40 s, 55–80 words (at check_script's 2.4 words/s budget + 0.21 s per line gap + 4.5 s end card,
  80 words over 10 lines estimates 39.7 s). Long unchanged: 60–125 s, 150–260 words.
- Learning long slot: 1 long post when `date.toordinal()` is even, 0 when odd; a due series part is always long.
- Outreach: 35–45 s (`teach_rules.SECONDS = (35, 45)`); never long.
- Both `history.py assign --n` defaults: 2.
- Commit trailer on every commit (Co-Authored-By / Claude-Session lines from the session). Learning bot pushes to main;
  outreach pushes to claude/keen-hypatia-jaf0ze and main.

## Review Focus
1. A run on an odd date with a due series part: the part must still be long (Task 1 test).
2. `--n 1` or `--n 3` passed explicitly by a routine prompt: one long at most per run, never more longs than posts (Task 1 test).
3. A plan written for the old 45–75 s outreach range is refused with the new range in the message (Task 2 test).
4. The worked example must still validate after the range change (Task 2, existing test_example).

---

### Task 1: Learning bot — 2 posts, long every other day, shorter shorts

**Files:**
- Modify: `memora-teaching-bot/reels/remotion/tools/history.py` (assign: `n_long`; `--n` default 2)
- Modify: `memora-teaching-bot/reels/config.json` (`seconds.short` [25, 40], `words.short` [55, 80])
- Modify: `memora-teaching-bot/reels/remotion/tools/check_script.py` (docstring numbers)
- Modify: `memora-teaching-bot/FORMAT.md` ("Length"), `memora-teaching-bot/RUNBOOK.md` (post count, lengths)
- Test: `reels/remotion/tools/test_history_story.py`, `reels/remotion/tools/test_check_script.py`

**Interfaces:** Produces `long_day(d: datetime.date) -> bool` in history.py (`d.toordinal() % 2 == 0`).

- [ ] **Step 1: Tests.** In test_history_story.py replace `test_two_of_four_are_long` and change
  `test_long_posts_go_to_famous_topics`, add the odd-date cases (helper `assign` gains a `date` argument, default TODAY):
```python
ODD = TODAY + dt.timedelta(days=1)
def test_one_long_on_a_long_day(tmp_path):
    a = assign(tmp_path, plain(), [], n=2)
    assert [x["length"] for x in a] .count("long") == 1 and len(a) == 2
def test_no_long_on_an_off_day(tmp_path):
    assert all(x["length"] == "short" for x in assign(tmp_path, plain(), [], n=2, date=ODD))
def test_the_long_slot_goes_to_a_famous_topic(tmp_path):
    a = assign(tmp_path, plain() + [topic("m-famous", "Math", famous=True)], [], n=2)
    assert {x["slug"] for x in a if x["length"] == "long"} == {"m-famous"}
def test_a_due_series_part_is_long_even_on_an_off_day(tmp_path):
    a = assign(tmp_path, plain() + series(), [post("inf-1", "Math", "approved", 2)], n=2, date=ODD)
    assert next(x for x in a if x["slug"] == "inf-2")["length"] == "long"
def test_never_more_than_one_long(tmp_path):
    assert [x["length"] for x in assign(tmp_path, plain(), [], n=4)].count("long") == 1
def test_default_is_two_posts(tmp_path):   # run without --n
    ...  # same subprocess call without "--n"; assert len == 2
```
  In test_check_script.py: `base()` uses `lines(70, …)`; `test_short_word_range` expects `"55–80"`; add
  `test_old_short_length_is_now_too_long` (100 words, short → rc 1).
- [ ] **Step 2:** Run `python3 -m pytest test_history_story.py test_check_script.py -q` → the new tests FAIL.
- [ ] **Step 3:** history.py: `n_long = 1 if long_day(today) or any(t.get("series") and t["series"]["part"] > 1 for t in picks) else 0`
  (picks at that point hold the due series parts), capped at `a.n`; `--n` default 2 with the comment
  `# posts per run (Armaan, 2026-12-19: 2 a day, daily runs; was 3 every other day)`. config.json short values.
  Docs: FORMAT "Length" table + sentence ("one long post every other day, on a series part or famous topic"),
  RUNBOOK lines 17, 18, 102.
- [ ] **Step 4:** Run the whole tools suite `python3 -m pytest -q` → all pass.
- [ ] **Step 5:** Commit and push to main.

### Task 2: Outreach bot — 2 reels, 35–45 s

**Files:**
- Modify: `reels/plan/history.py` (`--n` default 2), `reels/plan/teach_rules.py` (`SECONDS = (35, 45)`, docstring)
- Modify: `reels/examples/r1-orbit-falling/plan.json` (`seconds` [38, 45]; trim teach lines until validate passes)
- Modify: `reels/KIT.md`, `reels/REELS-RUNBOOK.md` (3 → 2 reels, the 45–75 / [50, 70] mentions)
- Test: `reels/plan/tests/test_teach_plan.py`, `reels/plan/tests/test_example.py` (existing)

- [ ] **Step 1: Tests.** test_teach_plan.py: base plan `'seconds': [38, 45]`; `test_seconds_bounds` asserts
  `[50, 70]` and `[30, 40]` are refused and the message names `35-45`.
- [ ] **Step 2:** `python3 -m pytest plan/tests -q` → test_seconds_bounds FAILS.
- [ ] **Step 3:** Change SECONDS, `--n`, example plan, docs.
- [ ] **Step 4:** `python3 -m pytest -q` from reels/ → all pass (includes test_example).
- [ ] **Step 5:** Commit; push to claude/keen-hypatia-jaf0ze and main.

### Task 3: Schedules (Armaan)
Both routines to `30 22 * * *`. Try nothing that needs a refused tool; give Armaan the steps in the report.
