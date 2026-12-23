# Monthly niche research: which topics take off on small channels

Proposed Dec 23 2026. Nothing here is built; it waits for Armaan's yes.

## Why

Our channel is too small for its own view counts to say much about topics: 26 subscribers, and a typical learning Short
went from about 1,170 views (Dec 3–8) to about 80 (Dec 15–19). Other small math and physics channels have Shorts that
take off. Which topics those are is the evidence we don't have.

## What changed since I first suggested it

The idea was to read other channels' numbers through our own YouTube access and divide each Short's views by what its
channel usually gets. Checking the rules first turned up two things:

1. **YouTube doesn't allow that.** An app "must not … access or use API Data to create new or derived data or metrics",
   and may only combine numbers within one owner's channels
   ([Developer Policies](https://developers.google.com/youtube/terms/developer-policies), III.E.2 and III.E.4). Breaking
   the rules "may result in API quota reduction or termination of your API access"
   ([derived metrics page](https://developers.google.com/youtube/terms/derived-metrics-policy)), and our uploads run on
   that access.
2. **YouTube now shows that number itself.** Since November 13, Studio on a computer has a Research page with an outlier
   score: how many times more views a video got than its channel usually gets. It filters by Shorts, upload date,
   subscribers and channel age ([YouTube Help](https://support.google.com/youtube/answer/17232321),
   [launch report](https://ppc.land/youtube-studios-numbers-learn-to-talk-as-analytics-becomes-insights/)).

## Approaches

| | How it works | Cost | Catch |
|---|---|---|---|
| **A. Studio's Research page, pasted into chat (recommended)** | Armaan runs four searches and pastes the results; Claude does the comparing | Free, about ten minutes a month | Done by hand |
| B. vidIQ's connector for Claude | The weekly bot looks it up by itself | Free plan: [150 credits a month, 5 per lookup](https://support.vidiq.com/en/articles/13928456-features-credits-by-plan), so 30 lookups | A new account. The connector can also [edit videos and publish posts](https://support.vidiq.com/en/articles/15082430-vidiq-mcp); that would have to be switched off |
| C. Our YouTube access, with permission | As first planned | Free | YouTube has to [audit the project](https://support.google.com/youtube/contact/yt_api_form) and agree first |

A is the pick because it uses YouTube's own number, needs no new account, and lets us find out whether the list is any
good before building anything.

Why Claude doesn't click through the Research page itself: YouTube's
[terms](https://www.youtube.com/static?template=terms) bar "automated means (such as robots, botnets or scrapers)"
without written permission. The same line could be read to cover `/publish-shorts`, which works on our own videos with
Armaan there. Collecting other channels' data would stretch it further.

## How it works

**Round 1 is a trial, in the chat where this was planned.** It also shows whether our Studio has the page yet
(Insights → Research).

1. Four searches: "math explained visually" and "physics animation explained" for the learning bot, "chemistry explained"
   and "how to study for exams" for outreach reels.
2. For each, Armaan sets the filters to Shorts, uploaded in the last 3 months, under 100,000 subscribers, outlier score 5x
   or more (or the closest choices the page has), then selects all, copies and pastes. Then the same search without the
   outlier filter: the ordinary Shorts to compare with. If the text won't copy, a screenshot works.
3. Claude compares the two lists. A topic or a kind of title counts only if Shorts from at least three different channels
   took off with it and it's clearly rarer among the ordinary ones.
4. Claude sends up to 10 topics (about 6 learning, 4 outreach), each with the Shorts behind it and whether we've already
   covered it. Left out: filmed experiments, faces, news, and anything our fact-check couldn't confirm.
5. Armaan answers with numbers. Those topics go into the bots' lists, marked with the month.
6. Each bot uses a marked topic first, at most one a day, inside its usual rules (subject balance, no repeats, approval in
   chat).

Only the topic and the kind of question are borrowed. Scripts, pictures and titles are always ours.

**Monthly, only if round 1 gives a list worth using.** The weekly bot asks for the paste in its own chat on the first
Sunday of the month and does steps 3 to 5 there. No new scheduled task.

**It has to earn its place.** After two rounds, with at least 8 research Shorts that have a full week of numbers, the weekly
report shows them next to our other Shorts from the same weeks: percentage viewed and views, as YouTube gives them. If they
aren't ahead on either, the bot stops asking. With so few posts that's a hint, not proof.

## The weekly bot breaks the same rule today

The weekly bot scores each of our own Shorts by mixing percentage viewed (70%) with likes, comments, shares and new
subscribers per view (30%). The rules name exactly that: no "score that factors in likes, total views, or any other API
Data". I missed it when I built the bot.

- **The change:** it ranks our Shorts by one number, YouTube's own percentage viewed, as given. Likes, shares and views are
  shown next to it and not calculated with. Comparing groups of our own posts stays.
- **Nothing to undo:** no weight has moved yet; both bots' files are still at 1.
- **When:** before Sunday's run (December 27).
- The rules are broadly worded. This removes what they name outright. Our own scores, if we ever want them back, need
  YouTube's permission (approach C).

## What it won't tell us

- Why people keep watching. It finds topics and titles that get picked up. Our Shorts lose viewers mainly between about 5
  and 12 seconds, and that stays the weekly bot's job.
- Whether a topic will work for us. A channel with 50,000 subscribers has a head start, which is why the check above exists.
- How YouTube works out the outlier score. It only says it compares with the channel's average.
- Anything about Instagram.

## What gets built after a yes

1. The weekly bot's scoring change, with its tests, README and runbook, before December 27.
2. After Armaan picks topics from round 1: the topics themselves, and a small change in each bot so marked topics go first,
   with tests.
3. If round 1 was worth it: the monthly step in the weekly bot's runbook, which today forbids it to touch topics. It would
   be allowed to add only the ones Armaan named.

No SQL, no new scheduled task, no new account, no ElevenLabs credits.
