"""script_rules.py: full sentences in everyday words, one claim, one answer, Memora once (KIT.md "The script")."""
import copy, os, re, sys
import pytest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
from script_rules import YOU, END, script_problems, spoken_numbers, numbers_in, syllables

LINES = {'claim': 'This skyscraper is built to move in the wind.',
         'top': 'On a stormy day, the top can swing a whole meter.',
         'stiff': 'If it were completely stiff, the wind would slowly crack it.',
         'ball': 'So engineers hang a giant steel ball inside, very close to the top.',
         'weigh': 'It weighs as much as four hundred cars.',
         'wind': 'When the wind pushes the building left, the ball stays behind.',
         'pull': 'Then the ball swings over and pulls the whole building back again.',
         'you': f'{YOU} the ball is called a *damper*.',
         'answer': 'So the skyscraper still moves, but it never moves too far.',
         'end': END}
DATA = {'top_sway_m': 1.0, 'ball_in_cars': 400}
APP = {**LINES, 'you': 'Ask Memora about it, and it makes you a set of flashcards.'}
MUSIC = {'claim': 'This tower is built to *sway*.', 'wind': 'The wind pushes its top a whole meter.', 'ball': 'So a giant steel ball hangs inside.',
         'stay': 'The tower moves, but the ball stays behind.', 'answer': 'Its pull brings the whole tower back.', 'end': END}
OLD = ['Every stick in this curvy tower is dead straight.', "They start upright, between two rings. So where's the waist from?", 'Twist the top ring. The middle pulls in. Nobody bent a stick.',
       'Look down from above. Each stick cuts across the circle.', "Its middle is the closest bit to the centre. That's the waist.", 'Lean a second set the other way. Same curve, same waist.']


def plan(lines=None, kind='line', **kw):
    lines = LINES if lines is None else lines
    p = {'kind': kind, 'shape': 'build-up', 'payoff': 'answer', 'terms': {}, 'vo': {'voice': 'Jack John', 'lines': [{'id': k, 'text': t} for k, t in lines.items()]}, **kw}
    if kind == 'music': p['shape'] = None; del p['vo']['voice']
    if kind == 'app' and 'app' not in p: p['app'] = {'on': 'you'}
    return copy.deepcopy(p)


def said(problems, *words): return any(all(w in x for w in words) for x in problems)


def test_plain_scripts_pass():
    assert script_problems(plan(), DATA) == []
    assert script_problems(plan(APP, 'app'), DATA) == []
    assert script_problems(plan(MUSIC, 'music'), DATA) == []


def test_the_test_reels_old_script_fails_on_echo_and_clipped_sentences():
    p = script_problems(plan({**{f'l{i}': t for i, t in enumerate(OLD)}, 'you': LINES['you'], 'answer': 'So the curvy tower is made of straight sticks.', 'end': END}), DATA)
    assert said(p, 'echo', 'Same curve, same waist') and said(p, 'in a row')


@pytest.mark.parametrize('t', ['No glue, no nails.', 'Same speed, same time, same place.', 'It leans the other way, same curve, same waist.', 'More weight, more pull.', 'One ball, one wall.', 'It spins fast. It tips over. It falls down flat.'])
def test_echoes_are_refused(t):
    assert said(script_problems(plan({**LINES, 'stiff': t}), DATA), 'echo', '"stiff"')


@pytest.mark.parametrize('t', ['A strip like this has no front, no back and no inside.', 'The faster it spins, the faster it falls to the ground.', 'It takes the same path at the same speed every single time.'])
def test_repeating_a_word_in_a_full_sentence_is_fine(t):
    assert not said(script_problems(plan({**LINES, 'stiff': t}), DATA), 'echo')


