-- PROPOSED (2026-12-13), run by Armaan, not by the bot: teach reels record reel_type 'course' (the app generating a course),
-- next to 'quiz' and 'flashcards'. The retired types stay allowed so the existing rows keep validating.
-- Until this runs, `reel_sql.py sent` for a course reel fails the outreach_reels_reel_type_check constraint.
alter table public.outreach_reels drop constraint outreach_reels_reel_type_check;
alter table public.outreach_reels add constraint outreach_reels_reel_type_check
  check (reel_type = any (array['course', 'quiz', 'flashcards', 'agent', 'autopilot', 'overview', 'adaptive']));
