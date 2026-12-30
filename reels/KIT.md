# KIT: how a reel is written and drawn

There are two kinds of reel (Armaan, 30 December 2026):

| `kind` | What it is |
|---|---|
| `story` | 55 to 80 s. Somebody wants something, things happen, and **inside the story something is really explained**, so well that people can tell it on. Clay people in a world built for this one story, jokes, high stakes. |
| `education` | 20 to 38 s, short and crisp. **A question people may have wondered about, but hardly anybody knows the answer to**, worked out in front of our eyes with solid blocks, glowing equations and light. **No people.** |

One reel is one folder, `~/reels-run/plans/<slug>/`:

| File | What it is |
|---|---|
| `thinking.md` | what you thought before you wrote: what is true, the ways it could be told, the drafts, what somebody understood who heard it once |
| `compute.py` | works out every number and shape, asserts each claim, writes `data.json` next to itself |
| `plan.json` | the script, the shots, the sounds, the cover |
| `scene.ts` | how each shot looks: a camera and a `draw` function per shot. Put the world it plays in into a file of its own (`world.ts`) |

**Read the two examples from start to finish before you write**, thinking.md first: `reels/examples/r1-clown-nose/` (a story Armaan approved) and `reels/examples/r2-missing-corner/` (an education reel in the look Armaan asked for).
They show how good it has to be and how it is built. **They are not a template.** Never take over their order, their jokes, their first or last picture, or their people (apart from `HERO`). What an education reel does take over is the **look** ("The look of an education reel").

## Thinking
You are the writer and the director. Nobody tells you how the reel goes: not this guide, not the examples, not the last reel. **Spend more time here than on anything else.** The run has all morning,
and a reel is as good as its idea. `thinking.md` keeps what you thought, under these seven headings, and `validate` reads it:

1. **`## What is true`** How does it really work? Look it up in good sources, name them, and find out where the usual explanation is wrong. Then find the one thing that surprises *you*. Write down what would be false to say.
   Do this for all three topics of the assignment before you choose one, and take the one you would tell a friend about tonight.
2. **`## Directions`** At least four really different ways to tell it, each under its own `### name`, with what we see first, what happens, where the explanation is, how it ends, and what is weak about it. The first idea is the one
   everybody has, so go on after it. Ask: who would care about this most? Where would it go wrong? What if it is told from the end, by the thing itself, in one single shot, as a crime, as a cooking show, by somebody who gets everything wrong?
   What has nobody ever seen? `recent` in the assignment shows how the last reels were told (`told`): not that way again.
3. **`## The one I took`** Which one, and why it fits *this* topic and would not work for another one. If it would work for any topic, it is a formula: go back.
4. **`## Draft 1`** The whole script, written down fast.
5. **`## Draft 2`** The whole script again from an empty page, not a repair of the first one. Read both out loud. Where would a thumb move on? Which line could go without anybody missing it? Which line could be in any reel?
6. **`## What I changed`** What got cut, what got better, and why. The script in `plan.json` comes after this, and it is better than both.
7. **`## Heard once`** Somebody who knows nothing about it hears the script once (the runbook says how) and explains the answer in their own words. Put their words here as they came. If the explanation is wrong or missing, it is the
   script's fault: rewrite and let somebody else hear it.

**No formula.** A bet, a rival who laughs and loses, "and then it goes wrong", a hero who was right all along: each of them works once in a while and gets boring every day. Nothing in the checks asks for any of it. A story can be a search, a
mistake, a race, a trial, a swindle, a rescue, a very bad day, two friends who misunderstand each other, one long chain of consequences. What every good one has: somebody we understand at once, who wants something; something that really
matters to them; a next moment we want to see; and an explanation the story could not do without. The story turns because of how the thing works.

**What makes people stay:** the first picture is impossible or wrong, and already moving. Every line gives something new: a fact, a turn, a joke. Lines lead on with "but" and "so". If "and then" fits everywhere, nothing is at stake. Jokes come from who
somebody is, or from what the picture does while the voice says something else. Particular beats general: "until he's ninety" is funnier than "for a long time".

## The script
It is said out loud once, while pictures move. The numbers are different, everything else holds for both kinds.

