# KIT: how a reel is written and drawn

One reel is one folder, `~/reels-run/plans/<slug>/`:

| File | What it is |
|---|---|
| `compute.py` | works out every number and shape, asserts each claim, writes `data.json` next to itself |
| `plan.json` | the script, the shots, the sounds, the cover (and the app window) |
| `scene.ts` | how each shot looks: a camera and a `draw` function per shot |
| `capture.json`, `content/` | app reels only: what is recorded in the demo app, and what the app "makes" there |

**Read the four examples before writing your first reel**: `reels/examples/r3-ugly-ball/` (a story with people),
`reels/examples/r2-falling-astronauts/` (an `app` reel), `reels/examples/r5-pendulum-wave/` (a `music` reel) and `reels/examples/r1-twisted-tower/` (a `line` reel without people). They pass every check. Learn how they are built, then make something that
looks nothing like them.

Work in this order: find the one surprising thing about the topic, and what the viewer has to *see* to get it. Write the script. Check
the numbers in `compute.py`. Give every sentence a picture. Then write the scene.

## The script
You are explaining something interesting out loud to a friend who is 15. They hear it once, while pictures move. So:

- **Full, simple sentences.** 20 words at most, 7 to 14 on average. One idea in each. Nothing clipped, no fragments, no echoes.
- **Everyday words.** A word of four or more syllables, or eleven or more letters, goes in `plan.terms` with the line that explains it,
  the line it comes up in or the one right after. Two in a reel is a lot. If the word isn't the point, use a simpler one.
- **9 to 15 lines, 102 to 116 words** in total, last line included, and at most 610 characters. Aim for about 108: Jack John says 3.2 words a second and pauses only
  briefly between lines.
- **Line 1 is the claim**: what is surprising, said straight out, 13 words at most, no question. The first picture already shows it.
- **Say what you see.** Each line is about the picture that is on while it's said.
- **One line is the answer** (`payoff`). It shares a key word with line 1, so the end closes what the start opened. Put it in the
  second half. The music and the picture give it a hit of its own.
- **Memora comes up once.** In a `line` reel, one line says exactly "If you used Memora, you'd know that …" and finishes with at least
  four words of real answer (it can be the payoff line). In an `app` reel, one line over the window says what the app makes, stops
  there, and the next line is back on the topic.
- **The last line is always** "To learn more, sign up today."
- Every number said is in `data.json` ("ninety percent" = 90 or 0.9, "a third" = 0.333).
- American spelling. `[pause]` or `[short pause]` may stand inside a line; no other tags, no dashes, no colons.

| Instead of | Say |
|---|---|
| "Same curve, same waist." | "Both towers get thinner in the middle." |
| "No glue. No nails. Just sticks." | "The sticks hold each other up, so it needs no glue." |
| "The kicker? It never lands." | "The ball keeps falling, but it never reaches the ground." |
| "Angular momentum is conserved." | "When she pulls her arms in, she has to spin faster." |
| "Not magic. Physics." | say what happens, and leave this out |
| "Here's where it gets interesting." | go straight to the interesting thing |

Read it out loud before you check it. If you wouldn't say a sentence to someone sitting next to you, rewrite it. `validate` refuses
contrast framing ("not just X, but Y"), set-ups ("here's the thing"), presenter filler, buzzwords, slogans and claims about how
useful the app is. When it flags a line, say the whole thing another way. A synonym for the flagged word has the same problem.

**The story shapes** (`shape`, from the assignment):

| Shape | How it goes |
|---|---|
| `puzzle` | the strange thing; line 2, 3 or 4 asks the question out loud ("So why does it stay up?"); the pictures work it out; the answer |
| `build-up` | start with something anyone could make or do, change one thing at a time, end at the surprising result |
| `wrong-guess` | say what most people would guess, in the first half (`"guess"` in the plan names that line); show why it fails; what is true |
| `picture-first` | start with the finished, strange picture; take it apart until it makes sense; put it back together |
| `backwards` | start with how it ends, go back to the start, and follow it forward to the end |
| `story` | two people and a fight: see "Story reels with people", which has its own numbers for length, shots and sounds |

`tone` is one of `conversational` (the usual one), `curious` (strange things, big questions) and `warm` (people, animals, everyday life). A story with people is `excited`.

