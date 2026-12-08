# Product Hunt

Read 2026-12-07 from producthunt.com/launch and the help center. Check the live form before submitting.

## How launches work now

- Launching is free. Launches go live at 12:01 AM Pacific and can be scheduled up to about 30 days ahead.
- The Product Hunt team chooses which launches are featured; only featured launches compete for the day's ranking.
- No hunter is needed. Post from a personal maker account: company accounts cannot post, vote or comment, and a new account waits about a week before it can launch. The founder creates the account now.
- Not featured: waitlists, directories, templates and services. A relaunch needs about two months and a substantially different product.
- The founder may not be awake at 12:01 AM Pacific, so schedule the launch the day before and have the maker comment ready.

## Fields

`templates/platform-limits.json` holds them, and `scripts/check_fields.py` checks a draft:

| Field | Limit |
|---|---|
| Name | 40 characters |
| Tagline | 60 characters |
| Description | 260 characters (the launch guide says 500, the help article 260; 260 satisfies both) |
| Topics | up to 3 |
| Thumbnail | square, 240 by 240, under 2 MB; a GIF's first frame must work as a still |
| Gallery | at least 2 images; 1270 by 760 is the common size in third-party guides |
| Maker comment | the founder's own words: why they built it, what it does, what it does not do yet, what feedback they want |

Taglines and descriptions carry no counts, dates or prices: the listing freezes them.

## What to expect for B2B

Credibility and a one-day spike, rarely pipeline. Judge it by activated and paying accounts at 30 days, never by upvotes. Never ask for upvotes, never buy them, never use engagement services; share the link with your users and say you launched.

## The day

- The maker comment goes live with the launch.
- The founder answers comments through the day; the agent lists them with facts to check.
- Fix reported bugs the same day.
- Real screenshots of the product only, never a customer's data.

Tracking: `producthunt / referral`, and capture the `ref=producthunt` parameter Product Hunt adds.
