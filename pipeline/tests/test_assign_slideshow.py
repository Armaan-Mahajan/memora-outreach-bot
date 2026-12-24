"""assign.py for carousels: a topic picked for a reel in the weekly topic research is left for the reel."""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from assign import assign_slideshow


def topic(slug, **k): return {'subject': 'Physics', 'topic': slug, 'slug': slug, 'archetype': 'micro-lesson', 'level': 'upper', 'safe_for': 'all', **k}


def test_a_topic_picked_for_a_reel_is_left_for_the_reel():
    """a carousel on it would keep the reel away for 90 days (reels/plan/history.py)"""
    doc = {'topics': [topic('a-picked', reel=True, research='2026-12-27'), topic('b-diagram', reel=True, reel_only=True), topic('c-plain')]}
    assert assign_slideshow({'topic_usage': []}, doc)['topic'] == 'c-plain'
