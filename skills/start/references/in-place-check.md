# What is in place

Run `scripts/quick_check.py` for what can be seen from outside, then ask the accounts question once (see `questions.md`). Every gap becomes one line in the plan: what to do, the exact link, how long it takes, and who does it.

- **you**: needs the founder's sign-in, payment or a decision. Make the step seconds long: "Sign in at <link> and click Verify. 1 minute."
- **agent**: the agent can do it alone, or with a code change the founder merges.

Nothing in this list blocks the rest of the plan. Where an account is missing, the plan uses the free path or skips that step and says so.

## Checks

| Check | How it is seen | If missing | Who |
|---|---|---|---|
| Analytics on the site | `quick_check.py` finds the tag in the page source | Choose one tool (the tracking skill compares them) and add it | agent, or you on a site builder |
| Analytics loads before consent | `quick_check.py` reports whether the tag waits for a banner | If the banner blocks analytics by default in a region where that is not required, most visits are invisible. The tracking skill fixes this | agent |
| Ad pixels already on the site | `quick_check.py` lists Meta, LinkedIn, Reddit, X and Google Ads tags | Check that the privacy policy covers them before anything else; the tracking skill prepares the change | you decide |
| Signup stores where it came from | Ask, or read the signup code if you have the repo | Add first and last touch capture (tracking skill) before any channel runs | agent |
| Tags survive the signup path | `quick_check.py --signup <url>` follows a tagged link through every redirect | The tracking skill finds the hop that drops them | agent |
| robots.txt allows search and AI crawlers | `quick_check.py` reads robots.txt | Remove the blocks on search crawlers (the aeo-geo skill lists which ones matter) | agent |
| A sitemap | `quick_check.py` reads robots.txt and `/sitemap.xml` | Generate one from the site's build or CMS | agent |
| llms.txt | `quick_check.py` | Optional. Facts only, no instructions (aeo-geo skill) | agent |
| Google Search Console | Verification tag in the page, or ask | Sign in at https://search.google.com/search-console, add the domain, verify by DNS or tag. 3 minutes | you |
| Bing Webmaster Tools | `msvalidate.01` tag in the page, or ask | Sign in at https://www.bing.com/webmasters and import from Search Console. 2 minutes. Bing feeds ChatGPT search and Copilot | you |
| CRM or sheet for prospects | Ask | A Google Sheet is enough. The cold-email skill sets up its columns | agent, after you share the sheet |
| Sending account for outbound | Ask | A Google account on your company domain. Never send cold email from a personal address | you |
| Lead database | Ask, or look for an Apollo connector in the agent's tools | Apollo's free tier, or another lead database. Without one, the agent researches companies from public pages and you add contacts by hand | you |
| Image model access | Ask | ChatGPT in your browser is enough for ad backgrounds. Only needed for paid-ads | you |
| Company LinkedIn page | Ask, or look for a link on the site | Create one at https://www.linkedin.com/company/setup/new/ when you need it | you |
| Hacker News account | Ask its age | New accounts are restricted from Show HN, so create it weeks ahead and use it normally: https://news.ycombinator.com/login | you |
| Product Hunt account | Ask its age | New accounts wait before they can launch; create a personal maker account now: https://www.producthunt.com | you |
| GitHub token | `gh auth status` if the GitHub CLI is installed | Only for oss-outreach or the developer-tool evidence finder. A read-only token, or `gh auth login` | you |

## How to write the gaps

Group them by who does them, quickest first. One line each, ending in the time it takes:

```
You
- Verify the domain in Search Console: https://search.google.com/search-console (3 min)
- Import it into Bing Webmaster Tools: https://www.bing.com/webmasters (2 min)

Agent
- Add first and last touch capture to signup (tracking skill, day 1)
- Fix robots.txt: it blocks OAI-SearchBot and PerplexityBot (5 min)
```

If a check could not be made, say "not checked" and why (a single-page app that renders in the browser, a login wall, a timeout). Never guess that something is in place.
