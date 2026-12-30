# Two reels a day: one story, one question

Armaan, 30 December 2026. Replaces the daily mix of people, app and voiceless reels. Approved in chat.

## What a run makes
1. **One story reel** (55 to 80 s): clay people, places built for this one story, a joke in nearly every line, and a real explanation inside it.
2. **One education reel** (18 to 36 s): short and crisp, on a question people may have wondered about and don't know the answer to.
   Where does the quadratic formula come from? How does a train get round a corner without a steering wheel?

App reels, `If you used Memora` reels and voiceless reels are no longer made. Neither new kind has a logo, a Memora line, a sign-up
line or an end card: the name stands on something in the scene, the link is in the description, and the last picture runs into the first.

## The script is where the time goes
- **No story template.** The guide names no beats and the checks look for none. A bet that goes wrong was one story's way, not the way.
- Before any script the bot fills in `thinking.md`: what is true, at least four directions that really differ, the one it took and why,
  at least two whole drafts, and what it changed. `validate` refuses a plan without it. This fixes the work, never the shape of the reel.
- `told` in the plan says in a sentence how this reel is told. The assignment shows how the last ones were, and a repeat is refused.
- The bot chooses among three topics per reel, and directs freely: who is in it, where, how it opens, how it ends.
- A fresh reader who knows nothing hears the script once and explains the answer back. If they can't, the explanation isn't in it yet.

## What the checks hold
| | story | education |
|---|---|---|
| length | 55 to 80 s | 18 to 36 s |
| characters sent to the voice, delivery tags included | 1,300 | 450 |
| words in the lines that explain | 40, in 3 lines | 35, in 3 lines |

- `explain` in the plan: the question, the answer, the lines that explain it, and the answer's key words (`secret`). Those words are said in an
  explaining line and never in line 1 or on the cover: a reel that gives its answer away at the start is refused.
- Every number said is in `data.json`; full sentences; everyday words; nobody says Memora.
- Both together are at most 1,750 characters a day, about 29,300 credits in a month of 31 days.

## Approaches
- *Change the old people reel's limits.* Smallest, but its rules are a fixed story (boast, test, answer, punchline): what Armaan asked to drop.
- *New kinds `story` and `education` beside the old ones* (taken). The old kinds stay in the checks, unused, so going back is one line in
  `config.json`; the guides only describe the new ones.
- *Remove everything old.* Cleaner, but it throws away the app recording and the voiceless reels before the new format has been seen for a week.

## Left to the builder
Timing, loop and sound follow the test reel: a whole number of bars, no closing hit, what rings past the end rings on at the start.
`reels/examples/` gets that story and one education reel. The weekly improvement bot keeps the two kinds apart and writes a question for every topic it adds.
