"""One tone for the whole reel: the plan names it once (vo.tone) and the voice speaks the whole take in it."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from tone import STORY_TONES, TONES, DEFAULT, tone_of, tone_problems
from voice_lint import TAGS, lint


def vo(*texts, **kw): return {'voice': 'Jack John', 'lines': [{'text': t} for t in texts], **kw}


def test_the_default_sounds_like_a_person_talking():
    assert DEFAULT == 'conversational' == tone_of(vo('It moves.')) and TONES == {'conversational', 'curious', 'warm'}


def test_a_named_tone_is_used(): assert tone_of(vo('It moves.', tone='curious')) == 'curious'


def test_unknown_tones_are_refused():
    for t in ('excited', 'deadpan', 'flat'): assert any('vo.tone' in p for p in tone_problems(vo('It moves.', tone=t)))


def test_a_line_cannot_change_the_tone():
    probs = tone_problems(vo('This tower moves.', '[sarcastic] Of course it does.')); assert len(probs) == 1 and 'vo.lines[1]' in probs[0] and '[sarcastic]' in probs[0]


def test_pauses_are_still_allowed_in_a_line(): assert tone_problems(vo('So they hang a ball in it. [short pause] It is made of steel.')) == []


def test_every_tone_is_a_tag_the_voice_check_allows(): assert TONES <= TAGS


def test_even_sentences_are_fine():
    """there is no rule any more that wants very short sentences: they came out clipped (Armaan, 2026-12-27)"""
    assert lint(['The tower moves when the wind blows hard.', 'The ball inside it swings the other way.', 'That pulls the tower back to the middle.'] * 3) == []


def test_only_a_story_with_people_may_sound_excited():
    assert tone_problems(vo('He laughs.', tone='excited'), story=True) == [] and tone_problems(vo('He laughs.', tone='warm'), story=True) == []
    assert any('excited' in p for p in tone_problems(vo('He laughs.', tone='deadpan'), story=True)) and STORY_TONES <= TAGS