| | `story` | `education` |
|---|---|---|
| Length | 55 to 80 s | 20 to 38 s |
| Words | 185 to 255 | 55 to 96 |
| Lines | 10 to 28 | 5 to 14 |
| Characters, the [directions] included | 1300 at most | 480 at most |
| Lines that explain | 3 or more, 40 words together | 3 or more, 35 words together |
| Shots | 22 to 50, none longer than 13 words | 8 to 22, none longer than 14 words |
| Sounds | 12 or more | 4 or more |

- **It explains something for real.** `explain` in the plan holds the question, the whole answer, the lines that explain it and the `secret`: the one to four key words that give the answer away. The explaining lines go step by step: what is there, what it does, and
  why that leads to what we saw. A name for the effect is no explanation. One clear picture carries it, seen from as close as you like, and it is exact.
- **Don't give it away.** Line 1 and the cover never say a `secret` word. They make people wonder; the answer lands in the `payoff` line, which has a picture of its own.
- **Line 1 has 24 words at most** in a story. In an education reel it has 12 at most, because it stands as a title over the first picture. It may be a question, but a sight is stronger than a question.
- **Full, simple sentences**, 24 words at most, and between 5 and 14 on average. Everyday words. A word of four or more syllables, or eleven or more letters, goes in `terms` with the line that explains it. Nothing clipped, no echoes ("No glue, no nails").
- **The end runs into the beginning.** There is no end card, no sign-up and no goodbye: the last line leads into the first one and the last picture becomes the first picture, so that the reel can go round and round.
- **Nobody says Memora.** No line sells anything. The name stands on one thing in the picture, where it could really stand (a ship's sign, a van, a mug, the ruler on the workbench): `sign` says in which shot and on what.
- Every number said is in `data.json` ("ninety percent" = 90 or 0.9, "a third" = 0.333), made-up ones of a story too.
- American spelling, no dashes, no colons. `validate` refuses contrast framing ("not just X, but Y"), set-ups ("here's the thing"), presenter filler, buzzwords and slogans. When it flags a line, say the whole thing another way.

| Instead of | Say |
|---|---|
| "Angular momentum is conserved." | "When she pulls her arms in, she has to spin faster." |
| "The kicker? It never lands." | "The ball keeps falling, but it never reaches the ground." |
| "This is due to wave interference." | "Where one goes up, the other goes down, so they almost cancel out." |
| "He was very angry." | "The captain is so shocked that his mustache falls off." |

**Directing the voice.** Jack John says everything, in one take. A line may begin with a direction in square brackets, which holds until the next one: `[excited]`, `[shouting]`, `[whispering]`, `[deadpan]`, `[amused]`, `[laughing]`, `[boastful]`, `[proud]`,
`[mysterious]`, `[curious]`, `[surprised]`, `[worried]`, `[nervous]`, `[sad]`, `[annoyed]`, `[sarcastic]`, `[serious]`, `[calm]`, `[warm]`, `[conversational]`, `[sighs]`, `[gasps]`. Change it when the feeling changes; every character is paid for. `[pause]` or `[short pause]` may
stand inside a line. The explanation is calm.

## The plan
```json
{
 "slug": "r2-missing-corner",                // the folder's name: the assignment's slug_prefix and a short name
 "kind": "education", "track": "Orbit",      // from the assignment, as given (tracks: Orbit, Eclipse, Monolith, Rockets, Daybreak)
 "topic": {"slug": "quadratic-formula-derivation", "topic": "Where the quadratic formula comes from", "subject": "Math", "level": "high school"},     // one of the assignment's three choices
 "hook": "One missing *corner*",             // the cover's title: 42 letters at most, three to five words, the key word in *stars*
 "told": "The finished blocks with a hole in them come first, then the equation turns into those blocks step by step until one piece fills the hole.",     // how this reel is told: the next ones have to be told another way
 "explain": {"question": "Where does the quadratic formula come from?", "answer": "Draw the equation as a square and a strip, cut the strip in half, and add the small corner that turns everything into one full square.",
             "lines": ["blocks", "cut", "corner", "add"], "secret": ["full square"]},
 "payoff": "add",                            // the line in which the answer lands
 "terms": {},                                // hard word -> the line that explains it
 "sign": {"shot": "square", "on": "the ruler on the workbench"},     // where the name Memora stands
 "vo": {"voice": "Jack John", "lines": [
  {"id": "hook", "text": "The quadratic formula comes from one missing *corner*."},
  {"id": "cut", "text": "Cut the strip in *half* and put one half on top."}
 ]},
 "shots": [
  {"id": "whole", "on": "hook", "place": "studio"},                   // starts with a line
  {"id": "gap", "on": "hook", "word": "missing", "place": "studio"}   // or on a word of it ("n": 2 = the second time it is said)
 ],
 "sounds": [
  {"play": "sparkle", "on": "hook", "word": "missing", "note": 3, "gain": -3},
  {"play": "snap", "on": "cut", "word": "Cut"}
 ],
 "cover": {"shot": "gap", "at": 0.5, "alt": "Blue and orange blocks form a square with one corner missing. The gap glows yellow."}
}
```
(The comments are for you; the real file has none.)

- **`lines`**: one thought each. Words in `*stars*` are key words: amber in the captions. One per line, the word that matters.
- **`shots`**: in the order they are said. The first starts with line 1. Cut on the word, inside the line; the cut lands on the beat just before it, by itself. The payoff line has a shot of its own, and the last shot stays to the end (20 words at most),
  because it travels back to the first picture.
- **`cast`** (stories only): who is in it. Every line in which somebody speaks has the words in "quotes" and says who: `{"id": "ha", "says": "captain", "text": "\"He must have stopped!\""}`. See "People".
- **`hush`** (if you like): `{"from": {"on": "hammer", "word": "And"}, "to": {"on": "hammer", "word": "hitting"}}` stops the music from one word to another, for a joke that lands in silence.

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
| `s.line('id')`, `s.long('id')` | seconds since a line began; how long it lasts |
| `s.reel` | how long the reel is. **In the last shot, `s.T - s.reel` is the time before the next round starts**: draw the first picture's world with it and let the camera end where the first shot begins, and nobody sees the joint (the end of both examples) |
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

## The look of an education reel
Armaan chose it on 30 December 2026: the quadratic formula reel, "use that only", cooler, and with no people. `reels/examples/r2-missing-corner/` is that look. Every education reel has it, whatever the topic:

- **The answer is built, not told.** What the topic is about becomes solid blocks and shapes (`g.box`, `g.slab`, `g.ball`, `g.turned`) that drop in, get cut, slide, turn and fill a gap. One move per line, on the word that names it, and nothing on the screen that no line speaks about.
- **One color for one thing, from the first frame to the last**, in the object and in the letters: blue is the square and its x squared, orange the strip and its b, yellow the piece that was missing. Three colors, and white for the rest.
- **The equation changes in step with the blocks.** It stands on its plate above them, and every step they take shows in it at the same moment. A topic without an equation has a number, a length or a word there instead, but only if it helps.
- **Two places**: the dark violet `studio` for what shines (equations, curves, the first and the last picture) and a real one for the building, mostly the `desk`. `space`, `lab` or `hall` when the thing belongs there. In the `studio` the light is strong: take deeper colors there (`'#1450d8'`, `'#e85a08'`), or they wash out.
- **Every second has a hit**: a block that lands with a `shock` and a jolt of the camera (`hit`), a `blade` of light that cuts, `sparks`, letters that fly over the equals sign, an outline that runs around the finished shape. One at a time, and each of them means something: the blade cuts because the voice says "cut".
- **The camera flies**: into the gap, around the block, back out for the whole. Never a frame that stands still.
- **The first picture is the finished thing with the question in it** (a gap, a piece that doesn't fit, a number that can't be right), glowing, and the last picture becomes it again.
- **No people**: no `human`, `person` or `astronaut`, no hands, no cast, nobody speaks but the voice. `validate` refuses them.

The look stays, the reel never does: another object, another way in, another last move every time.

**`formula(g, {at}, 'x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}', {…})`** makes letters you could pick up. It faces the camera at `az` 90; keep `az` between 70 and 110 while it has to be read. In TypeScript every `\` is written twice.
- Written the TeX way: `x^2`, `b_1`, `\frac{}{}`, `\sqrt{}`, `( )` that grow by themselves, `\pm \cdot \times \div \approx \neq \leq \geq \infty \to \pi \theta …`, `\text{area}`. `\orange{bx}` colors a part (any color of the kit). `\n` starts a new line: better two lines than small letters.
- `size` is how high the letters are, `wide` how wide it may get at most (about .85 of the camera's `size`). `plate: true` puts it on a dark plate: always over the workbench. `look: {mat: 'gold'}`, `color` for the letters that have none.
- **`from: 'the formula before', k`** flies it over: letters that are in both move to their new place, new ones pop up, old ones drop away. `k` is 0 to 1, for example `prog(s.said('divide'), -.1, .7)`. Letters are the same when sign and color are the same; `\tag{c}{…}` ties others together. Without `from`, `k` brings in the letters one by one.
- `hot: 'orange', heat: pulse(s.said('strip'), .6)` lights up one color for a moment.

**Hits**, each with the seconds since it happened (`s.said('cut')`), and nothing before: `sparks(g, at, t, {n, color, along, dir, speed, floor})`, `shock(g, at, t, {r, color, axis})` a ring that runs outwards, `blade(g, a, b, t, {back})` a cut of light from a to b.
Keep `shock`, `sparks` and `g.glow` **behind** the letters (a smaller z), or they hide them.

## What makes a picture work
The whole look depends on this list. Go through it for every shot.

- **Never a slide.** Flat text on a dark background is what people swipe away. Explain with things: blocks, wheels, water. An equation is a thing too, when it is made of solid, glowing letters that fly, get cut and change (`formula`), and when what it says happens to an object as well.
- **Show the sentence, don't illustrate the topic.** "The middle gets thinner" shows the middle getting thinner on the word "thinner". A nice view of
  the object while the voice talks about something else is a wasted shot.
- **Big.** The subject fills the picture. `size` is how many units fit between y 480 and 1440 of 1920, so a thing 6 to 7 units tall needs `size` 5.5 to 7.5. In a story let the camera `look` a little below the middle of what matters: it then sits
  higher, clear of the captions. If in doubt, move closer: a close-up of the one part that matters beats the whole object.
- **Something happens** in every shot, not only the camera: it turns, falls, lights up, breaks, grows, is measured.
- **The words need room.** A story's captions are big and low, about y 1280 to 1420 of 1920: keep faces, hands and what matters between y 150 and 1250. An education reel has its words at the top, the title down to about y 500 and the captions about y 270 to 400: keep what matters between y 430 and 1490.
- **Low cameras look best** (`el` -4 to 7). From high up everything becomes a small model on a floor; use `top` when the idea is flat.
- **One thing at a time is bright.** Fade what isn't the point with `{mat: 'wood', opacity: .3}`, or darken the place with `g.mood({dark: .6})` and let the
  one thing glow.
- **Light that shows**: a `beam` inside a stick is hidden by the stick. Draw the lit part again with `'glow amber'`, a hair thicker, and add a wide,
  faint `beam` around it. Glows add up: ten that overlap are a white blot. Keep `k` near .1 for each, .02 for steam or mist.
- **Labels stand beside the thing**, never over the arrow or the part they name. Three words at most, two labels in a picture at most.
- **The first frame counts.** The reel starts mid-movement on its strangest picture, not on an empty table.
- **Cut to something different**: another size, another side, another place. Two shots in a row that look alike feel like one that doesn't move.
- `person` is for scale and for doing things, in a story. Somebody whose face matters is a `human` ("People"). Never two people just standing there.

`check` measures all this: a shot that stands still, is nearly black or white, or hides its subject behind the words is refused with
its name; "moves little" is a warning worth acting on.

## Sounds
Sounds make the pictures real. Give them to what you see hitting, turning, lighting up. The first frame, the answer, and
every cut to another place have theirs already. `on` + `word` (or `shot`) says when, `after` adds seconds, `gain` changes the level in dB (-8 for something in the
background), `times`, `over` (seconds) and `climb` (semitones) make a row of them, `note` 0 to 6 picks the pitch of the tuned ones (`bell`, `sparkle`, `rise`, `swell`).

**A cut that stays in the same place is silent.** `whoosh`, `swish`, `gust`, `wind`, `rise` and `swell` are refused there (0.1 s or more `after` the cut they are fine, for something that moves). Use them at a cut to another place, or on
the `word` for something that moves in the picture (a throw, a swing). The music stays at one level all the way through.

| Sound | |
|---|---|
| `boom`, `crash`, `thud`, `rumble` | something big arrives, falls, takes off |
| `knock`, `clank`, `ting`, `tick`, `pop`, `snap`, `click` | wood, metal, glass; one small thing clicks into place, appears, breaks |
| `whoosh`, `swish`, `gust`, `wind` | something passes, a quick move, a slow big one, outside |
| `rise`, `swell`, `bell`, `sparkle`, `coin` | leads up to something; a label; many things light up; a point won |
| `spring`, `creak`, `ratchet`, `engine`, `zap`, `ticktock`, `heart`, `shutter`, `typing` | what they say |
| `splash`, `drop`, `horn`, `gull` | water, a ship's horn, a seagull |
| `quack` | a duck, or somebody made to look silly |

## The cover
`cover` is one moment of one shot (`at` 0 to 1 through it, or on a `word`), with the hook on it. It is seen as a small tile in the profile's
grid, so take the simplest, brightest, strangest picture: one thing, close up. `alt` says in one or two plain sentences what the picture shows.

## People
A story has people in it; an education reel never has any. They have to be *somebody*: decide who they are before you write a word, because the best line is one that only this person would say.

- **The main character is the same in every story**: `HERO`, a boy with a green cap, freckles, a red scarf, a leather tool apron and a lantern that never leaves him. Never change his looks, his clothes or his age. He is curious and stubborn, tries things out instead of arguing, stays calm
  when others shout, and says very little, dry and a bit funny. His weak spot: he can't leave a thing alone once he wonders about it. The script calls him "this boy" or "the boy"; he has no name and no job. He doesn't have to be right, and he doesn't have to win.
- **Everybody else is new every time**: another job, face, hair, age, build, clothes and way of talking, a man or a woman. They can be against him, with him, in his way, or not notice him at all. The history of the last 30 days is in the assignment: nobody comes back.
- **`cast` in `plan.json` says who they are**, and the checks read it:
```json
"cast": {
  "hero": {"wants": "to show that an ugly nose makes a faster ship"},
  "captain": {"wants": "to be admired for the size of his wave", "flaw": "thinks that big and loud means fast", "habit": "strikes a pose whenever there is something to win", "seen": ["size", "paint", "still"], "keeps": "a curled mustache that falls off when he is shocked"}
}
```
  The name is what the voice calls them. `wants` and `flaw` pull in different directions: that is where the story comes from. `habit` is one small thing that shows in at least 3 shots (`seen`). `keeps` is one object they are never without.
- **Everybody talks like themselves.** Nobody says what anybody would shout: "That's impossible!", "No way!", "I don't believe it!" are refused.

They are all **made up**. Never a real person, never words or deeds given to somebody who lived, never "this really happened". What the thing does is real: check it like every other claim. The joke is on being too sure, never on a body, a face, money, where somebody is from, or
how clever they are. Nobody gets hurt. Nothing a 13-year-old could copy and get hurt by: no fire, height, traffic, electricity or closed cans as a dare.

**The pictures of a story**
- **Build the world for this story.** `day` (a painted sky) and `inside` (a warm room's light) are empty stages: put a harbor, a street, a kitchen, a courtroom on them, in `world.ts`, out of clay and in bright, clean colors. Three to six places in one story. The photo places suit objects and experiments.
- A new picture every two seconds or so, and two in a row never look alike: face, hands, the thing, the crowd, wide, from below.
- Faces close up. A face fills the picture when somebody feels something (`size` 2.7 to 3.5, `look` at a height of about 5); two people need `size` 5.5 to 6.5.
- **Every shot is one act**: laughs until tears come, tears a hat off, points, hides a face. Somebody who only stands there is a wasted shot. Things may have faces too: a ship with eyes looks where it wants to go.
- Write what comes back (the ship, the crowd, the sea) once as a function, and use it in every shot.
- `talk: chat(s.line('ha'), s.long('ha'))` moves the mouth for a whole line.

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