## The plan
```json
{
 "slug": "r1-twisted-tower",                 // the folder's name: the assignment's slug_prefix and a short name
 "kind": "line", "shape": "build-up", "track": "Orbit",      // from the assignment, as given (tracks: Orbit, Eclipse, Monolith, Rockets, Daybreak)
 "topic": {"slug": "hyperboloid-tower", "topic": "A curved tower made of straight sticks", "subject": "Math", "level": "high school"},
 "hook": "Curved tower, *straight* sticks",  // the cover's title: 42 letters at most, three to five words, no question, the key word in *stars*
 "payoff": "name",                           // the line that gives the answer
 "terms": {"hyperboloid": "name"},           // hard word -> the line that explains it
 "vo": {"voice": "Jack John", "tone": "conversational", "lines": [
  {"id": "hook", "text": "This tower looks curved, but every stick in it is *straight*."},
  {"id": "build", "text": "You can build one from two rings and some *sticks*."}
 ]},
 "shots": [
  {"id": "tower", "on": "hook", "place": "bay"},                      // starts with a line
  {"id": "one", "on": "hook", "word": "every", "place": "bay"},       // or on a word of it ("n": 2 = the second time it is said)
  {"id": "rings", "on": "build", "place": "desk"}
 ],
 "sounds": [
  {"play": "ting", "on": "hook", "word": "straight"},
  {"play": "tick", "on": "build", "word": "from", "times": 20, "over": 1.3, "climb": 7}
 ],
 "cover": {"shot": "one", "at": 0.85, "alt": "A white tower made of thin sticks stands in a bay at sunset. One stick glows yellow."}
}
```
(The comments are for you; the real file has none. It also needs 9 to 15 lines, 8 to 16 shots and 4 or more sounds.)

- **`lines`**: one sentence each. Words in `*stars*` are key words: amber in the captions. One per line, the word that matters.
- **`shots`**: 8 to 16, in the order they are said, in at least two places. The first starts with line 1. No shot stays for more than 18
  words (about 6 s), and most should be shorter: a line with two ideas in it gets two pictures. The payoff line has a shot of its own.
  The last line has none: the end card comes over the last picture. The cut lands on the beat just before the word, by itself.
- **`sounds`**: at least 4, made by what is *in the picture* (see "Sounds").
- `app`: only in app reels (see "App reels"). A music reel leaves out more (see "Music reels").

`plan.sh validate` checks all of it. When it says a line has a problem, change the line; when it says a shot stays too long, add a picture.

## Accuracy: compute.py
`compute.py` (plain Python 3, standard library only) works out every number the reel says or shows and every path, curve or shape the scene
draws, **asserts each claim**, and writes `data.json` next to itself. `validate` runs it first; a failed assert stops the plan. The scene
imports `./data.json` and draws from it. It never holds a number that is a fact, or a label with a number in it. Round the way the voice says it
("about ninety percent": assert that it rounds to 90) and keep the exact value beside it. Write each checked claim as a line in
`data["claims"]`, so the fact-check subagent can read what was checked.

Draw the physics as it is: a thrown ball follows its real curve, a pendulum its real swing, a gear its real ratio. If something is not
to scale on purpose (the distance of the Moon), don't let a line or a label claim that it is.

## The scene
`scene.ts` exports `scene`: for every shot id in the plan, a camera and a `draw`. This one is complete:
```ts
import { type Draw, type S, type Scene, type V3, add, orbit, out3, person, prog } from '../../scene';
import data from './data.json';

const { reach: R, height: H } = data;
/** where the ball is, from 0 (it leaves the hand) to 1 (it lands): the same curve in every shot */
const at = (k: number): V3 => [-1.1 + R * k, .2 + H * 1.5 * (1 - k * k), 0];
const path = (k: number) => Array.from({ length: 24 }, (_, i) => at(k * i / 23));
const cliff = (g: Draw) => { g.box([-3, H / 2, 0], [2.6, H, 2.6], 'stone'); person(g, { at: [-2.3, H, 0], size: .42 }, { shirt: 'orange', arms: [10, 80] }); };

export const scene: Scene = {
  // the ball leaves the hand on the word "throw" and draws its path behind it
  throw: { blur: 3, cam: orbit({ look: [[-1.4, 3.4, 0], [-.7, 3, 0]], size: [6.4, 5.2], az: [116, 80], el: [-3, -5], fov: 44 }),
    draw: (g, s) => { cliff(g); const k = prog(s.said('throw'), .1, 1); g.ball(at(k), .24, 'plastic red'); g.trace(path(k), { color: '#ffd84a', width: 8 }); } },
  // close to it, half way down: what pulls on it
  pull: { cam: orbit({ look: [add(at(.5), [0, -.5, 0]), add(at(.62), [0, -.5, 0])], size: [2.6, 2.1], az: [70, 98], el: [-9, -5], fov: 44 }),
    draw: (g, s) => { cliff(g); const p = at(.5 + .12 * s.k), k = out3(s.on('gravity', .5)); g.ball(p, .24, 'plastic red'); g.trace(path(.5 + .12 * s.k), { color: '#ffd84a', width: 8 });
      if (k > 0) { g.arrow(add(p, [0, -.34, 0]), add(p, [0, -.36 - 1.1 * k, 0]), .06, 'glow amber'); g.label('gravity', add(p, [0, -.9, 0]), { side: 'right', k }); } } },
};
```
Everything is worked out from the moment `s`, never remembered from the frame before: frames are drawn out of order. So no
`Math.random` (use `rand(i, seed)`), no dates, no timers, no network. A scene imports `'../../scene'`, `./data.json` and its own `./files`.
Sizes: y is up, the ground or table top is y = 0, the subject stands at the origin and is about 6 units tall.