def test_length():
    ids = list(LINES); few = {k: LINES[k] for k in ids if k not in ('top', 'stiff')}; assert said(script_problems(plan(few), DATA), 'lines', '8')
    assert said(script_problems(plan({k: t for k, t in LINES.items() if k != 'wind'}), DATA), 'words') is (sum(len(t.split()) for k, t in LINES.items() if k != 'wind') < 102)
    long = {**LINES, 'top': 'On a stormy day the very top of it can swing by a whole meter, and people up there feel it move.', 'pull': 'Then the ball swings over to the other side and pulls the whole building back.'}; assert said(script_problems(plan(long), DATA), 'at most 116')


def test_sentences():
    p = script_problems(plan({**LINES, 'wind': 'When the wind pushes the building over to the left the heavy ball that hangs inside it stays behind for a while.'}), DATA); assert said(p, '"wind"', '20')
    assert said(script_problems(plan({**LINES, 'top': 'It really moves. A lot.', 'ball': 'They add weight.'}), DATA), 'under 4 words')
    assert said(script_problems(plan({**LINES, 'top': 'Watch the top move. It swings a meter.'}), DATA), 'in a row', '"top"')
    assert said(script_problems(plan({k: ('The ball swings back.' if k not in ('claim', 'you', 'answer', 'end') else t) for k, t in LINES.items()}), DATA), 'average')


def test_the_claim():
    assert said(script_problems(plan({**LINES, 'claim': 'Is this skyscraper built to move in the wind?'}), DATA), 'line 1', 'question')
    assert said(script_problems(plan({**LINES, 'claim': 'This very tall skyscraper is built so that it can move around in the wind.'}), DATA), 'line 1', '13')


def test_long_words_are_explained_where_they_come_up():
    hard = {**LINES, 'pull': 'Then the hyperboloid swings over and pulls the building back.'}
    assert said(script_problems(plan(hard), DATA), 'hyperboloid', 'terms')
    assert script_problems(plan(hard, terms={'hyperboloid': 'you'}), DATA) == []                       # explained in the next line
    assert said(script_problems(plan(hard, terms={'hyperboloid': 'top'}), DATA), 'hyperboloid', 'right after')
    assert said(script_problems(plan(hard, terms={'hyperboloid': 'nope'}), DATA), 'hyperboloid', 'nope')
    assert said(script_problems(plan(terms={'velocity': 'top'}), DATA), 'velocity', 'never says')
    for t in ('Any helicopter pilot can usually see it from above.', 'The mathematician Srinivasa Ramanujan loved the number.', 'It moves about ten kilometers every single day.'): assert not said(script_problems(plan({**LINES, 'pull': t}), {**DATA, 'n': 10}), 'terms'), t


def test_syllables():
    for w, n in {'hyperboloid': 4, 'velocity': 4, 'probability': 5, 'gravitational': 5, 'triangular': 4, 'parabola': 4, 'pushes': 2, 'pulled': 1, 'started': 2, 'circle': 2, 'places': 2, 'tuned': 1, 'engineers': 3, 'station': 2, 'whole': 1, 'exponential': 4, 'the': 1}.items(): assert syllables(w) == n, w


def test_the_answer_calls_back_to_the_claim():
    assert said(script_problems(plan({**LINES, 'answer': 'So that is how they keep it safe in a storm.'}), DATA), 'answer', 'line 1')
    assert said(script_problems(plan(payoff='nope'), DATA), 'payoff', 'nope') and said(script_problems(plan(payoff='claim'), DATA), 'payoff', 'second half')


def test_memora_comes_up_once():
    assert said(script_problems(plan({**LINES, 'top': 'Memora says the top can swing by a whole meter.'}), DATA), 'Memora', '"top"')
    assert said(script_problems(plan({**LINES, 'you': 'If you had Memora you would know the ball is called a damper.'}), DATA), YOU)
    assert said(script_problems(plan({**LINES, 'you': f'{YOU} physics is fun.'}), DATA), 'at least')
    assert said(script_problems(plan({**LINES, 'you': 'The heavy ball up there is called a damper.'}), DATA), YOU)
    assert said(script_problems(plan({**APP, 'you': 'Now look at how the flashcards about it are made.'}, 'app'), DATA), 'Memora', 'app')
    assert said(script_problems(plan(LINES, 'app'), DATA), YOU, 'line') and said(script_problems(plan(kind='advert'), DATA), 'kind')


