# Weekly topic search: which subjects take off on small channels

Proposed December 23, 2026 as a monthly study with a trial first. Armaan approved it on December 24 and asked for it in
every weekly run of the improvement bot instead. Built that day; the first request comes with the run of December 27.

## Why

Our channel is too small for its own view counts to say much about topics. Other small math and physics channels have
Shorts that take off. Which subjects those are is the evidence we don't have.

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
| **A. Studio's Research page, pasted into chat (chosen)** | Armaan runs the week's two searches and pastes the results; the bot does the comparing | Free, about five minutes a week | Done by hand |
| B. vidIQ's connector for Claude | The weekly bot looks it up by itself | Free plan: [150 credits a month, 5 per lookup](https://support.vidiq.com/en/articles/13928456-features-credits-by-plan), so 30 lookups | A new account. The connector can also [edit videos and publish posts](https://support.vidiq.com/en/articles/15082430-vidiq-mcp); that would have to be switched off |
| C. Our YouTube access, with permission | As first planned | Free | YouTube allows such scores only after we accept [extra terms](https://developers.google.com/youtube/terms/derived-metrics-policy) through [its form](https://support.google.com/youtube/contact/yt_api_form) |

A is the pick because it uses YouTube's own number and needs no new account.

Why Claude doesn't click through the Research page itself: YouTube's
[terms](https://www.youtube.com/static?template=terms) bar "automated means (such as robots, botnets or scrapers)"
without written permission. The same line could be read to cover `/publish-shorts`, which works on our own videos with
Armaan there. Collecting other channels' data would stretch it further.

## How it works

The steps are in memora-improvement-bot, `RUNBOOK.md` ("After the report"). `research.py` there does the counting and
the writing.

1. The weekly report ends with one search for each bot, a different one each week. The first two are "math explained
   visually" and "chemistry explained".
2. For each, Armaan sets the filters to Shorts, uploaded in the last 3 months, under 100,000 subscribers, outlier score 5x
   or more (or the closest choices the page has), then selects all, copies and pastes into that chat. Then the same search
   without the outlier filter: the ordinary Shorts to compare with. Screenshots work too. Skipping a week changes nothing.
3. The bot gives every Short a subject. The script checks each one against the pasted text and counts. A subject counts
   only if it took off on at least three channels and is at least twice as common among the Shorts that took off as among
   the others. It takes at least 15 Shorts in each list.
4. The bot sends up to 5 topics (about 3 learning, 2 outreach), each with the count behind it. The script refuses ones
   we've covered, already picked or passed over, and points out look-alikes; the bot reads both lists for the rest. Left
   out: filmed experiments, faces, news, and anything our fact-check couldn't confirm.
5. Armaan answers with numbers. Only those go into the bots' `topics.json`, marked with the day.
6. Each bot uses a marked topic first, at most one a day, inside its usual rules (no repeats, approval in chat). The
   learning bot makes its usual reel, carousel and image of it. In the outreach bot it goes to a reel, never a carousel.

Only the subject and the kind of question are borrowed. Scripts, pictures and titles are always ours, and the topic's
entry names the Shorts to stay away from.

**It has to earn its place.** Once a bot has 8 Shorts on picked topics with a full week of numbers, the weekly report
shows them next to its other Shorts from the same weeks: percentage viewed and views, as YouTube gives them. If they
aren't ahead on either, the bot stops asking for that bot's search. With so few posts that's a hint, not proof.

**If our Studio doesn't have the page** (Insights → Research; not confirmed yet), Armaan says so and the bot stops asking.

Two things differ from the December 23 version: it's weekly with smaller asks, and "how to study for exams" is gone,
because outreach reels only teach math, physics and chemistry.

## The weekly bot broke the same rule

It scored each of our own Shorts by mixing percentage viewed with likes, comments, shares and new subscribers per view.
The rules name exactly that: no "score that factors in likes, total views, or any other API Data". I missed it when I
built the bot. Fixed on December 24, before it had moved any weight:

- It ranks our Shorts by one number, YouTube's own percentage viewed, as given. Likes, shares and views are shown next to
  it and not calculated with. Comparing groups of our own posts stays. Posts over 45 seconds are listed but not compared,
  because a longer video is watched to a smaller share.
- The rules are broadly worded. This removes what they name outright. A score of our own would need approach C.

## What it won't tell us

- Why people keep watching. It finds subjects that get picked up. Where our own Shorts lose viewers stays the weekly
  bot's job.
- Whether a topic will work for us. A channel with 50,000 subscribers has a head start, which is why the check above exists.
- How YouTube works out the outlier score. It only says it compares with the channel's average.
- Anything about Instagram.

## What it took

`research.py`, its settings and tests, and the runbook's new section in memora-improvement-bot; a small change to each
bot's planner so picked topics go first. No SQL, no new scheduled task, no new account, no ElevenLabs credits.
