# The weekly Search Console read

Once a week, read-only, in the founder's signed-in browser, in a tab of your own that you close at the end. Write one file: `gtm/seo/search-console/<date>.md` (template: `templates/search-console-report.md`).

## Never click

Validate fix, Start new validation, Request indexing, Removals, Submit a sitemap, settings, users, or anything else that changes state. Requesting indexing belongs to the guide pipeline; validations are restarted by the founder.

## Read

1. **Last week's file,** for the comparison.
2. **Page indexing:** the report's last update date, indexed and not indexed, and every "why pages aren't indexed" row with its count and validation status.
3. **Open validations:** their status and counts. For any that failed or still list pages, take up to 10 example URLs and check what each serves now (`curl -sI` for the status and redirect).
4. **Discovered, currently not indexed:** the count and up to 10 examples, grouped by page kind. This is the crawl-budget signal: a kind that keeps growing here is a kind Google does not value yet.
5. **Performance, last 7 days:** clicks, impressions, average click-through rate, average position; the top 10 pages by clicks and the top 10 queries by impressions; the previous 7 days if the comparison is available.
6. **Sitemaps:** each file's last read date, status and discovered pages. A sitemap file with fewer URLs than last week is a bug: list it first.

Every number has where it was read beside it. A number you could not read is written "not read" with the reason, never guessed.

## Write

- A one-paragraph headline: indexed now against last week, discovered-not-indexed against last week, where validations stand.
- A table: metric, last week, this week, change.
- Sections for validations, the discovered-not-indexed examples by kind, top pages and queries, sitemaps.
- **What I would look at:** at most three things seen in the numbers, such as a page kind Google keeps leaving out, a failed validation and what the page serves, a query with many impressions and few clicks. Say what you saw, not how to change the code.

A page ranking around position 10 with a 0.3 percent click-through rate is ranking but not being picked: its title is the first thing to rewrite, and the change is judged two weeks later, not the next day.
