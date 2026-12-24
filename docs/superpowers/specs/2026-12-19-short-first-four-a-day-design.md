# Short-first, four a day — design (approved by Armaan, 2026-12-19: "4 then. Let's use that.")

## Why
YouTube views and new subscribers fell sharply in the week everything got longer (Dec 11–17 against Dec 4–10): the learning
bot started 66–86 s long reels on Dec 12 and its short ones crept to 44–54 s; the outreach reels went from 20–45 s to
54–61 s with the Dec 15 rework. People also watched a clearly smaller share of each video than of the early 34–45 s reels.
(The figures were taken out on Dec 24: this repository is public.) Long reels on famous topics still did well (Koch snowflake, 75 s, best of the week), so they stay, rarely.
One noisy week on a small channel: a strong hint, not proof.

## Goals
- Short by default: learning reels 25–40 s, outreach reels 35–45 s (its two app-footage segments need about 15 s).
- Long only occasionally: learning bot only, one long reel every other day, on a series part or famous topic first.
- Four posts a day: both bots run every day, two posts each (was three each, on alternate days).
- About the same ElevenLabs spend as now: ≈64,000 characters a month at $0.08 per 1,000 through the API (≈$5).

## Non-goals
- No change to voices, the voice model, shapes, topics, look or the review/posting flow (Armaan still reviews and posts).
- No long outreach reels.

## Approaches considered
1. **Fixed counts in code (chosen).** `--n 2` in both bots; the learning bot's long slot falls on alternate dates;
   tighter length limits in the checks the scripts already pass. Simple, testable, no new state.
2. Long slot decided from history (long only if none in the last N days). More robust to skipped runs, but depends on
   every past row carrying its length; rows before Dec 12 don't. Not worth it for "occasional".
3. Leave counts alone and only shorten. Doesn't use the saved spend Armaan asked to put into more posts.

## Decisions (my calls, stated to Armaan)
- Learning bot: `history.py assign --n` default 2; one long post on dates whose ordinal is even, none on odd dates;
  `config.json` short = 25–40 s and 55–80 words (long unchanged: 60–125 s, 150–260 words). RUNBOOK/FORMAT updated.
- Outreach bot: `history.py assign --n` default 2 (feature rotation already takes the least recently sent first);
  `teach_rules.SECONDS` = (35, 45); the worked example trimmed to fit; KIT/runbook updated.
- Schedules: both routines daily at 22:30 UTC. They were created outside this tool, so Armaan changes the cron
  (`30 22 * * *`) in the app.

## Left to the builder
Exact wording in the docs; which example line to trim.