**The moment, `s`:**

| | |
|---|---|
| `s.t`, `s.k`, `s.dur` | seconds since the shot began; 0 to 1 through the shot; how long it lasts |
| `s.said('word')` | seconds since the voice began that word, below 0 before it. Any word of the script; `s.said('word', 2)` is the second time it is said |
| `s.on('word', .4)` | 0 to 1 over 0.4 s from that word (`s.on('word', .4, out3, 2)`: eased, the second time): for things that appear, grow or turn |
| `s.line('id')` | seconds since a line began |
| `s.beat`, `s.T` | beats of the music, seconds, both since the reel began |

Things should happen **on the word that names them**. Time them with `s.said` and `s.on`; use `s.k` for slow moves that last the whole shot. The
real voice may be a little faster or slower than you expect, so never build on `s.t` reaching a certain value late in a shot.

**The camera** always moves. Every number can be a pair `[from, to]`:
- `orbit({look, size, az, el, fov, roll})` looks at the point `look` from around it. `size`: how many units tall the part of the picture is that
  no words cover (bigger = further away). `az`: the side in degrees (90 is the front, with +x to the right), `el`: the height in degrees. `fov` 20 is flat,
  34 usual, 60 dramatic.
- `top({look, size, spin})`: straight down, flat like a drawing. For circles, maps, angles, paths.
- `rail({from, to})` goes straight from one camera to another; `blend(a, b, k)` swings between two. Or write your own:
  `cam: s => ({ pos: […], look: […], fov: 60 })`.
- `blur: 3` (up to 5) on a shot smooths things that move fast. It makes the shot that many times slower to draw: only where it shows.

**What you draw with:**

| Call | What it draws |
|---|---|
| `g.ball(at, r, look)` | a ball; `r` as `[x, y, z]` makes an egg |
| `g.rod(a, b, r, look)`, `g.pill(a, b, r, look)` | a round stick from a to b, flat or round ends |
| `g.box(at, [x, y, z], look, turn)` | a block; `at` is its middle; `turn` like `['y', 30]` or `[['y', 30], ['x', 10]]` |
| `g.ring(at, r, thick, look, axis)`, `g.disc(at, r, h, look, axis, hole)` | a hoop of wire; a coin or washer |
| `g.cone(base, tip, r, look)`, `g.arrow(a, b, r, look)` | |
| `g.tube(points, r, look, closed)` | a bent pipe or wire through points |
| `g.slab([[x, z], …], h, look, holes)` | a flat shape with a thickness, lying on y = 0 |
| `g.sheet((u, v) => [x, y, z], look, [n, m])` | any curved surface, u and v from 0 to 1 |
| `g.turned([[radius, height], …], look)` | a shape turned on a lathe: vases, bottles, bowls |
| `g.solid(points, faces, look)` | any shape with flat faces |
| `g.sculpt(…)` | what the clay people are made of (`human`): you don't need it |
| `g.dots(points, r, look, colors)` | many balls at once: crowds, atoms, stars. Use it instead of hundreds of `g.ball` |
| `g.planet('earth', at, r, {spin, tilt, sun})` | earth, moon, mars, jupiter, saturn or sun, with their real surface |
| `g.beam(a, b, width, color, k)`, `g.glow(at, r, color, k)` | light: a line of it, a soft blob of it |
| `g.card(at, w, h, key, paint, {turn, lit})` | a picture you paint on a canvas: a graph, a page, a sign. Put everything that changes into `key` |
| `g.group({at, turn, size}, () => {…})` | moves, turns and sizes everything drawn inside together |
| `g.mood({dark, tint, lean, lamp, bare})` | the light: `dark` 0 to 1 (glowing things stand out), a color it leans to, one extra lamp |
| `g.label('text', at, {side, k, size, color, sub})` | words at a point, on a dark plate |
| `g.dim(a, b, '2.5 cm', {k, color, size})` | a measured length between two points |
| `g.trace(points, {k, color, width, dash, close})` | a bright line over the picture: a path, an outline, an angle |

A misspelled call or color is refused with the right names.

