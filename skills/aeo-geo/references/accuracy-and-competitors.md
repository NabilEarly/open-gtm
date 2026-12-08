# What AI gets wrong, and why competitors win

## The branded accuracy check

Collect the branded questions (b01 to b05) the same way as the rest, plus every claim about you inside discovery answers. Then, claim by claim:

1. Compare it with `gtm/aeo/facts.md`, the canonical facts file (`page-rules.md`). Price, plan names, limits, capabilities, integrations, who it is for, what the company is.
2. Flag answers that describe a different company with a similar name, and add that company to `not_confused_with` in `brand.json`.
3. For each wrong claim, record the claim, the truth with the page that proves it, and the URL the answer cited for it.
4. Trace it. A wrong claim with a cited source is fixable: that page is where the engine learned it. Without a cited source, search for the wrong value in quotes; the usual places are an old directory listing, an unclaimed review profile, a competitor's comparison page, a stale cached copy of your own old pages, and old social bios.
5. Fix it where it lives: claim and correct the profile, email the site with the correction, update your own old page and request a recrawl. Never correct it only on your own site.

Save it to `gtm/aeo/runs/<run>/accuracy.md`. Then add each corrected old value to the Retired table in `facts.md`, so `facts_drift.py` keeps checking that it does not come back.

Directories and review sites freeze the facts you gave them on the day you listed, and AI answers repeat those facts for months. That is why static listings should carry no live numbers or dates, and why every listing is in the launches skill's register.

## Why competitors win

Five checks. Each produces rows for the fix list.

### 1. The pages answers cite

From `results.json`, list the domains cited most across discovery answers, and sort the cited pages by kind: your pages, competitors' own pages, "best of" lists and reviews, comparisons, forums and community threads, video, docs and code hosting, news.

### 2. Their page against yours

For each question you lost to a competitor, open the competitor page the answer cited and your closest page. If you have none, that is the finding. Compare:

- Does the first paragraph answer the question?
- Is it specific to this buyer (size, stack, use case), or generic?
- Are prices, limits and capabilities written as text?
- Is there a comparison table with a row for every capability that matters, including yours?
- Does it say who it is not for, and where an alternative is better?
- Is it dated, and is the date honest?
- Is it a page about exactly this question, or a home page trying to cover everything?

Write one line per question: "PaidLater wins q03 because its 'invoicing for agencies' page answers in the first line and lists prices; we only have a general home page."

### 3. What ranks for the same questions

For the most commercial questions, check what ranks in Google, Bing and Brave for the question text (`indexes-and-crawlers.md`). Pages that rank in an engine's index and also appear in its answers are the highest-value places to be.

### 4. Lists, threads and videos that leave you out

Open the most-cited third-party pages, then search for more: `best <category>`, `<competitor> alternatives`, `<competitor> vs`, the category on community and video sites. List every page that names two or more competitors and not you, with its author or publisher and whether there is a way to request an update. That is the outreach list for the fixes.

### 5. Your profiles on the sites answers lean on

Review sites, code hosting, company databases, the professional network, open knowledge bases and, for developer products, the package registry. Some block automated reading: use a search tool's excerpt or ask the founder to paste the description. Put the one-line descriptions side by side. Different categories or audiences across profiles make models blend you with someone else or describe you vaguely. Output a table: site, what it says today, what is wrong or missing, the fix, and whether it is in the listing register.
