# python3 -m pytest reels/plan/tests
# One tone for the whole reel: the plan names it once (vo.tone) and the voice speaks the whole take in it.
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from tone import TONES, DEFAULT, tone_of, tone_problems


def vo(*texts, **kw):
    return {'voice': 'Justin Case', 'lines': [{'text': t} for t in texts], **kw}


def test_default_tone_is_matter_of_fact():
    assert DEFAULT == 'matter-of-fact' and tone_of(vo('Three wrong.')) == 'matter-of-fact'


def test_a_named_tone_is_used():
    assert tone_of(vo('Three wrong.', tone='deadpan')) == 'deadpan'


def test_unknown_tone_is_refused():
    assert any('vo.tone' in p for p in tone_problems(vo('Three wrong.', tone='excited')))


def test_a_line_cannot_change_the_tone():
    probs = tone_problems(vo('Count my wrong answers.', '[sarcastic] Three wrong.'))
    assert len(probs) == 1 and 'vo.lines[1]' in probs[0] and '[sarcastic]' in probs[0]


def test_pauses_are_still_allowed_in_a_line():
    assert tone_problems(vo('So I rebuild the deck. [short pause] It retired two.', '[pause] Sign up free.')) == []


def test_every_tone_is_a_tag_the_voice_lint_allows():
    from voice_lint import TAGS
    assert TONES <= TAGS