### Materials and colors
A look is `'steel'`, `'plastic red'`, `'glow amber'`, `'#ff3b22'` or `{mat: 'wood', color: 'sand', opacity: .4, glow: 1.5, rough: .2}`.
- Materials: `matte`, `plastic`, `metal`, `steel`, `chrome`, `brass`, `gold`, `copper`, `wood`, `paper`, `stone`, `rubber`, `glass`, `water`, `ice`, `glow`, and `clay`, for things that belong to the people of a story.
- Colors: `white`, `cream`, `sand`, `brown`, `black`, `ink`, `grey`, `silver`, `red`, `orange`, `amber`, `yellow`, `green`, `leaf`, `teal`, `blue`, `sky`, `navy`,
  `violet`, `lilac`, `pink`, `skin`, `blood`.

### Ready-made things
Each takes `g` first, then where it is: `{at: [x, y, z], turn: ['y', 40], size: .5}`.

| | |
|---|---|
| `person(g, f, {shirt, trousers, arms, legs, out})`, `astronaut(g, f, {arms, legs, bend})` | 6.5 tall, facing +x; `arms: [left, right]` in degrees raised to the front |
| `car(g, f, {look, roll, lights})`, `plane(g, f, {look})`, `boat(g, f, {look, sail})`, `rocket(g, f, {look, fire, t})`, `station(g, f)` | 5, 9 and 4 long, 6 tall, 11 wide |
| `tree(g, f, height, 'leaf' or 'pine')`, `mountain(g, f, {h, r, snow})`, `house(g, f, {look, roof, lit})` | |
| `mat(g, size)` | the blue cutting mat with centimeters for the desk; its top is at `MAT` |
| `ruler(g, a, b, {wide, roll})`, `spring(g, a, b, {r, turns})`, `gear(g, at, r, teeth, degrees, look)`, `magnet(g, f)`, `bulb(g, f, on)` | |
| `dice(g, f, size)`, `coin(g, f, r, look, mark)`, `clock(g, f, r, hour)`, `cup(g, f, {r, h, level, drink})`, `phone(g, f, key, paint)` | |
| `atom(g, f, {r, electrons, t})` | |

Helpers: `add sub times dot cross len unit mix` for points, `polar(degrees, r, y)`, `rot(point, axis, degrees)`, `lerp clamp`, `prog(t, a, b)` (0 to 1
while t goes from a to b), `smooth in3 out3 out5 io back glide` to ease, `hit(t)` a shake, `pulse(t)` a flash that fades, `rand(i, seed)`, `noise(seed, t)`, `DEG`.

### Places
Each is a real setting with its own light. Take the one where the thing really happens, and change at least once in a reel.

| Place | |
|---|---|
| `desk` | a wooden workbench: models, geometry, anything you could build |
| `lab` | a white table in an old physics lab: experiments, chemistry, measuring |
| `studio` | a dark polished floor and violet light: shapes, numbers, atoms |
| `bay` | the open sea at sunset: towers, bridges, ships, waves |
| `field` | a green valley under mountains: throwing, falling, plants, animals, weather |
| `stadium` | the grass of an empty stadium: sport, running, distances |
| `rooftop` | a city roof in the evening: light, sound, electricity |
| `night` | a rocky desert under the Milky Way: stars, light, big questions |
| `hall` | an old aircraft hangar with sun through tall windows: machines, engines, swinging and crashing things |
| `desert` | sand and rock under a hard sun: heat, geology, history |
| `city` | a cobbled quay among modern buildings: cars, crowds, houses, money, maps |
| `space` | space with the real Milky Way: planets, orbits, gravity |
| `deep` | under water, or inside a living thing: cells, molecules, pressure |
| `day` | a bright morning with a painted sky and nothing else: for sets a scene builds itself, such as a harbour or a street |
| `inside` | soft lamp light and nothing else: for a room a scene builds itself |
| `cut` | a plain pale wall: side views and models cut open |

## What makes a picture work
The whole look depends on this list. Go through it for every shot.

- **Show the sentence, don't illustrate the topic.** "The middle gets thinner" shows the middle getting thinner on the word "thinner". A nice view of
  the object while the voice talks about something else is a wasted shot.
- **Big.** The subject fills the picture area, about y 480 to 1440 of 1920. A thing 6 to 7 units tall needs `size` 5.5 to 7.5. If in doubt,
  move closer: a close-up of the one part that matters beats the whole object.
- **Something happens** in every shot, not only the camera: it turns, falls, lights up, breaks, grows, is measured.
- **The words need room.** The first line is a big title down to about y 500, so in its shots keep the top of the subject below that: raise the
  `look` point. Captions sit at y 260 to 340 in all other shots, the mark at the bottom from about y 1480. Nothing important goes there.
