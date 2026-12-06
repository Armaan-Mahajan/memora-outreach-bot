-- PROPOSED (not applied). For Armaan to run in the Supabase SQL editor (memora-outreach, dtyiuknezuzqohdxicbg); the
-- routine never applies schema changes. Kept here as the record once applied.
--
-- For memora-improvement-bot (weekly), which lines a reel's YouTube audience-retention curve up with what was on screen:
--   timeline  {"seconds": 24.6,
--              "lines":  [{"at": 0.4, "dur": 2.1, "text": "...", "tags": ["deadpan"]}, ...],
--              "scenes": [{"id": "open", "kind": "footage", "from": 0, "to": 3.2}, ...]}
--             when each voice line was said and each segment played (seconds from the start of the reel)
-- plan/reel_sql.py sent writes it only once it exists, so runs work the same before and after this is applied.
-- (The shape is already recorded, as the "[shape] " prefix of format_summary.)

alter table public.outreach_reels
  add column if not exists timeline jsonb
  check (timeline is null or jsonb_typeof(timeline) = 'object');
