# Writing the fixes

## Ranking them

Start with the biggest "why you lost" label. Rank 5 to 15 actions by how many buyer questions each could move, weighting the questions closest to buying. Tie every action to a row of evidence. Good actions are specific:

- "Get onto reviews.example/best-invoicing, cited in 6 answers, which names Invoicely Pro and PaidLater but not you."
- "Fix the price on old-directory.example; ChatGPT quotes its old $29 plan in 3 answers."
- "Allow OAI-SearchBot on /pricing; robots.txt blocks it."
- "Build 'Ledgerloop vs PaidLater'; PaidLater's comparison page is cited in 4 answers and you have none."

Never write vague actions such as "create quality content" or "build authority".

## Drafting

Ask the founder which to draft (default: the top 3). One file each in `gtm/aeo/fixes/`, named after the action, starting with: the action, the evidence it comes from, the questions it should move, and where it goes. Page types and their rules are in `page-rules.md`.

Every link a fix puts anywhere comes from the tracking skill's `utm.py`, so you can see later whether it brought anyone.

## Emails and posts: drafts only

- **Correction request** to a site with a wrong fact: what is wrong, the correct fact, the page that proves it, one line on why it matters to their readers. Under 100 words.
- **List request** to the author of a "best of" page that names competitors: why you fit their criteria, one fact that sets you apart, a link. Under 100 words. At most one a week, never paid, never the same site twice. Most are ignored or ask for payment; say so.
- **A reply in a thread answers cite:** only where the product genuinely answers the question, written as a useful answer, with the affiliation stated plainly. These go on the founder's own accounts, posted by the founder.
- **Profile text:** the exact description to paste into each profile, matching `facts.md` word for word.

Nothing is sent or posted without the founder approving the named items.

## Review checklist for every draft

- Every fact is true and matches `facts.md` or the live site.
- No invented numbers, customers, quotes or results.
- The first two sentences answer the question.
- Competitors are described fairly, with a source for every claim about them.
- Prices and limits are text.
- One question or one comparison per page.

## Shipping

If the site's code is in the working folder and the founder says yes, make the edits on a new branch and show the diff. Never merge, deploy, publish or send yourself. Record each shipped fix with its date in `gtm/aeo/fixes/shipped.md`, so the quarterly re-run can compare before and after.

## Measuring business impact

Visibility without signups is a chart, not a channel. The tracking skill covers it: the AI assistant channel group, `ai-assistant` in self-reported answers, and AI referrals by source. Record the 30-day baseline before fixes ship.
