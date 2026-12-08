<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="open-gtm: your first and only go-to-market hire" width="100%">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-121212?style=flat-square" alt="MIT license"></a>
  <a href="#the-nine-skills"><img src="https://img.shields.io/badge/skills-9-2b46ff?style=flat-square" alt="9 skills"></a>
  <a href="#install"><img src="https://img.shields.io/badge/works%20with-Claude%20Code%20%7C%20Codex%20%7C%20Cursor%20%7C%20Gemini%20CLI-121212?style=flat-square" alt="Works with Claude Code, Codex, Cursor and Gemini CLI"></a>
  <a href="AGENTS.md#running-the-scripts"><img src="https://img.shields.io/badge/scripts-python%203.9%2B%2C%20no%20dependencies-121212?style=flat-square" alt="Python 3.9+, no dependencies"></a>
  <a href="https://github.com/NabilEarly/open-gtm/actions/workflows/ci.yml"><img src="https://github.com/NabilEarly/open-gtm/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
</p>

# open-gtm

Your agent already writes the code. open-gtm gives it the rest of the job: finding the companies that have your problem today, proving it with a fact they can check, writing to them, getting you named when buyers ask ChatGPT, keeping your pages indexed, planning launches, and telling you which channel actually brought the signups.

It is nine open-source skills for Claude Code, Codex, Cursor, Gemini CLI or any agent that reads `AGENTS.md`. It is built for B2B companies of every kind: SaaS, services, infrastructure, vertical software, agencies and developer tools. Every skill reads your company's own profile, so the advice fits what you sell and how your buyers buy.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/how-it-works-dark.svg">
  <img src="assets/how-it-works-light.svg" alt="How it works: profile, research, draft, ship, track, learn, every day on a schedule" width="100%">
</picture>

## Contents

