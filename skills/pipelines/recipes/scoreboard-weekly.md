---
name: scoreboard-weekly
description: Every Monday, reads signups and activation by source, the AI answer panel, search, outreach, launches and ad spend for the week just ended, and writes one scoreboard with at most three changes for the coming week. Read-only.
schedule: "0 7 * * 1"
when: Mondays at 07:00
skill: tracking, aeo-geo, seo
channels: none
asks: no
needs: a way to export last week's new accounts with their first-touch source (a read-only database query or an analytics export); a browser signed in to Search Console and Bing Webmaster Tools by the approver
late_minutes: 1440
values: ACCOUNTS_EXPORT
---

{{RUN_RULES}}

## This task

You write {{COMPANY}}'s weekly scoreboard for the week that just ended, Monday to Sunday. **Read-only everywhere:** you never write to production, post, send, publish, open or close anything. You write exactly one file, `gtm/scoreboard/<today>.md`, and you never change a task, a cap or a playbook.

## Steps

1. **Signups by source.** Get last week's accounts this way: {{ACCOUNTS_EXPORT}}. Save the export to `gtm/private/scoreboard/accounts-<today>.csv` and run `python3 {{OPEN_GTM}}/skills/tracking/scripts/report.py gtm/private/scoreboard/accounts-<today>.csv --week-of <last Monday>`. Read `{{OPEN_GTM}}/skills/tracking/references/reporting.md` for what each column means. A source of "(none)" growing is a tracking bug: say so first.
2. **AI answers.** `python3 {{OPEN_GTM}}/skills/aeo-geo/scripts/panel.py report --week <last Monday>` if the panel runs: per engine, answers that recommend the company, cite its site, or name it; buying questions apart; share of voice; the products recommended instead. Compare with last week. Never call a pulled source a citation.
3. **Search.** The newest `gtm/seo/search-console/<date>.md` (if it is more than 8 days old, say so); in your own tab, Bing Webmaster Tools' AI performance page for the last 7 days' citations, if the site uses it; the URL count of every sitemap file against last week's scoreboard.
4. **Channels.** Cold email from `gtm/cold-email/tracker.md` (sent, replies, positive replies per 100, opt-outs, bounces); open-source outreach from `python3 {{OPEN_GTM}}/skills/oss-outreach/scripts/oss_pipeline.py status` and the state of last week's threads; social from the Numbers table in `gtm/social/notes.md`; launches from `gtm/launches/` (for each launch last week, which number moved in the days after it); ads from `gtm/ads/spend.csv` (spend, clicks, tagged signups, cost per signup against the allowed cost from `payback.py`).
5. **Write** `gtm/scoreboard/<today>.md`: one paragraph with the three numbers that matter most and what changed; a table of every number with its source and the date read; and "What I would change this week", at most three changes drawn from the numbers. A number you could not read is written "not read: <why>".

## Report

Send the file to the approver with one line: "Week of <Monday>: <the headline number>". Then stop.
