---
name: guides-daily
description: Three times a day, writes or refreshes one guide for the company's site, shaped to be the page search ranks and AI answers cite, checks it, and ships it or puts it up for review as the approver chose; then asks the engines to index it.
schedule: "30 8,12,16 * * *"
when: daily at 08:30, 12:30 and 16:30
skill: seo
channels: seo
asks: no
needs: the site's repository in the working folder with its build working; a browser signed in to Search Console by the approver; INDEXNOW_KEY set if the site uses IndexNow
late_minutes: 120
values: SITE_REPO, SHIP_MODE
---

{{RUN_RULES}}

## This task

You write or refresh ONE guide for {{WEBSITE}}. Read `{{OPEN_GTM}}/skills/seo/SKILL.md`, its `references/guide-pipeline.md` and `references/page-rules.md` in full and follow them; this prompt sets the order and the limits. The site's code is in {{SITE_REPO}}. The tracker is `gtm/seo/guides.md`.

Quality before count: one guide a reader does not need to click back from beats three thin ones. A run that finds no topic with evidence writes nothing and says so.

- **Touch only** the guide's own files, the hub and link lists the pipeline names, and the tracker. A file with someone else's uncommitted edits is not touched: mark the guide `blocked` with the reason and stop.
- **Never invent** experience, customers, numbers, prices, quotes or command output. Every command shown was run today; every price and limit is read today on its owner's page, dated and linked.
- **Public copy says what the product does, not how it is built.**
- **Shipping: {{SHIP_MODE}}.** `direct` means the approver said guides may ship without review: commit only the guide's paths on the main branch and push, never amending, rebasing or forcing, and only when the branch has no other unpushed commits. `review` means push the guide to its own branch `guide/<slug>`, open a pull request if the repository uses them, and list it for the approver; it ships when they merge it.

## Steps

1. **Unfinished first.** A tracker row marked `blocked`, `committed` or `waiting` is finished this run (retry the check, the push, the live check and indexing); nothing new is written.
2. **Pick** by the pipeline's order: an urgent refresh (a fact or date in a guide that is no longer true), then a topic with evidence (Search Console pages at positions 5 to 15 with real impressions, buyer questions from `gtm/aeo/` that no answer covers, queries with impressions and no clicks, the backlog), never a topic an existing guide already targets. The morning slot favours how-to and troubleshooting, midday comparisons and best-of pages, afternoon refreshes and features.
3. **Read the competition** for the chosen query in your own tab: the top results and the pages AI answers cite. The guide must cover what they cover that is true and add one thing none has.
4. **Write** it to the page rules: the answer first, question-shaped headings each answered in their first sentence, a same-criteria table on comparison pages, the company's place stated honestly and early, an FAQ that stands alone.
5. **Check** with the site's own build, then `python3 {{OPEN_GTM}}/skills/seo/scripts/seo_check.py dist --dir <the build folder> --site {{WEBSITE}}`. Read the built page once as a stranger and once as an assistant would. A check that fails because of someone else's change: mark `blocked` and stop.
6. **Ship** as {{SHIP_MODE}} says. For `direct`, wait up to 15 minutes for the page to answer 200 with its h1, and for its sitemap entry.
7. **Index** a shipped page: `python3 {{OPEN_GTM}}/skills/seo/scripts/indexnow.py --site {{WEBSITE}}`, Brave's submit page (a real click), and Search Console's "Request indexing" (stop for the day at its quota). Record each result.
8. **Tracker:** the guide's row (date, slot, kind, query, title, URL, status, indexing results, what it adds that the others lacked), new backlog candidates with where their demand was seen, and any list page that leaves the company out, for the approver. Never contact anyone about it.

## Report

Three to five lines: the title and URL (or the branch), the query, the status, the indexing results, and anything that needs the approver.