@pytest.mark.parametrize('line,words', [('If you ask Memora why, it builds you a whole course.', None), ('Ask Memora, and it makes you a quiz about it.', None), ('Ask Memora about this, and it makes you some flashcards.', None),
                                        ('Ask Memora, and it makes you a quiz that asks you about it again.', 'ends with'), ('If you ask Memora why, it explains the whole thing.', 'what it makes'), ('Ask Memora for a course. It explains every part.', 'one sentence'),
                                        ('If you ever want to ask Memora about how this works, then it builds you a whole course.', '14')])
def test_the_app_line_stops_at_what_gets_built(line, words):
    p = script_problems(plan({**APP, 'you': line}, 'app'), DATA); assert said(p, '"you"', words) if words else p == [], p


def test_the_voice_leaves_the_app_after_its_one_line():
    for t in ('Each lesson explains one small part of the tower.', 'The course explains each part of it in small steps.', 'Then you flip a flashcard and check what you remember.', 'The quiz asks you how heavy the ball has to be.'):
        assert said(script_problems(plan({**APP, 'answer': APP['answer'], 'pull': t}, 'app'), DATA), '"pull"', 'back to the topic'), t
    assert not said(script_problems(plan({**APP, 'pull': 'Then the ball of course swings over and pulls the building back.'}, 'app'), DATA), 'back to the topic')
    assert not said(script_problems(plan({**LINES, 'pull': 'A ball thrown like this changes its course on the way back.'}), DATA), 'back to the topic')


def test_the_phrase_is_the_one_on_screen():
    ts = open(os.path.join(HERE, '..', '..', 'remotion/src/words/text.ts'), encoding='utf-8').read(); assert re.search(r'YOU = "([^"]+)"', ts)[1] == YOU


def test_the_last_line_is_fixed():
    assert said(script_problems(plan({**LINES, 'end': 'Sign up today to learn more.'}), DATA), END)
    assert said(script_problems(plan({**LINES, 'top': END}), DATA), 'only at the end')


def test_numbers_come_from_the_calculation():
    assert said(script_problems(plan({**LINES, 'weigh': 'It weighs as much as five hundred cars.'}), DATA), '500', 'data.json')
    assert script_problems(plan({**LINES, 'weigh': 'It weighs as much as 400 cars.'}), DATA) == []


def test_story_shapes():
    assert said(script_problems(plan(shape='spiral'), DATA), 'shape')
    assert said(script_problems(plan(shape='puzzle'), DATA), 'puzzle', '?') and script_problems(plan({**LINES, 'top': 'So why would anyone build a tower that swings like this?'}, shape='puzzle'), DATA) == []
    assert said(script_problems(plan(shape='wrong-guess'), DATA), 'guess') and said(script_problems(plan(shape='wrong-guess', guess='pull'), DATA), 'guess', 'first half') and script_problems(plan(shape='wrong-guess', guess='stiff'), DATA) == []


def test_line_ids():
    p = plan(); p['vo']['lines'][3]['id'] = 'top'; assert said(script_problems(p, DATA), 'id')
    p = plan(); del p['vo']['lines'][3]['id']; assert said(script_problems(p, DATA), 'id')


def test_spelled_numbers():
    assert spoken_numbers('ninety percent of it') >= {90.0} and 0.9 in numbers_in('a share of 0.9') and 90.0 in numbers_in('90%') and spoken_numbers('nought point nine') == {0.9}
    assert spoken_numbers('two hundred and fifty thousand') == {250000.0} and spoken_numbers('no one knows') == set()
    third = spoken_numbers('a third of it'); assert len(third) == 1 and abs(third.pop() - 1 / 3) < 1e-9


