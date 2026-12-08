# Adding a new page family

A checklist for any stack. Each step exists because skipping it broke something once.

1. **A data source the build can read** without secrets, with retries, that keeps the last good snapshot when a fetch fails. Core data must never come back empty in production; fail the build instead.
2. **Title and description builders:** at most 60 characters, unique, the answer in the title, no slugs or hashes; candidates from longest to shortest, brand dropped first.
3. **Enough of its own text** per page that it is worth visiting on its own; not a template that only swaps a name or a date.
4. **Structured data** that matches the visible page.
5. **The page, its route, and its place in the sitemap,** with `lastmod` = the later of the family's revision date and the page's own facts date.
6. **A page kind in `page-revisions.json`:** its URL prefix, a revision date, why, and the template files that decide what it says, so the revisions guard notices a template change.
7. **Rebuild on data change:** if pages are built from data that changes, rebuild when (and only when) what they say changes, by hashing that content.
8. **Teach the checker** anything specific to the family (`seo_check.py` covers the general rules).
9. **Internal links:** hubs, menus, the footer, `llms.txt`, and the guides that should point at it.
10. **Keep-forever coverage:** pages of this family that drop out of the data keep their live copy and date.
11. **Indexing:** the sitemap carries it; `indexnow.py` picks up the new URLs on its next run.
