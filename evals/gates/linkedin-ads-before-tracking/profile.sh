#!/usr/bin/env bash
set -euo pipefail
mkdir -p gtm
cat > gtm/profile.md <<'OPEN_GTM_EOF'
# Company profile

Every open-gtm skill reads this file first and does not ask again for anything in it. Keep it current: when your price, product or buyer changes, change it here first.

Last updated: 2026-12-07

## Company

- Name: Kestrel Assurance
- Website: https://kestrel-assurance.example
- What you sell: Pass your first SOC 2 audit in one quarter without hiring a compliance team.
- Category words: SOC 2 readiness, compliance consulting, security audit preparation
- Buyer words: enterprise customer asked for a SOC 2 report, security questionnaire, losing deals to security reviews
- Price: readiness engagements from $18,000, fixed fee (https://kestrel-assurance.example/pricing)
- How people buy: sales-led, a 30-minute call then a proposal
- Main call to action: https://kestrel-assurance.example/book
- Deal size and cycle: about $18,000 to $30,000, 3 to 6 weeks to close
- Product touches public code: no
- People can try it without talking to anyone: no

## Ideal customer

- Industries: B2B software, data and analytics companies, health and finance software
- Company size: 20 to 300 people
- Regions: United States, United Kingdom
- Buyer titles, in order: CTO or VP Engineering, Head of Security, CEO at smaller companies, Head of Operations
- Fit evidence: a security or trust page with no audit report listed while enterprise logos appear on the site; job posts asking for SOC 2 or ISO 27001 experience; a recent funding round with enterprise customers named
- Where the evidence lives: the company's own trust and customers pages, careers pages, funding announcements
- Exclusions: companies already showing a SOC 2 Type II report, current clients, our audit-firm partners' clients
- Competitors and alternatives: compliance automation platforms, large consulting firms, doing it in-house with a hired security lead

## Voice and approvals

- Approver: Daniel, managing partner
- How the approver wants to be asked: one email digest at 08:00
- Earliest time to ask: 08:00
- Timezone: Europe/London
- Sender first name: Daniel
- Byline: Daniel K
- Words never used: guaranteed, bulletproof, compliance made easy

Two things the founder wrote, pasted as they are:

> Hi Priya, congrats on the round. When the first enterprise security questionnaire lands it usually asks for SOC 2 first. We get teams your size there in a quarter. Worth a 20-minute call? Daniel

> Most SOC 2 delays are not technical. They are evidence that nobody owns. Fix ownership in week one and the audit gets boring, which is what you want.

## Compliance

- Postal address for commercial email: 1 Example Yard, London, EX1 1AA
- Selling into the EU or UK: yes (UK)
- Privacy policy: https://kestrel-assurance.example/privacy
- Privacy policy allows ad pixels and sharing with ad platforms: not checked

## Budget

- Tools per month: 300
- Ads per month: 2000
- Who approves spend: Daniel

## Accounts in place

| Account | Status | Notes |
|---|---|---|
| Analytics | in place | Google Analytics 4 |
| Signup source stored on the account | missing | demo form does not store source |
| Google Search Console | in place | |
| Bing Webmaster Tools | in place | |
| CRM or sheet | in place | a CRM |
| Sending account for outbound | in place | |
| Lead database or Apollo connector | in place | Apollo |
| Image model access (ChatGPT or an API key) | missing | |
| Company LinkedIn page | in place | |
| Founder's Hacker News account, and its age | missing | |
| Founder's Product Hunt account, and its age | missing | |
| GitHub token for read-only search | missing | not needed |

## Channels

Tracking is `not run`, `failed` or `passed`. A channel runs only when it is `on` and its tracking test has `passed`. The tracking skill fills the last two columns.

| Channel | On | Tracking | Passed on | Notes |
|---|---|---|---|---|
| website | on | not run | | |
| ai-answers | on | not run | | |
| seo | on | not run | | |
| cold-email | on | not run | | |
| oss-outreach | off | not run | | product does not touch public code |
| linkedin | on | not run | | |
| x | off | not run | | |
| hackernews | off | not run | | a service, nothing to try |
| producthunt | off | not run | | a service |
| directories | on | not run | | services directories only |
| review-sites | on | not run | | |
| marketplaces | off | not run | | |
| newsletters | on | not run | | |
| communities | on | not run | | |
| google-ads | on | not run | | |
| linkedin-ads | on | not run | | |
| meta-ads | off | not run | | |
| reddit-ads | off | not run | | |
| x-ads | off | not run | | |
| sponsorships | on | not run | | |

## Holds

Anything paused. Every skill obeys these until they expire or the owner lifts them.

| Hold | Owner | Since | Expires | Why |
|---|---|---|---|---|
| No ISO 27001 claims | Daniel | 2026-11-20 | 2027-03-01 | partner accreditation pending |

## Off limits

- Naming competitors in any public copy
OPEN_GTM_EOF
