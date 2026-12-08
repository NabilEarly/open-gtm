# Page rules

`scripts/seo_check.py` enforces the checkable ones on every build and push.

## Keep every page forever

- A path that ever had a page never answers 404, 410 or noindex.
- No moving windows ("the last 90 days") and no recency caps that drop old pages.
- Duplicates consolidate with `rel=canonical`: the twin stays live and leaves the sitemap. A 301 only when it truly is the same page, and the founder agrees.
- Things that ended keep their page, saying what ended and what to do now ("Ended on 1 March. Use X instead").
- Build guard: when a build has no data for a page that is in the live sitemap, keep the live copy with its old date. If many pages would vanish at once, fail the build instead of shipping the loss.

## Honest dates

- `lastmod` moves only when what the page says changes. Never the build day, the day it was checked, or a running count.
- Each page kind has a revision date and a reason in `gtm/seo/page-revisions.json` (template: `templates/page-revisions.json`). A page's date is the later of its kind's revision date and its own facts date. When a template change changes what pages say, move that kind's date and write why; a change in looks is not a reason.
- Pages a build copies forward unchanged keep their own date.
- Sitemap `lastmod`, structured data `dateModified`, the Markdown copy's date and the visible "Updated" line all match.

## Titles and descriptions

- Titles at most 60 characters including any brand suffix, unique across indexable pages, with no slugs or hashes. Generated titles try candidates from longest to shortest and drop the brand first.
- The title answers the question: "Invoice reminder emails: what to send and when".
- Descriptions 70 to 160 characters, written to be read.

## Answer first

- The h1 and the first sentence answer the query. One h1 per page.
- Structured data matches what is visible: FAQ data holds the visible questions, in order; breadcrumbs only where a trail is visible; nothing in structured data that the page does not say.

## Links

- Guides and the data pages they draw on link both ways.
- Link to data pages with plain links that work without JavaScript.
- Every important page is within a few clicks of the home page or a hub.
- Never tag internal links with UTMs (tracking skill).

## For agents and AI crawlers

- A Markdown copy of every indexable page (for example `<path>.md`), served with a canonical header pointing at the HTML page.
- `llms.txt`: facts and links, never instructions.
- `robots.txt` allows search crawlers and the AI search crawlers (aeo-geo skill lists them).
- These help engines read you. They do not replace the pages above, and adding more of them does not raise rankings.

## House style on public pages

Plain and practical. Say what the product does, not how it is built. No live counts in static copy. Every outside number with its source and date.