- **Low cameras look best** (`el` -4 to 7). From high up everything becomes a small model on a floor; use `top` when the idea is flat.
- **One thing at a time is bright.** Fade what isn't the point with `{mat: 'wood', opacity: .3}`, or darken the place with `g.mood({dark: .6})` and let the
  one thing glow.
- **Light that shows**: a `beam` inside a stick is hidden by the stick. Draw the lit part again with `'glow amber'`, a hair thicker, and add a wide,
  faint `beam` around it. Glows add up: ten that overlap are a white blot. Keep `k` near .1 for each, .02 for steam or mist.
- **Labels stand beside the thing**, never over the arrow or the part they name. Three words at most, two labels in a picture at most.
- **The first frame counts.** The reel starts mid-movement on its strangest picture, not on an empty table.
- **Cut to something different**: another size, another side, another place. Two shots in a row that look alike feel like one that doesn't move.
- `person` is for scale and for doing things. Somebody whose face matters is a `human` ("Story reels with people"). Never two people just standing there.

`check` measures all this: a shot that stands still, is nearly black or white, or hides its subject behind the words is refused with
its name; "moves little" is a warning worth acting on.

## Sounds
Sounds make the pictures real. Give them to what you see hitting, turning, lighting up. The first frame, the answer, and
every cut to another place have theirs already. `on` + `word` (or `shot`) says when, `after` adds seconds, `gain` changes the level in dB (-8 for something in the
background), `times`, `over` (seconds) and `climb` (semitones) make a row of them, `note` 0 to 6 picks the pitch of the tuned ones (`bell`, `sparkle`, `rise`, `swell`).

**A cut that stays in the same place is silent.** `whoosh`, `swish`, `gust`, `wind`, `rise` and `swell` are refused there. Use them at a cut to another place, or on
the `word` for something that moves in the picture (a throw, a swing). The music stays at one level all the way through.

| Sound | |
|---|---|
| `boom`, `crash`, `thud`, `rumble` | something big arrives, falls, takes off |
| `knock`, `clank`, `ting`, `tick`, `pop`, `snap`, `click` | wood, metal, glass; one small thing clicks into place, appears, breaks |
| `whoosh`, `swish`, `gust`, `wind` | something passes, a quick move, a slow big one, outside |
| `rise`, `swell`, `bell`, `sparkle`, `coin` | leads up to something; a label; many things light up; a point won |
| `spring`, `creak`, `ratchet`, `engine`, `zap`, `ticktock`, `heart`, `shutter`, `typing` | what they say |
| `splash`, `drop` | water |

## The cover
`cover` is one moment of one shot (`at` 0 to 1 through it, or on a `word`), with the hook on it. It is seen as a small tile in the profile's
grid, so take the simplest, brightest, strangest picture: one thing, close up. `alt` says in one or two plain sentences what the picture shows.

## Story reels with people
One or two reels a day tell a story: `"kind": "line"`, `"shape": "story"`. Somebody claims something everyone laughs at, it comes to a test, they win, and the reason they win is
the topic. People watch because they want to know who is right, and they learn the topic because it is the answer. Read `reels/examples/r3-ugly-ball/` from
start to finish: it is the reel Armaan approved, cut to today's length. Take over how it is built and its main character, never the champion, the joke or its sentences.

**How it goes** (32 to 42 s, a new line every three or four seconds, so nothing is said that the pictures already show):

| When | What |
|---|---|
| 0 to 5 s | the most absurd moment, already happening: who does what to whom ("This boy is about to embarrass the best golfer in the country …") |
| 5 to 7 s | somebody with more power laughs or gets angry, and says so in "quotes" |
| to about 14 s | the test, at once, and it works; the other one can't stand it, and shouts what only they would. The reason is still not given |
| to about 27 s | the answer: "If you used Memora, you'd know that …", then the mechanism as **one clear picture**, seen in 3D from inside. This is the part that teaches: exact, calm, nobody in it |
| the end | where you meet the same thing today, and a **punchline**: what the loser does now. Then "To learn more, sign up today." |

**The script**
- **8 to 12 lines, 100 to 115 words**, the last one included, and at most **610 characters**: the voice is paid by the character. About 108 words is right. Line 1 may have 20 words at most. Everything else in "The script" holds: full, simple sentences, everyday words,
  one Memora line, numbers from `compute.py`.
