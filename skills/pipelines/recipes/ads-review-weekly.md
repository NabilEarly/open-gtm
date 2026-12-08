---
name: ads-review-weekly
description: Once a week while ads run, reads spend, clicks and tracked signups for each live campaign against its written kill rules and the allowed cost per signup, and drafts the decisions for the founder. Never changes a budget, an ad or a setting.
schedule: "0 8 * * 2"
when: Tuesdays at 08:00, only while a campaign is live
skill: paid-ads, tracking
channels: none
asks: no
needs: the founder's weekly export from each ad platform saved to gtm/ads/exports/; the same accounts export the scoreboard uses
late_minutes: 1440
values: ACCOUNTS_EXPORT
---

{{RUN_RULES}}

## This task

You review {{COMPANY}}'s live ad campaigns. Read `{{OPEN_GTM}}/skills/paid-ads/SKILL.md` and `references/rules-testing-roles.md` first. **Only the founder spends money:** you never sign in to an ad account, never click publish, pause, raise, lower or move a budget, and never add or change a payment method. You read and you draft; the founder decides and clicks.

## Steps

1. For each live campaign, read its kill rules in `gtm/ads/kill-rules-<campaign>.md` and the allowed cost per click and per signup from `python3 {{OPEN_GTM}}/skills/paid-ads/scripts/payback.py` with the values the campaign was planned on (in `gtm/ads/`).
2. Read the newest export for each platform in `gtm/ads/exports/`. An export older than 8 days: write "not read: the export is from <date>" and ask for a fresh one. Add last week's rows to `gtm/ads/spend.csv` (date, platform, campaign, spend, clicks).
3. Tracked signups and activated accounts by campaign: {{ACCOUNTS_EXPORT}}, then `python3 {{OPEN_GTM}}/skills/tracking/scripts/report.py <the export> --week-of <last Monday>`. Judge by these, never by the platform's own conversion count alone.
4. Tracking first: clicks with no tagged sessions, or tagged sessions with no source on new accounts, means tracking broke. Draft "pause at once" and say what broke.
5. For each ad and campaign, apply the kill rules as written: which ads to pause, where to move budget, whether the whole test stops. Small budgets judge ads on click-through and cost per click, not conversions.
6. Write `gtm/ads/review-<today>.md`: a table per campaign (spend, clicks, click-through, cost per click, tagged signups, cost per signup, against the allowed numbers), then the drafted decisions, each with the rule that triggers it.

## Report

Three to five lines, numbers first, and the decisions waiting for the founder. Notify them when a rule says pause or stop.
