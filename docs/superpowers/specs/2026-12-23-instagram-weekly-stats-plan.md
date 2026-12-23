# Instagram stats for the weekly report: plan

Status: **applied by Armaan on 2026-12-23**. Checked the same day: followers, all 17 posts, links and likes match a direct
read from Instagram. Meta's block (below) was cleared first. Still to do, optional: the insights token (step 3).

## What it adds
`public.instagram_weekly_stats()` (`reels/supabase/instagram_weekly_stats.sql`), the counterpart of
`youtube_weekly_stats()`. One read-only call returns JSON:

| Part | Contents |
|---|---|
| `account` | `followers` and `posts`, now |
| `posts` | every post on the profile from the last 14 days: `week` (this/last), `bot` (null = posted by hand), `kind`, `title`, `permalink`, `published_at`, `likes`; plus `insights` once the token allows it |
| `removed_from_profile` | our posts that are no longer on the profile |
| `insights_available`, `insights_not_read` | whether the token can read insights; posts skipped when time ran out |

A part Instagram refuses holds `{"error": "..."}` and the rest still comes back.

- **Reuses** `private.ig_access_token`, `ig_user_id` and `ig_get` (45 s per call). **Adds** `private.ig_try_get`, which
  returns an error instead of raising it.
- **Grants:** `service_role` only; not `anon` or `authenticated`. The token is never returned.
- **Follower change:** the function stores nothing, so the report compares with the number in its own last post. The first
  run has no comparison. Meta's own follower-change metrics need 100+ followers.
- **Comments** are off on purpose and are not reported.

## What each token can read
| | Token now (`instagram_basic`) | Needs `instagram_manage_insights` |
|---|---|---|
| Followers, number of posts | yes | |
| Likes per post | yes, unless like counts are hidden | |
| Views, reach, saves, shares, total interactions | | yes |
| Average watch time (reels) | | yes |

This is from Meta's documentation; none of it has been tried on @get_memora. Insights can lag up to 48 hours.

## Order of work
1. **Clear Meta's block.** On 2026-12-23 at 10:16 UTC Meta refused two posts with `400 API access blocked`. The cause isn't
   known and the message isn't in the Instagram docs we read. The function would probably be refused too.
2. **Armaan approves and applies** `instagram_weekly_stats.sql` in the SQL editor. That gives followers and likes.
3. **Later, optional: insights.** In the Meta app dashboard, app Memora Publisher:
   1. Open the Instagram API setup with Unified Login and edit the configuration (or make a copy of it).
   2. Add `instagram_manage_insights`. Keep `instagram_basic`, `instagram_content_publish`, `instagram_manage_comments` and
      the others already there, or posting breaks.
   3. Generate a new system-user token with @get_memora assigned, and replace the Vault secret `ig_access_token` with it.
      Never paste the token in a chat.

   The exact screens weren't confirmed. Meta says App Review is for accounts whose owner has no role on the app, so it
   shouldn't be needed for our own account; that's a reading, not a confirmed fact. The function notices the new permission
   by itself: no second SQL change. Don't do this while the block is on.
4. **Update the weekly report's prompt** to call the function, only after step 2 works.

## Test once the block is lifted
1. Run `select public.instagram_weekly_stats();` once.
2. `account.followers` matches the Instagram app; `insights_available` is `false` on today's token.
3. The Dec 22 posts are listed with the right bot, kind and link, and three like counts match the app.
4. Deleted posts are not in `posts`; none of the JSON contains the token.
5. As `anon`, the call is refused (`permission denied`).
6. After the new token: `insights_available` is `true`, one reel's views and reach match the app (allow 48 hours), and a
   normal post still publishes with comments off.