- [Install](#install)
- [Start in 30 minutes](#start-in-30-minutes)
- [The nine skills](#the-nine-skills)
- [What it costs to run](#what-it-costs-to-run)
- [What it never does on its own](#what-it-never-does-on-its-own)
- [Repo layout](#repo-layout)
- [FAQ](#faq)
- [Contributing](#contributing)

## Install

### Claude Code

```
/plugin marketplace add NabilEarly/open-gtm
/plugin install open-gtm@open-gtm
```

Then type `start`.

From your terminal instead:

```bash
claude plugin marketplace add NabilEarly/open-gtm
```

```bash
claude plugin install open-gtm@open-gtm
```

### Codex, Gemini CLI, Cursor and other agents

Clone the repo once and link the skills where your agent looks for them:

```bash
git clone https://github.com/NabilEarly/open-gtm.git ~/open-gtm
```

```bash
mkdir -p ~/.agents/skills && ln -s ~/open-gtm/skills/* ~/.agents/skills/
```

Codex and Gemini CLI read `~/.agents/skills`. Cursor reads `~/.cursor/skills`, so link the skills there as well. Any other agent: add one line to your project's `AGENTS.md` saying "Go-to-market skills live in ~/open-gtm; read ~/open-gtm/AGENTS.md first." (Skill folders checked on 7 December 2026.)

Install all nine skills together, because some call each other's scripts. The scripts need Python 3.9 or later and nothing else. Node is only needed to test the cold-email sending script (18 or later) and to build the dashboard (20.19 or later), and Chrome only to render ad images.

## Start in 30 minutes

Type `start` in your agent, or follow [START-HERE.md](START-HERE.md). In about 30 minutes you have:

1. **A company profile.** About five minutes of questions, asked once and prefilled from your website: what you sell and to whom, how people buy, what public signal proves a company has your problem today, where you sell, your voice, your budget. The answers become `gtm/profile.md`, which every other skill reads instead of asking again.
2. **A check of what is in place.** Analytics, signup attribution, sitemap and robots, Search Console and Bing, a CRM or sheet, a sending account, a lead database. Each gap becomes a one-line to-do with the exact link, marked for you or for the agent.
3. **Three baselines.** Your site's technical state, how five buyer questions are answered by an AI engine (and who gets recommended instead of you), and whether your signup links keep their tags.
4. **A first-week plan,** in the order that works:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/first-week-dark.svg">
  <img src="assets/first-week-light.svg" alt="The first week in order: tracking, AI answers and SEO, outbound, launches, then paid ads, with gates after tracking and before paid ads" width="100%">
</picture>

Nothing is sent and nothing is spent during setup. It works for a company with no code repository at all.

## The nine skills

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/skills-map-dark.svg">
  <img src="assets/skills-map-light.svg" alt="The nine skills: start, tracking, aeo-geo, seo, cold-email, oss-outreach, launches, paid-ads, pipelines" width="100%">
</picture>

### [start](skills/start/)

Answer a few questions once and the agent writes `gtm/profile.md`, the one file every other skill reads. It then checks what is already in place, takes three baselines and writes a first-week plan with your own steps broken into seconds-long chunks: sign in here, claim this. Skills that do not fit you are skipped.

### [tracking](skills/tracking/)

Most go-to-market efforts fail blind, not badly: analytics that load only after consent, links with no tags, redirects that drop them, signups that never store where they came from. This skill sets up one link scheme with a builder and a register, keeps tags alive through redirects and sign-in with Google or GitHub, saves first and last touch on the account at signup, and proves it with a click test. Every other channel waits until its test has passed.

### [aeo-geo](skills/aeo-geo/)

Twenty-odd questions your buyers ask AI, none of which name you, asked to ChatGPT, Claude, Gemini, Perplexity, Google AI and Copilot the right way for each engine, three times where it matters. Answers are scored three ways (named, cited, recommended). What AI gets wrong about you is traced to the page it learned it from, the skill works out why competitors win, and you get a ranked fix list. A small panel script reruns the questions every week through the engines' APIs under a spend cap.

### [seo](skills/seo/)

Pages built from what only you know (integrations, use cases, comparisons, calculators, your own data) that answer the long-tail questions buyers actually search, plus researched guides. Every page is kept forever, lastmod moves only when the content does, and a checker runs on every push so titles, canonicals, sitemaps and structured data never quietly break. New pages go to Google, Bing and Brave the day they ship.

### [cold-email](skills/cold-email/)

Every email opens with one real, dated fact about the prospect's own business, checked in public: a job post, a pricing change, a regulation that applies to them, a line in their code. No fact, no email. It finds the right people with Apollo or any lead database, drafts about 70 words in your voice, and sends from a Google Sheet with an Apps Script: one numbered digest each morning, sending inside a window under daily caps, follow-ups in the same thread, and replies read rather than keyword-matched.

### [oss-outreach](skills/oss-outreach/)

For products that touch public code. It finds active open-source projects whose shipped code a dated change will break (a runtime past end of life, a retiring API, a removed model), proves each use on a real line, and drafts one useful issue per project with the line, the date, the source and the fix. It opens issues first and pull requests rarely, contacts each project once, and stops everything if a maintainer objects.

### [launches](skills/launches/)

Show HN, Product Hunt, PeerPush, launch directories, review sites, integration marketplaces, LinkedIn, communities and newsletters, chosen by fit for a B2B buyer rather than by upvotes. The agent drafts every listing inside each platform's field limits and sequences launches so they never collide. It keeps a register so old facts never linger in directories, or in the AI answers that read them, and runs a night-before check of every link and signup path.

### [paid-ads](skills/paid-ads/)

Paid acquisition in the order that avoids wasting money. A readiness check comes first, then the math for the most you can pay per click, then the channel that fits your deal size. Creative is product-first: backgrounds from an image model, with every word, logo and screenshot set on top in code and rendered at every platform size. Small tests with kill rules written before launch, judged on tracked signups.

### [pipelines](skills/pipelines/)

Fifteen scheduled-task recipes that run the rest every day once each skill has run by hand: prospecting, evidence and drafts, the open-source queue, guides, the Search Console read, the AI answer panel and its monthly re-check, the weekly scoreboard, social drafts and publishing, tracking re-tests, listing checks, ads reviews and the launch-day watch. Each is filled from your profile into a prompt that stands on its own, for Claude Code scheduled tasks or for cron with any agent. A daily recipe rebuilds a go-to-market dashboard: how often AI answers recommend you, Search Console, signups by first-touch source and every buyer question, in one HTML file that opens offline. It also includes the patterns that keep unattended runs safe: numbered queues read with one shared grammar, sign-offs bound to a hash of the exact text, append-only ledgers, locks, and stop and restart.

## What it costs to run

| What | Cost | Used by |
|---|---|---|
| open-gtm | Free, MIT licensed | everything |
| Your agent | Your existing plan | everything |
| Analytics | A free tier is enough to start | tracking |
| Google Search Console, Bing Webmaster Tools | Free | seo, aeo-geo |
| Google Sheet, Apps Script and a Google mail account | Free with a Google account | cold-email |
| A lead database such as Apollo | Free tier or paid credits; each run has a credit budget you set | cold-email |
| AI engine APIs for the weekly panel | Pay per call; the script will not run without a spend cap | aeo-geo |
| A GitHub token | Free | oss-outreach |
| IndexNow, Brave's URL submission | Free | seo |
| Brave Search API for monthly rank checks | Optional; without a key the check is done by hand | aeo-geo |
| Launch platforms and directories | Free tiers by default; paid placements only if you choose them | launches |
| An image model for ad backgrounds | Optional: a ChatGPT plan, an image API paid per image, or none (backgrounds drawn in code) | paid-ads |
| Ads | Your budget, only after the readiness check passes | paid-ads |
| Scheduled runs | Part of your agent plan's usage; local tasks need the computer awake | pipelines |
| The dashboard | Free: built locally from your own files, nothing hosted | pipelines |

## What it never does on its own

- Send, post, publish or submit anything that was not approved by name.
- Spend money, buy a placement or raise a budget.
- Type a password, code or key, sign in for you, or solve a CAPTCHA.
- Post on your personal accounts.
- Add a tracking pixel or change your privacy policy.
- Invent a number, a quote or a customer.

## Repo layout

```
open-gtm/
├── .claude-plugin/     plugin and marketplace manifests
├── AGENTS.md           where the skills are, the shared rules, how to run the scripts
├── START-HERE.md       the 30-minute path for a founder with nothing set up
├── skills/
│   ├── start/          the profile, what is in place, baselines, first-week plan
│   ├── tracking/       link scheme, source capture, consent, conversions, the gate test
│   ├── aeo-geo/        the AI answers audit, page rules, the weekly panel
│   ├── seo/            territory, page rules, guide pipeline, site checker, IndexNow
│   ├── cold-email/     prospecting, evidence finder, email shape, the sending sheet
│   ├── oss-outreach/   targets, proof, issue templates, the outreach pipeline
│   ├── launches/       platform table, launch kits, listing register, checks
│   ├── paid-ads/       readiness, payback math, channel playbooks, ad renderer
│   └── pipelines/      scheduled-task recipes, approval patterns, publish tool, dashboard
├── evals/              plugin eval cases: each skill's trigger, unrelated requests, tracking gates
├── assets/             the images in this README, drawn in code
└── tools/              repo checks and the asset builder
```

Each skill holds a `SKILL.md` and, as it needs them, `references/` (checklists, platform specs, rules), `templates/` (prompts and copy shapes with placeholders), `scripts/` (small tools, each with tests) and `examples/` (finished work for made-up companies). The pipelines skill adds `recipes/`, one scheduled task each.

## FAQ

**Is this only for developer tools?**
No. It is for any B2B company. Developer tools show up as one example inside some skills, and oss-outreach only applies if your product touches public code. The profile's "fit evidence" tells each skill what proves a prospect has your problem, whether that is a job post, a regulation or a line of code.

**Do I need a code repository?**
No. The skills write into a `gtm/` folder wherever your agent runs. The site checks work on a live URL.

**Can I use one skill without the others?**
Yes, after `start`. Each skill reads the profile, and every channel checks that its tracking test passed first. That check is the one dependency worth keeping.

**Where does my data go?**
Into your own `gtm/` folder. Contacts, ledgers and answers go in `gtm/private/`, which is kept out of git. Keys stay in environment variables. Nothing is sent to open-gtm.

**Which agent works best?**
Any agent that can read files and run Python. Claude Code gets the one-command install and scheduled tasks; the others use the same skills through `AGENTS.md`.

## Contributing

Corrections and new checks are welcome, especially when a platform changes its rules. Read [CONTRIBUTING.md](CONTRIBUTING.md) first: examples use made-up companies, outside facts carry a source and a date, and `bash tools/test_all.sh` must pass.

## License

[MIT](LICENSE), by Nabil A.
