# Start here

You have a product and no go-to-market set up. This gets you from nothing to a plan your agent can run, in about 30 minutes. You need your website's address and about ten minutes of your own attention; the agent does the rest.

## 1. Install (2 minutes)

In Claude Code:

```
/plugin marketplace add NabilEarly/open-gtm
/plugin install open-gtm@open-gtm
```

Using Codex, Cursor, Gemini CLI or another agent? See [Install](README.md#install).

Open your agent in your company's repository if you have one, or in any empty folder if you do not. Everything it writes goes into a `gtm/` folder there.

## 2. Type `start`

The agent reads your website first, then asks about ten short questions, one at a time, each with its own guess already filled in so you mostly confirm:

1. Your website
2. What you sell, and to whom, in your buyers' words
3. Your price, and how people start: sign up, trial, demo or sales call
4. **What public signal proves a company has your problem right now.** This is the question that matters most. It is what makes outreach specific instead of generic. Examples: a job post for the role you replace, a regulation dated for their region, a line in their public code, a trust page with no audit report yet.
5. Which companies and which job titles, in order
6. Where you sell
7. Who approves what goes out, and when you want to be asked
8. Two short things you wrote yourself, so drafts sound like you
9. Your monthly budget for tools and for ads (zero is fine)
10. Anything off limits

Want to go faster? Paste everything you know about your company in one message and say "fill in the rest". The agent marks every guess so you can correct it later.

## 3. What you get

- **`gtm/profile.md`.** Your company profile. Every other skill reads it, so you are never asked twice.
- **What is in place.** Analytics and whether it waits for a consent banner, ad pixels, Search Console and Bing, crawler blocks in robots.txt, your sitemap, and whether tagged links survive your signup path. Each gap is one line with its link and the minutes it takes.
- **Three baselines.** Your site's worst technical problem, who AI recommends when your buyers ask (instead of you), and whether your links keep their tags.
- **`gtm/plan.md`.** Your first week, in order, with all of your own steps in one list at the top.

## 4. Your part this week

Usually 15 to 20 minutes in total, all in one list: verifying your domain in Search Console and Bing, creating a Product Hunt or Hacker News account early if you plan to launch there, connecting a lead database if you have one. Everything else is the agent's.

## 5. Then, in this order

| Day | Skill | Why this order |
|---|---|---|
| 1 | tracking | Nothing else can be judged until every signup records where it came from |
| 2 to 3 | aeo-geo and seo | They compound, cost nothing, and fix the pages every other channel points to |
| 4 | cold-email (and oss-outreach if your product touches public code) | Outreach that opens with a fact about the prospect's business |
| 5 | launches | After tracking, and after your site answers the questions launch visitors ask |
| Later | paid-ads | Only after the readiness check passes |
| Once each skill has run by hand | pipelines | Puts the daily work on a schedule |

Just ask your agent for the next step ("set up tracking", "how do we show up in ChatGPT", "plan our Product Hunt launch") and it loads the right skill.