- **People speak**, in "quotes", in two lines at least, the first time in the first three lines. What they shout may be short and may have an exclamation mark; the teller never does either.
- **Words you can feel**: laughs, screams, begs, shaking, furious, humiliated, ugly, impossible. Say what somebody does or feels, then show exactly that on the face. One strong word a sentence.
- Present tense. "But", "so" and "then" lead from one line to the next; if "and then" fits everywhere, there is no fight in it.
- `tone` is `excited`, as a rule. One take for the whole script, as always.
- `"hush": {"from": {"on": "hammer", "word": "And", "after": -0.25}, "to": {"on": "hammer", "word": "hitting"}}` stops the music before the punchline and brings it back on its last words.

**Who is in it.** The main character, somebody who is against them, and a crowd if it helps. They have to be *somebody*: decide who they are before you write a word, because the best line is one that only this person would say.

- **The main character is the same in every story**: `HERO`, a boy with goggles pushed up in his hair, a leather tool apron and a lantern that never leaves him. Never change his looks, his clothes or his age. He is
  curious and stubborn, tries things out instead of arguing, stays calm when others shout, and says very little, dry and a bit funny ("Did your dog chew on that?" "Twice."). His weak spot: he can't leave a thing alone once
  he wonders about it. When he looks at something closely, he lifts the lantern to it. The script calls him "this boy" or "the boy"; he has no name and no job.