@pytest.mark.parametrize('line,word', [('Only three days left to try it.', 'pressure'), ('Hurry, this tower will not wait.', 'pressure'), ('Thousands of students learn this way.', 'people'), ('It took 12,000 learners to see it.', 'people'), ('You can read more at the-memora.com.', 'address'), ('Go to memora dot com for more.', 'address')])
def test_the_voice_never_pushes_counts_people_or_reads_the_address(line, word):
    assert said(script_problems(plan({**LINES, 'weigh': line}), {**DATA, 'n': 12000, 'three': 3}), word), script_problems(plan({**LINES, 'weigh': line}), DATA)


def test_millions_of_years_are_fine():
    assert not said(script_problems(plan({**LINES, 'weigh': 'It took thousands of years to build it.'}), DATA), 'people')


# ── a reel without a voice: a few short lines on the screen (Armaan, 28 December 2026) ──
@pytest.mark.parametrize('change, words', [({'ball': 'So a giant steel ball hangs inside the tower near its top.'}, ('"ball"', '12 words', '3 to 9')), ({'ball': 'A ball.'}, ('"ball"', '2 words')), ({'claim': 'Why does this tower sway?'}, ('line 1', 'question')),
                                           ({'answer': 'Its pull brings it all back again.'}, ('payoff', 'line 1')), ({'ball': 'Memora shows a giant steel ball.'}, ('"ball"', 'Memora')), ({'ball': 'So nine giant steel balls hang inside.'}, ('"ball"', '9', 'data.json')),
                                           ({'ball': 'A gyroscopic stabilizer hangs inside.'}, ('"ball"', 'long word')), ({'end': 'Follow for more.'}, ('last line', END)), ({'ball': 'Same ball, same tower.'}, ('"ball"', 'echo'))])
def test_the_text_of_a_music_reel(change, words): assert said(script_problems(plan({**MUSIC, **change}, 'music'), DATA), *words), script_problems(plan({**MUSIC, **change}, 'music'), DATA)


def test_a_music_reel_is_short_and_has_no_shape():
    p = script_problems(plan({**{k: MUSIC[k] for k in ('claim', 'answer')}, 'end': END}, 'music'), DATA); assert said(p, '3 lines', '5 to 9')
    assert said(script_problems({**plan(MUSIC, 'music'), 'shape': 'puzzle'}, DATA), 'shape', 'music')


# ── a story with people ──────────────────────────────────────────────────────────────────────────────────────────────
import json, script_rules
BALL = json.load(open(os.path.join(HERE, '../../examples/r3-ugly-ball/plan.json'))); BDATA = json.load(open(os.path.join(HERE, '../../examples/r3-ugly-ball/data.json')))


def story(change=None, drop=(), **kw):
    p = copy.deepcopy(BALL); p['vo']['lines'] = [{**l, 'text': (change or {}).get(l['id'], l['text'])} for l in p['vo']['lines'] if l['id'] not in drop]; return {**p, **kw}


def test_the_story_armaan_approved_passes(): assert script_problems(story(), BDATA) == []


@pytest.mark.parametrize('make, words', [
    (lambda: story(drop=('hug',)), ['words', 'too short']),
    (lambda: story({'today': "That's why every single golf ball that anybody has bought in any shop for a hundred years is covered in *dimples*."}), ['words', 'too long']),
    (lambda: story({'dog': 'He wants to know if a dog chewed on that ball.', 'cheat': 'The champion screams that the boy must be cheating.'}), ['speak', '"']),
    (lambda: story({'dog': 'He wants to know if a dog chewed on that ball.', 'twice': 'The boy nods.', 'swing': '"Watch," he says, and that ugly little ball flies right *past* the other one and keeps *going*.'}), ['first 3 lines']),
    (lambda: story(payoff='today', drop=('hammer',)), ['punchline']),
    (lambda: story({'hook': 'This boy with the ugliest ball you have ever seen is about to embarrass the very best golfer in the entire country.'}), ['line 1', '20 at most']),
])
def test_what_a_story_must_hold(make, words): p = script_problems(make(), BDATA); assert said(p, *words), p


