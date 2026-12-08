# Rules, testing, and who does what

## Rules that bite

As read on 2026-12-07; not legal advice.

- **AI image labels.** Meta shows an "AI info" label and detects AI images from embedded provenance data; LinkedIn shows a content credentials icon on images that carry it; Google added an AI label setting for ads in July 2026; X labels images made with AI. The EU AI Act's transparency rules apply from 2026-08-02: a realistic image of real people, places or events that did not happen needs a visible label. Abstract plates rarely need one. Realistic people and events: avoid them, or label them.
- **Reviews and testimonials.** The US FTC rule on fake reviews and testimonials (in force since 2024-10-21) bans fake or misattributed reviews and testimonials. Every quote, logo and number in an ad is real and current, and you have permission to use it.
- **Output ownership.** Read the image model's terms for who owns the output and what you may claim. Never present AI output as human-made where the terms forbid it.
- **Competitors.** Never a competitor's name in ad text. Bidding on a competitor's name in search is allowed by Google with "alternative", "pricing" or "vs", never in the ad text.
- **Pixels.** No pixel or conversion API before the privacy policy allows it (tracking skill). The agent never adds one.

## Testing and judging

- **Two or three experiments at a time,** about two weeks each, with a small fixed budget per experiment.
- **Write the kill rules before launch** (`templates/kill-rules.md`). A default: after the first $40 on an ad, pause it if its cost per click is above your limit or its click-through rate is under half the best ad's; on day 7, move half of the weakest group's budget to the strongest; stop the whole test at a set total with no tracked signup.
- **Checkpoints:** tracking on day 5 (do clicks reach the site with tags, and the account with its source?), leading signals on day 10 (click-through, cost per click, landing behaviour), creative at week 2, conversions at weeks 3 to 4, revenue at about 3 months.
- **Small budgets judge creative on click-through, not conversion.** Telling 0.50 percent from 0.75 percent click-through needs about 15,600 impressions per ad; telling 3 percent from 4.5 percent click-to-signup needs about 2,500 clicks per variant. So compare ads on click-through and cost per click, and judge the funnel on totals.
- **Pause at once if tracking breaks.** Drop a channel only after checking its set-up, not on one bad week.
- **Refresh creative** when click-through falls by about a third, frequency rises, or cost per click climbs.
- Judge each campaign on its end date, by tagged signups and activated accounts from the tracking skill's weekly report, never by the platform's own conversion count alone. Keep a spend ledger in `gtm/ads/spend.csv`: date, platform, campaign, spend, clicks, from the platform's export.

## Who does what

| The agent | The founder |
|---|---|
| runs the readiness check and the math | approves the budget and the card |
| writes concepts, prompts, copy; renders every size; builds the contact sheet | picks from the contact sheet |
| fills campaign drafts where the ad console allows it, up to the review page | signs in to the ad account |
| writes a filled checklist (`templates/platform-checklist.md`) where the console blocks browser automation | enters the settings from the checklist |
| shows the review page: total budget, dates, the card, every setting | clicks publish, and every other button that spends money |
| reads results against the kill rules and drafts the weekly review | decides to pause, move budget or stop |

The agent never clicks publish, never raises a budget, never adds a payment method, and never works around an ad console that refuses automation.
