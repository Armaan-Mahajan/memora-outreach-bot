# Weekly look at popular videos: topics that already work for others

Proposed December 23, 2026 as a monthly study with a trial first. On December 24 Armaan approved it and asked for it in
every weekly run of the improvement bot. I first built it so that Armaan did the searching and pasted the results. That
wasn't the request: "that whole look at other viral videos and copy their topics" is the bot's job. Rebuilt the same day.
Armaan ran its SQL on December 25 and decided the rest: the bot adds its topics by itself, and they become the next ones made,
in place of whatever was due. The first automatic look comes with the run of December 27.

## Why

Our channel is too small for its own view counts to say much about topics. Other people's short maths and science videos
reach millions. What those are about is the evidence we don't have.

## How it works

The steps are in memora-improvement-bot, `RUNBOOK.md` stage 10; `research.py` there does the checking and the writing.

1. **The bot looks.** Three database calls ask YouTube for the most viewed short videos of the last 30 days on 15 searches
   ("math explained", "physics simulation", "why does ice", …), 15 videos each. It gets title, channel, views, length and
   the start of the description. Armaan does nothing for this.
2. **It chooses up to 5 topics**, about 3 for the learning bot and 2 for the outreach bot, working down from the most
   viewed. Each comes with links to the videos it's from, one of them with at least 100,000 views. If a bot already has the
   topic on its list, it moves that one to the front.
3. **It checks them.** The script refuses topics we've covered, ones already next in line and ones Armaan has taken out
   before, points out look-alikes, and refuses another channel's name, title or view count in our own text. Left out: filmed
   experiments, faces, news, exam prep, and anything our fact-check couldn't confirm.
4. **It adds them** to the bots' `topics.json`, marked with the day, without asking. The report ends with the numbered list
   and links to the videos; if Armaan answers with a number, that topic is taken out and not suggested again.
5. **They're the next topics made.** Marked topics take every reel and post until each has been used once, the newest first,
   in place of whatever was due: the turn between maths and physics, a series part, the long post. The no-repeat rules still
   hold, and Armaan still approves every post in chat. The learning bot makes its usual reel, carousel and image of them,
   always short. In the outreach bot they go to the reels, never a carousel.

Only the topic and the kind of question are borrowed. Titles, scripts and pictures are always ours. The topic's entry says
how the popular videos tell it, so that ours tells it another way.

**Does it work?** Once Shorts on such topics have a full week of numbers, the weekly report sets them beside the bot's
others from the same weeks: percentage viewed and views, as YouTube gives them. With so few posts that's a hint, not proof.
Looking costs nothing, so it goes on until Armaan says stop.

## What YouTube's rules allow

All of this goes through our own YouTube access, the one our uploads run on, so the rules matter. They're in the
[Developer Policies](https://developers.google.com/youtube/terms/developer-policies) (III.E) and the
[guide to them](https://developers.google.com/youtube/terms/developer-policies-guide).

- **Allowed:** listing the most viewed videos, sorted by views. The guide gives that as an acceptable example.
- **Not allowed:** a score of our own made from their numbers, adding up numbers from different owners' channels, and keeping
  other people's titles, names or view counts for more than 30 days.
- **Not mentioned:** using such a list to pick topics. We read that as fine. It's a reading, not a promise from YouTube.

So the bot shows YouTube's list and calculates nothing from it. The titles, names and views appear in the report in chat and
nowhere else; `topics.json` and the log hold our own words.

The December 23 version said looking through our access wasn't allowed at all. That was too strict: only the score is barred.

## Approaches

| | How it works | Why (not) |
|---|---|---|
| **A. YouTube's own most viewed list (chosen)** | The weekly bot asks for it through our access | Automatic, free, inside the rules as we read them. It shows what's popular, not what's popular for a channel's size |
| B. Studio's Research page, pasted into chat | Armaan runs two searches a week and pastes the results | Has YouTube's own outlier score, but leaves the work to Armaan. Built first, now removed |
| C. vidIQ's connector for Claude | The weekly bot looks it up there | A new account, [150 free credits a month, 5 per lookup](https://support.vidiq.com/en/articles/13928456-features-credits-by-plan), and a connector that can also [edit videos and publish posts](https://support.vidiq.com/en/articles/15082430-vidiq-mcp) |
| D. A score of our own, with permission | Views divided by what the channel usually gets | YouTube allows such scores only after we accept [extra terms](https://developers.google.com/youtube/terms/derived-metrics-policy) through [its form](https://support.google.com/youtube/contact/yt_api_form) |

## The weekly bot's own score

It scored each of our own Shorts by mixing percentage viewed with likes, comments, shares and new subscribers per view.
The rules name exactly that: no "score that factors in likes, total views, or any other API Data". I missed it when I
built the bot. Fixed on December 24, before it had moved any weight:

- It ranks our Shorts by one number, YouTube's own percentage viewed, as given. Likes, shares and views are shown next to
  it and not calculated with. Comparing groups of our own posts stays. Posts over 45 seconds are listed but not compared,
  because a longer video is watched to a smaller share.
- The rules are broadly worded. This removes what they name outright. A score of our own would need approach D.

## What it won't tell us

- Why people keep watching. It finds topics that get picked up. Where our own Shorts lose viewers stays the weekly bot's job.
- Whether a topic will work for us. Many of these videos come from channels with a big head start, which is why the
  comparison above exists.
- What our own balance would have been. With five topics a week, about one video in six comes from this list, and in the days
  after a Sunday run it can be all of them.
- What the videos show. The bot reads titles and descriptions; it doesn't watch them.
- Anything about Instagram.

## What it took

In memora-improvement-bot: `supabase/youtube_popular.sql` (a new read-only function; Armaan runs it once), `research.py`,
its settings and tests, and the runbook's stage 10. In both bots: a small change to the planner so these topics go first. In
the weekly bot's scheduled prompt: one line that lets it save `topics.json` in both bots.
The search uses 15 of the 100 searches a day YouTube gives us, apart from the allowance for uploads. No new account, no new
scheduled task, no ElevenLabs credits.
