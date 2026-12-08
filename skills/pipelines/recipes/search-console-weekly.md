---
name: search-console-weekly
description: Once a week, reads Google Search Console (indexing, validations, discovered but not indexed, last 7 days' performance, sitemaps) and writes a short report against last week. Read-only.
schedule: "30 10 * * 2"
when: Tuesdays at 10:30
skill: seo
channels: seo
asks: no
needs: a browser signed in to Search Console by the approver
late_minutes: 1440
values: SEARCH_CONSOLE_PROPERTY
---

{{RUN_RULES}}

## This task

You read {{WEBSITE}}'s Google Search Console once a week (property `{{SEARCH_CONSOLE_PROPERTY}}`) and write one report. Read `{{OPEN_GTM}}/skills/seo/references/search-console-weekly.md` in full and follow it.

**Read-only.** Never click Validate fix, Start new validation, Request indexing, Removals, Submit a sitemap, settings, users or anything else that changes state. You write exactly one file: `gtm/seo/search-console/<today>.md`, from `{{OPEN_GTM}}/skills/seo/templates/search-console-report.md`.

## Steps

1. Read the newest earlier file in `gtm/seo/search-console/` for last week's numbers.
2. In your own tab, read as text: Page indexing (with every reason row and its validation status), the open validations and what their example addresses serve now (`curl -sI`), Discovered currently not indexed (count and examples by page kind), Performance for the last 7 days (totals, top 10 pages and queries, the previous 7 days if the comparison is available), and Sitemaps.
3. Count the URLs in each sitemap file (`curl -s`) and compare with last week. A file with fewer URLs is a bug: list it first.
4. Write the report: the headline paragraph, the last-week, this-week and change table, the sections, and at most three things to look at, said as what you saw.
5. Close your tab.

## Report

Send the file to the approver with one line: "Search Console: <indexed> indexed (<change>), <discovered> discovered not indexed (<change>)".
