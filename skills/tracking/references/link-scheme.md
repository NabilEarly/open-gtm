# The link scheme

One closed vocabulary, kept in `gtm/tracking/scheme.json`, used by every link the agent makes. `scripts/utm.py` refuses anything outside it and writes every link it builds to `gtm/links.csv`.

## Parameters

| Parameter | Use | Rule |
|---|---|---|
| `utm_source` | who sent the click: `linkedin`, `x`, `hackernews`, `producthunt`, a newsletter's slug | always set |
| `utm_medium` | the kind of channel | always set, from the allowed list below |
| `utm_campaign` | the push | always set, `<yyyymm>-<motion>-<topic>`: `202612-launch-v2`, `202612-cold-agencies` |
| `utm_content` | the creative or the place: `post-1`, `img-a`, `step-1`, `bio`, `footer` | optional |
| `utm_term` | paid keyword or audience: `kw-invoicing-agency`, `aud-ops-managers` | paid only |
| `utm_id` | the ad platform's campaign id, when the platform fills it in | optional |

Values are lowercase ASCII letters, digits and single hyphens, under 60 characters. Analytics tools treat `LinkedIn` and `linkedin` as two sources, and Google Analytics 4 values are case sensitive (Google, "URL builders", support.google.com/analytics/answer/10917952, read 2026-12-07).

## Allowed mediums

Use only mediums that Google Analytics 4's default channel rules recognize, or the visit lands in "Unassigned" (Google, "Default channel group", support.google.com/analytics/answer/9756891, read 2026-12-07):

| Medium | Lands in |
|---|---|
| `email` | Email |
| `social` | Organic Social |
| `paid_social` | Paid Social (the paid regex is `^(.*cp.*\|ppc\|retargeting\|paid.*)$`) |
| `cpc` | Paid Search when the source is a search engine |
| `display` | Display |
| `referral` | Referral |
| `affiliate` | Affiliates |
| `audio` | Audio (exactly this word) |
| `paid_newsletter`, `paid_podcast` | Paid Other |
| `ai-assistant` | AI Assistant (exactly this word) |
| `sms` | SMS |

Made-up mediums such as `newsletter`, `podcast`, `community` or `paid` with no suffix land in Unassigned or the wrong group. Any medium containing "video" lands in Organic Video unless it is paid.

## Per-channel defaults

`templates/scheme.json` holds these. A source in angle brackets is a slug you pass with `--source`.

| Channel | Source | Medium | Content | Notes |
|---|---|---|---|---|
| Your own email | `newsletter` or the list name | `email` | the link's place | |
| Cold email | `outbound` | `email` | `step-1`, `step-2` | expect security scanners to click links: clicks overstate |
| Open-source issues | `github` | `referral` | `issue` | |
| LinkedIn posts | `linkedin` | `social` | `post-<slug>` | link in the first comment by default |
| X posts | `x` | `social` | `post-<slug>` | |
| Reddit posts | `reddit` | `social` | `r-<subreddit>` | |
| Communities | `<community>` | `social` | `post-<slug>` | |
| Hacker News | none | none | none | post the clean URL; tracked by the referrer `news.ycombinator.com` |
| Product Hunt | `producthunt` | `referral` | `listing` | Product Hunt also appends `?ref=producthunt`: capture `ref` too |
| Directories | `<directory>` | `referral` | `listing` | one link per listing |
| Review sites | `<site>` | `referral` | `profile` | |
| Integration marketplaces | `<marketplace>` | `referral` | `listing` | |
| Sponsored newsletters | `<newsletter>` | `paid_newsletter` | `<slot>` | also give it a `/go/<newsletter>` link |
| Podcasts | `<podcast>` | `paid_podcast` | `<episode>` | a vanity URL or promo code is a floor, not the total |
| Affiliates | `<partner>` | `affiliate` | `<placement>` | plus your own `ref` parameter |
| Links you place in AI tool output, agent directories, connector listings | `<client>` | `ai-assistant` in answers, `referral` in listings | `<surface>` | |
| Your own bios, README, docs | `<site>` | `referral` | `bio`, `readme` | |
| Google Ads | `google` | `cpc` | `<ad>` | auto-tagging adds `gclid`; keep UTMs for content and term |
| LinkedIn Ads | `linkedin` | `paid_social` | `<ad>` | LinkedIn's own example uses `social`, which files ads as organic; use `paid_social` |
| Meta Ads | `meta` | `paid_social` | `<ad>` | |
| Reddit Ads | `reddit` | `paid_social` | `<ad>` | parameters are set per ad |
| X Ads | `x` | `paid_social` | `<ad>` | see the X notes in `keeping-tags-alive.md` |
| Sponsorships | `<sponsor>` | `display` | `<placement>` | |

## AI assistants you do not control

ChatGPT adds `utm_source=chatgpt.com` to the links it shows, with no medium (OpenAI publisher FAQ, help.openai.com/en/articles/12627856, read 2026-12-07). Google Analytics 4 added an "AI Assistant" default channel in May 2026, but it misses visits that arrive as `chatgpt.com / referral` or with no referrer from the ChatGPT app's in-app browser (Search Engine Journal, 2026-07-15). Build a custom channel group above Referral that matches the source, ignoring the medium:

```
Source matches regex: (chatgpt\.com|chat\.openai\.com|claude\.ai|perplexity|gemini\.google|copilot\.microsoft|copilot\.com|deepseek|grok|meta\.ai)
```

## The register

`gtm/links.csv` has one row per link: id, created date, channel, full URL, `/go/` link, every tag, owner, live date, notes. Run `utm.py lint` after editing it by hand, and once a quarter compare the sources and mediums in your analytics against the register: values that are not in it mean someone is tagging by hand.

## Never tag internal links

A tag on a link from your own page to your own page can overwrite the visit's real source. Use an event property for internal promotions instead. `utm.internal_tagged_links(html, host)` finds them in built pages.
