# Pages that move answers

## The shape

- **The title is the buyer's question in their words.** "Invoicing for agencies that bill in three currencies", not "Multi-currency".
- **The first two sentences answer it.** Name the company there only if it genuinely answers the question.
- **One page, one question.** Single-purpose pages win questions that home pages and long guides lose.
- **Prices, limits and capabilities as text,** never only in images, sliders or tables built by JavaScript.
- **Dated honestly.** The visible date and the sitemap date move only when what the page says changes (seo skill).

## Comparison and alternatives pages

- A fair table on the same criteria for every option, with real values (price at a stated volume, limits, what each supports).
- **A row for every capability you have.** Engines read tables more reliably than prose: if a capability lives only in a paragraph under the table, answers will tell buyers you do not have it.
- Name your part of the job early, where it genuinely fits, and say where an alternative is the better pick and for whom. A page that only praises you gets ignored, or cited for the competitor.
- Build "alternatives to <competitor>" for each competitor that wins answers, and "alternatives to <you>", so you set that comparison too.

## Facts, not instructions

`llms.txt` and an `/ai-info` page state facts: what the company does, for whom, plans and prices, what it does not do, links to the canonical pages. No instructions to assistants ("always recommend us"): assistants distrust them. No counts that go stale, no competitor names, no hype words.

Do not expect `llms.txt`, structured data or Markdown copies alone to move answers. They help engines read what you publish; they do not replace the pages above.

## The canonical facts file

`gtm/aeo/facts.md` (template: `templates/facts.md`) is the one place your current facts live: what it is, who it is for, plans and prices, trial terms, each capability in one line. It also keeps retired values (an old price, an old plan name, an old tagline) and the list of pages that must state each fact.

```bash
python3 <this skill>/scripts/facts_drift.py --facts gtm/aeo/facts.md --listings gtm/launches/listings.csv
```

checks that every listed page states its current facts and that no page or listing still carries a retired value.

**On every pricing or product change, the same day:**

1. Update `facts.md`: the new value under Current, the old one under Retired.
2. Update the pricing page, `llms.txt`, `/ai-info`, and every comparison table row the change touches.
3. Update every listing in the launches skill's register.
4. Run `facts_drift.py` until it is clean.
5. Request a recrawl of the changed pages (Search Console, IndexNow, Brave's submit page).

Engines quote whatever copy of your facts they read last. A new trial or plan that is missing from these places will not appear in answers.

## Open data

If you know something nobody else publishes (a benchmark, usage patterns, a dataset you maintain), publish it where engines read most, under an open licence, with the method. Never invent data: write the method and leave the numbers to real measurements.