def test_people_may_speak_in_short_sentences_but_the_teller_may_not():
    assert not said(script_problems(story({'cheat': '"No! No! That is *my* cup!" screams the champion.'}), BDATA), 'cheat')
    assert said(script_problems(story({'today': 'His hands shake. His heart pounds.'}), BDATA), 'in a row')


def cast(change=None, **people): c = copy.deepcopy(BALL['cast']); c['champion'].update(change or {}); return {**c, **people}


@pytest.mark.parametrize('make, words', [
    (lambda: story(cast=None), ['cast', 'hero']),
    (lambda: story(cast={'hero': BALL['cast']['hero']}), ['cast', 'somebody', 'against']),
    (lambda: story(cast=cast(hero={})), ['hero', 'wants']),
    (lambda: story(cast=cast({'flaw': 'vain'})), ['champion', 'flaw', '3 words']),
    (lambda: story(cast=cast({'habit': None})), ['champion', 'habit']),
    (lambda: story(cast=cast({'keeps': ''})), ['champion', 'keeps']),
    (lambda: story(cast=cast({'seen': ['champ', 'mad']})), ['champion', 'seen', '3 shots']),
    (lambda: story(cast=cast({'seen': ['champ', 'rage', 'nowhere']})), ['champion', 'nowhere']),
    (lambda: story(cast=cast(baker=BALL['cast']['champion'])), ['baker', 'never']),
])
def test_people_are_somebody_before_they_speak(make, words):
    """Armaan, 29 December 2026: more personality in the people. The same main character every time; whoever is against them wants something, has a flaw, a habit and a thing of their own"""
    p = script_problems(make(), BDATA); assert said(p, *words), p


def says(**who): p = story(); p['vo']['lines'] = [{**{k: v for k, v in l.items() if k != 'says' or l['id'] not in who}, **({'says': who[l['id']]} if who.get(l['id']) else {})} for l in p['vo']['lines']]; return script_problems(p, BDATA)


def test_the_plan_says_who_speaks_and_the_main_character_does_too():
    assert said(says(dog=None), 'dog', 'says'); assert said(says(dog='uncle'), 'dog', 'uncle', 'cast'); assert said(says(twice='champion'), 'hero', 'speaks'); assert said(says(dog='hero', cheat='hero'), 'champion', 'speaks')
    assert said(says(swing='hero'), 'swing', 'nobody speaks')


@pytest.mark.parametrize('line', ['"That\'s *impossible!"* screams the champion.', '"Impossible! You are cheating!" screams the champion.', '"No way!" screams the champion.', '"I don\'t believe it!" screams the champion.', '"This can\'t be!" screams the champion.'])
def test_nobody_says_what_anybody_would_say(line): assert said(script_problems(story({'cheat': line}), BDATA), 'cheat', 'anybody'), line


def test_the_limits_of_the_other_reels_have_not_moved(): p = script_problems(story(shape='build-up'), BDATA); assert said(p, 'line 1', '13 at most') and script_rules.WORDS == (102, 116) and script_rules.LINES == (9, 15)


def test_only_people_in_the_story_shout():
    from voice_lint import lint
    marks = lambda *t: said(lint(list(t)), 'exclamation'); assert not marks('"Stop! You are cheating!" screams the boss.') and marks('The boss screams! The boy runs!') and marks('"No! No! No! No! No!" he screams.')


def test_what_the_voice_reads_in_a_day_is_limited():
    """The voice is paid by the character. Two stories and one other reel a day have to fit the month (Armaan, 28 December 2026)."""
    long = {'hug': 'But scratches everywhere continuously disturb surrounding air, so it *hugs* the ball and the pocket *shrinks*.'}
    assert said(script_problems(story(long), BDATA), 'characters', '610'); wide = {**LINES, 'weigh': 'It weighs approximately as much as four hundred extraordinarily overloaded supermarket delivery vehicles.'}
    assert said(script_problems(plan({k: v + ' ' + 'x' * 30 + '.' for k, v in wide.items()}), DATA), 'characters', '610')
