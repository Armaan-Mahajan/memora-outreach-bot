-- PROPOSED, NOT APPLIED. Armaan runs this in the Supabase SQL editor (memora-outreach, dtyiuknezuzqohdxicbg) once he
-- approves it; the routine never applies schema changes (REELS-RUNBOOK.md "Hard limits").
--
-- Stores what each approved reel was published with, per platform (reels go to Instagram and YouTube Shorts):
--   {"instagram": {"cover_title": "...", "caption": "...", "hashtags": ["#...", ..., "#memora"]},
--    "youtube":   {"title": "... #shorts #studytok", "description": "...", "hashtags": ["#...", "#...", "#memora"],
--                  "tags": ["...", ..., "memora"]}}
-- The existing caption / hashtags columns keep the Instagram caption and hashtags, so history.py is unaffected.
-- plan/reel_sql.py writes this column only if it exists, so runs work before and after this is applied.

alter table public.outreach_reels
  add column if not exists platforms jsonb
  check (platforms is null or jsonb_typeof(platforms) = 'object');
