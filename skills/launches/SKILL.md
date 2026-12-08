---
name: launches
description: Plans and prepares B2B launches with the founder posting where a platform requires a person. Show HN, Product Hunt, PeerPush and other launch platforms, directories, review sites, integration marketplaces, LinkedIn, communities, newsletters and launch weeks. Chooses by fit for a B2B buyer, sequences them, drafts listings inside each platform's field limits, keeps a register so listings stay true, runs night-before and launch-day checks, and reads the result at 30 days. Use when someone is planning a launch, a Product Hunt or Show HN post, directory or marketplace listings, or a launch week.
---

# launches

The agent drafts, checks and schedules; the founder claims, pays, posts and talks. Every launch has tagged links and a 30-day read.

Read `gtm/profile.md` first (run the start skill if there is none). This skill writes to `gtm/launches/`.

## Rules that apply here

- **Never on the founder's personal accounts.** The founder posts Show HN, Product Hunt maker comments, LinkedIn and community posts. The agent prepares facts, drafts where the platform allows it, and screenshots.
- **Never drafts Hacker News text.** Hacker News asks that posts and comments not be AI-generated or AI-edited; the agent gathers facts only.
- **Never asks for upvotes,** never buys placement or engagement, never uses badge-for-link swaps.
- **The founder pays and claims.** The agent never enters payment details or signs in.
- **Gate:** before scheduling any channel, `python3 <path to open-gtm>/skills/tracking/scripts/gate.py check <channel>` must pass. A blocked channel keeps its date in the plan but nothing is scheduled.
- **Static copy carries no live numbers or dates,** and every listing copies its text from `gtm/aeo/facts.md`.

## Scripts

| Script | Does |
|---|---|
| `scripts/check_fields.py` | checks a draft against a platform's field limits (`templates/platform-limits.json`, dated) and warns on live numbers or dates in static fields |
| `scripts/listings.py` | the listing register: stale checks, pending listings, live numbers, retired values from facts.md |

## 1. Choose

Read `references/platforms.md` and choose by fit, using the profile: can people try it without talking to anyone (Show HN, Product Hunt), are there real customers (review sites), is there a real integration (marketplaces), is it a developer product (developer directories). Free tiers first; read live pricing before recommending anything paid. Write each skip with its reason.

## 2. Plan and sequence

Write `gtm/launches/plan.md` from `templates/launch-plan.md` and `gtm/launches/calendar.md` from `templates/calendar.md`, following `references/sequencing-and-checks.md`: never Hacker News and Product Hunt on the same day, directories spread over the following weeks, founder steps in seconds-long chunks after the profile's earliest time, a deploy freeze, a fallback date. Mark each channel's tracking gate.

A finished example for a made-up self-serve company is in `examples/ledgerloop/`.

## 3. Prepare the assets

- The facts file and its pitch lengths (60, 75, 260, 500, 700 characters).
- Tagged links per channel from the tracking skill's `utm.py`.
- Screenshots of the real product with made-up data; a 60 to 120 second product-first video where the channel favours it.
- Per platform: `references/show-hn.md` (facts and likely questions for the founder), `references/product-hunt.md` (the draft, checked with `check_fields.py --platform producthunt`), `references/marketplaces-and-review-sites.md`, `references/linkedin-communities-newsletters.md`.

## 4. Register every listing

Add each listing to `gtm/launches/listings.csv` the day it is drafted (`references/keeping-listings-true.md`), with its login owner. Run `listings.py check` weekly and after every pricing or product change.

## 5. The night before and the day

`templates/night-before-checklist.md` the evening before; move to the fallback date if anything fails. `templates/launch-day-watch.md` hourly on the day.

## 6. After

The launch log entry the same day (`templates/launch-log.md`), and the 30-day read: activated and paying accounts by source from the tracking skill's weekly report, never upvotes.

## Done when

- The plan, calendar, drafts and register exist, every draft passes `check_fields.py`, and every channel shows its gate.
- The night-before checklist passed, or the launch moved to its fallback date.
- The launch log has the day-one entry and a date for the 30-day read.
