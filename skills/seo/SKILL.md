---
name: seo
description: SEO for a B2B company. Picks long-tail territory it can own, builds pages from its own data and expertise (integrations, use cases, comparisons, templates, data pages) plus researched guides, keeps every page forever with honest lastmod dates, checks titles, canonicals, sitemaps, dates and structured data on every push, gets new pages indexed through Search Console, IndexNow and Brave, and reads Search Console weekly. Use when someone asks about SEO, organic traffic, a guide, a comparison page, titles, sitemaps, indexing or Search Console. Not for an AI answers audit (use aeo-geo).
---

# seo

Pages that answer specific questions buyers search, built from what only you know, kept true and indexed, with checks that run without anyone remembering to run them.

Read `gtm/profile.md` first (run the start skill if there is none). This skill writes to `gtm/seo/` and, with the founder's yes, to the site's code on a branch.

## Rules that apply here

- Keep every page forever. Never delete, noindex or 404 a page that existed; consolidate with canonical.
- Dates are honest: `lastmod` moves only when what a page says changes.
- Every fact in a page is checked that day, every command is run for real, and every outside number carries its source and date.
- In Search Console, read only: never validate, remove, submit or change settings from a scheduled run.
- Code changes go on a branch for the founder unless they have said the guide pipeline may ship guides on its own.

## Scripts

All in `scripts/`, Python 3.9+, standard library only.

| Script | Does |
|---|---|
| `seo_check.py dist` | checks a built site: titles (present, 60 characters, unique), one h1, descriptions, canonical on indexable pages, sitemap and pages agreeing both ways, `lastmod` present, not in the future, not before its kind's revision, matching the visible date and `dateModified`, not stuck on the build date, structured data that parses, FAQ data that matches the page, `llms.txt` links that resolve |
| `seo_check.py live` | the same checks against a live sitemap |
| `indexnow.py` | sends new, changed and removed sitemap URLs to IndexNow, once each |
| `revisions_guard.py` | warns when a page template changes without its kind's revision date moving |

## 1. Choose territory

Follow `references/territory.md`: the page families you can own, ranked by demand from Search Console, the aeo-geo audit and the weekly panel. Write the choice and its evidence to `gtm/seo/plan.md`.

## 2. Set the rules in the site

Apply `references/page-rules.md`. Create `gtm/seo/page-revisions.json` from `templates/page-revisions.json`, one entry per page kind. Run the checker on the current site to see where you start:

```bash
python3 <this skill>/scripts/seo_check.py live --sitemap https://<site>/sitemap.xml --revisions gtm/seo/page-revisions.json
```

Fix what it finds, worst first.

## 3. Make the checks automatic

Install the pre-push hook and the daily live check from `references/automation.md`. This step is not optional: a check that runs by hand stops running.

## 4. Build pages

- **A new page family:** the checklist in `references/new-page-family.md`.
- **Guides:** the pipeline in `references/guide-pipeline.md`, one guide per run, with a tracker at `gtm/seo/guides.md`. Unfinished work first, then urgent refreshes, then new topics with evidence.

Every link a page places on another site, and every link in posts about it, comes from the tracking skill's `utm.py`. Links between your own pages are never tagged.

## 5. Get pages indexed

- Google: the sitemap in Search Console; "Request indexing" for a handful of new pages a day.
- Bing and the other IndexNow engines: `indexnow.py` daily (the key file must be live at `/<key>.txt`; the key lives in `INDEXNOW_KEY`).
- Brave, which Claude's search draws on: search.brave.com/submit-url for new key pages.

## 6. Read Search Console weekly

Follow `references/search-console-weekly.md`: read-only, one report against last week, at most three things to look at.

## Done when

- `seo_check.py` runs on every push and daily against the live site, and both are clean or every remaining error is in the plan.
- `page-revisions.json` exists, and the revisions guard runs in the hook.
- The guide tracker exists, with a backlog of topics that have evidence.
- New pages are sent to Google, Bing and Brave the day they ship.