- **Whoever is against him is a different person every time**: another job, face, hair, age, build, clothes and way of talking, a man or a woman. `against` in the assignment says which kind today:
  - `know-it-all`: loud, admired, far too sure, and loses every time (a champion, a head chef, a ship's captain, a judge, a star of the stage). The part comes back, the person never does.
  - `one-off`: nobody like that has been in a reel before. A guard who takes every rule literally, a duchess who is bored by miracles, a salesman who believes his own adverts, a very polite thief, a grandmother who bets on
    everything. It may even be somebody who means well and gets in the way.
- **`cast` in `plan.json` says who they are**, before the script, and the checks read it:
```json
"cast": {
  "hero": {"wants": "to see if a scratched ball flies further"},
  "champion": {"wants": "to stay the best golfer in the country", "flaw": "he cannot bear to lose, so he copies what beat him",
               "habit": "strokes his moustache when he feels sure", "seen": ["champ", "rage", "mad"], "keeps": "a gold medal on his coat"}
}
```
  The name is what the voice calls them. `wants` and `flaw` pull in different directions, and **the flaw makes the ending**: he can't bear to lose, so he sits up all night hitting his new balls with a hammer. `habit` is one small thing
  that shows in at least 3 shots (`seen`): when they feel sure, when it starts to go wrong, and at the end, when it no longer helps. `keeps` is one object they are never without.
- **Everybody talks like themselves.** Each line in which somebody speaks says who: `{"id": "dog", "says": "champion", "text": "\"Did your dog chew on that?\""}`. The main character speaks at least once. Nobody says what anybody
  would shout: "That's impossible!", "No way!", "I don't believe it!" are refused. A champion shouts "Nobody beats me!", a judge "I decide what falls first!", a chef "Not in my kitchen!".

They are all **made up**. Never a real person, never words or deeds given to somebody who lived, never "this really happened". The time, the place, the objects and what the experiment does are real: check them like every other claim. The one who gets laughed at
is right in the end, and the joke is on the one who laughed: on being so sure, never on a body, a face, money, where somebody is from, or how clever they are. Nobody gets hurt.
Nothing a 13-year-old could copy and get hurt by: no fire, height, traffic, electricity or closed cans as a dare.

**The pictures**
- **16 to 28 shots**: a new one every second and a half, and none that stays for more than 9 words. Cut on the word, inside the line. Two shots in a row never look alike: face, hands, the thing, the crowd, wide, from below.
- Faces close up. A face fills the picture when somebody feels something (`size` 2.7 to 3.5, `look` at a height of about 5); two people need `size` 5.5 to 6.5.
- **Every shot is one act**: laughs until tears come, tears a hat off, points, hides a face. Someone who only stands there is a wasted shot.
- The captions are big and low in these reels (about y 1300 to 1400), so keep hands, labels and things that matter above that; the top of the picture is free, except during the Memora line.
- At least two places: the story's own, and another one (`studio` is good) for the mechanism.
- Give it at least 8 sounds: what hits, drops, creaks, a `whoosh` past the camera, a `boom` when somebody shouts.
- Write what comes back (the ball, the crowd, the swing) once as a function at the top of `scene.ts`, and use it in every shot.

**`human(g, s.T, frame, who, doing)`** draws somebody made of clay: 6.5 tall, facing +x. `frame` is `{at, turn}`; `turn: ['y', -84]` faces the camera at `az` 90, and `turn: facing(a, b)` turns somebody at `a` to somebody at `b`.
`who` stays the same in every shot, `doing` is what this moment needs. **People move like puppets, twelve steps a second**: take `{ step: s }` instead of `s` in a shot with people. The camera stays smooth by itself; when something
fast flies through the same shot, take both (`(g, s) => { const p = s.step; …`), `p` for the people and `s` for the rest.
```ts
const BOSS: Who = { ...CAST.boss, face: 'square', hair: 'swept', hat: 'top', overColor: '#7a2f8f', neck: 'bow', seed: 12 };
// in the scene
  fight: { cam: orbit({ look: [[0, 3.6, 0], [.2, 3.8, 0]], size: [6.2, 5.4], az: [84, 96], el: 1, fov: 34 }),
    draw: (g, { step: s }) => {
      human(g, s.T, { at: [1.9, 0, 0], turn: facing([1.9, 0, 0], [-1.9, 0, 0]) }, BOSS, { mood: ['smug', 'shout', s.on('cheating', .15)], talk: chat(s.said('You'), 1.2), right: 'point', left: 'hips', lean: 12, shake: .4 });
      human(g, s.T, { at: [-1.9, 0, 0], turn: facing([-1.9, 0, 0], [1.9, 0, 0]) }, HERO, { mood: 'smug', tilt: 5, look: [3.6, 5.2, 0] }); } },
```
- **Who**: `HERO` as he is. For everybody else start from `CAST` (`showman`, `farmer`, `boss`, `engineer`, `scientist`, `kid`, `captain`, `queen`, `chef`, `philosopher`, `skater`, `runner`, `teacher`) and change at least the face, the hair,
  the clothes and the `seed`, until they are somebody else.
  - The head: `face`: `soft`, `long`, `wise`, `round`, `square`, `sharp`, `broad`, `fine`. `hair`: `messy`, `short`, `swept`, `curly`, `afro`, `long`, `bun`, `pony`, `sides`, `wild`, `none`. `hat`: `straw`, `hard`, `cap`, `top`, `crown`,
    `captain`, `flat`, `chef`, `beanie`, `laurel`. `moustache`: `curled`, `bushy`. `beard`: `short`, `long` (with no moustache of its own). Also `skin`, `hairColor`, `hatColor`, `eyes`, `lashes`, `freckles`, `glasses` (or their colour), `goggles`, `age` (0 to 1).
  - The clothes: `over`: `overalls`, `suit`, `tails`, `coat`, `apron`, `tools`, `hoodie`, `puffer`, `robe`. `neck`: `tie`, `bow`, `scarf`, `headphones`. Also `top`, `bottom`, `shoes`, `overColor`, `neckColor`, `stripes`, `skirt`, `rolled`, `medal`. `lantern` belongs to `HERO`.
  - The body: `build` (0 slim to 1 broad), `tall` (a child is about .8). Another `seed` gives another nose, mouth and rhythm.
- **The lantern** looks after itself: it hangs in a hand that is free, and on the belt when both are busy. A hand that holds something (`inLeft`, `inRight`) or is sent to a point is busy.
- In a crowd, give the ones at the back `far: true`: they are drawn with less detail, and much faster.
- **`mood`**: `calm`, `happy`, `proud`, `laugh`, `smug`, `angry`, `shout`, `shock`, `worried`, `sad`, `puzzled`, `focus`, `sleep`; `[from, to, k]` changes it on a word.
- **`arms`**, or `left` and `right`: `down`, `hips`, `belly`, `hold`, `offer`, `point`, `point up`, `point down`, `up`, `cheer`, `head`, `face`, `chin`, `shrug`, `fist`, `cross`, `back`; or a point `[front, up, out to its own side]` where the hand is; or
  `[from, to, k]`. `inLeft` and `inRight` draw what a hand holds: `inRight: () => g.ball([.1, .2, 0], .4, 'gold')`.
- **The body**: `look` (a point in its own frame, or `[to its right, up]` in degrees), `tilt`, `lean`, `sway`, `crouch`, `sit`, `jump`, `squash`, `shake`, `walk` (units walked so far), `run`, `sweat`, `tears`. `talk: chat(seconds since the words began, how long)`
  moves the mouth.

## Music reels
A `music` reel has no voice and no sound effects, only its track. People watch it because the picture is satisfying, and they read a few words on the
way. So choose the picture first: one thing that moves, builds up or falls into a pattern, and **resolves** at the answer. Then write the lines
around it.
```json
{
 "slug": "r5-pendulum-wave", "kind": "music", "shape": null, "track": "Eclipse",
 "vo": {"lines": [
  {"id": "claim", "text": "Nobody is steering these *balls*."},
  {"id": "waves", "text": "That is enough to make all these *patterns*.", "beats": 8}
 ]}
}
```
`topic`, `hook`, `payoff`, `terms`, `shots` and `cover` are as in every plan. There is no voice, no tone and no `sounds`.
- **5 to 9 lines of 3 to 9 words**, the last one included ("To learn more, sign up today."). Full, simple sentences, one idea each: they have
  to be read in two or three seconds while something moves. Line 1 is the claim and stands there from the first frame. The `payoff` line gives the answer in
  the second half and shares a key word with line 1. No line names Memora: the mark and the end card do.
- **The beat is the clock.** All tracks have 120 beats a minute, so a beat is 0.5 s and a bar 2 s. A word comes up every half beat, and a line stands for 4 to
  6 beats, by its length. `"beats"` (an even number, 4 to 16) gives one more time when the picture needs it. The answer and the end card always open a bar,
  and the music drops away for the bar before the answer and comes back with it. The whole reel is 15 to 28 s.
- **5 to 14 shots**, cut on a line or a word like in every reel; `s.said` and `s.on` give the moment a word comes up. Use `s.beat` and `s.T` to let things land *on
  the beat*: a ball that bounces, a light that goes on, a gear tooth. That is what makes these reels work.
- The motion should run on through the cuts: work it out from `s.T` (seconds since the reel began), not from `s.t`.
- The words stand at the top, down to about y 520. Keep the subject below that in every shot.

## App reels
```json
"app": {"feature": "course", "on": "ask", "from": "click:generate-0.4", "to": "outline_scrolled"}
```
**One line, then back to the topic.** The window opens with the line `on` and closes when it is over, 3 to 5 seconds later. That line is all the voice says about
Memora: "If you ask Memora why, it builds you a whole course." It is one sentence of at most 14 words, it ends with the thing that gets made, and no other line
talks about the course, the quiz or the cards. Never over the first line or the payoff. `feature` (`course`, `quiz` or `flashcards`) is the assigned one.
- **The window shows the whole build in that time**: from the click on Generate until everything is there. The recording is fast-forwarded by itself to fit the line,
  and the finished thing stands still for the last 0.8 s. `from` hangs on `click:generate`. `to` hangs on `outline_scrolled` (or `outline_done`) for a course,
  the moment the last part of the outline is on the screen, and on `results_open` for a quiz or flashcards (`results_open+2` with a short scroll down the list).
  Seconds can be added or taken away (`click:generate-0.4`).
- Never how useful it is, only what it makes.
- The camera follows the clicks by itself. `"view": {"still": true}` keeps the whole page still instead (for recordings that move on their own).
- The picture behind the window keeps moving, quietly: a slow, calm shot, no labels.

**`content/`** is what the app "makes" on camera, on the reel's own topic: `course.json`, `quiz.json` or `flashcards.json`, matching `feature`. Start from
the example's or from `reels/plan/validate_content.py`, which says what each needs. A course has **7 to 9 nodes**, even if only the first shows; write
`node_content` for at least the first 3 and any the reel opens. Its text follows the script's rules: simple, true, American spelling. The
prompt typed in the recording has to contain one of the pack's `match` words.

**`capture.json`** drives the demo app:
`{"name": "<slug>", "start_url": "/agent", "viewport": {"w": 1320, "h": 860}, "steps": [...]}`
Steps: `pause {ms ≤ 5000}` · `hover {target}` · `click {target, as?, expect_url?, cut?}` (cut: edit out the wait for the next page) · `type {text}` (≤ 180 chars total) ·
`wait {for: {load|url|enabled|css|role+name|text}, cut?}` · `press {key, times?}` · `scroll {dy | to: "top"|"bottom", ms}` (scrolls the
open dialog if there is one, else the main scroll area; `to` goes exactly to that end) · `speed {k: fast|normal, x?}` ·
any step can carry `"mark": "name"` (plus `"box": <target>` to record where an element is). The start URL per feature is checked
(`/agent`, `/quizzes`, `/flashcards`). `APP-MAP.md` lists the pages and targets that work; the four scripts in `reels/capture/reels/` and the example's
`capture.json` are step sequences that ran: change their prompt and marks rather than writing one from nothing.
Recording takes 10 to 13 times as long as the clip, so stop it a second after the last thing you show: the finished outline or list, never the lessons, the viewer or a card. The mouse glides to each target;
a target that isn't there stops it after 20 s.

**Look at the recording** when it is done. `~/reels-run/recordings/<slug>/` has `clip.mp4` and `events.json` (every mark and click with its time). Put a picture of every
second on one sheet and read it:
```bash
cd ~/reels-run/recordings/<slug> && ffmpeg -v error -y -i clip.mp4 -vf "fps=1,scale=440:-2,tile=5x8" -frames:v 1 sheet.jpg
```
It shows your topic, no error, no spinner that stays, no login page. Otherwise fix the steps and record again.
