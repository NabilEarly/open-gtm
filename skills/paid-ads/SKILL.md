---
name: paid-ads
description: Paid acquisition for a B2B company in the order that avoids wasting money. A readiness check, the payback math for the most you can pay per customer, signup and click compared with dated channel benchmarks, a channel chosen by deal size (LinkedIn, Google Search, Meta, Reddit, X, newsletters, podcasts, developer networks), product-first creative with ad images whose background comes from an image model and whose words are set in code at every platform size, small tests with kill rules written before launch, judged on tracked signups. Use before spending on ads, when planning a campaign, writing ad copy or making ad images. The founder clicks every spend button.
---

# paid-ads

Prove readiness, do the math, pick the channel by deal size, make creative that looks designed and product-first, test small, judge on tracked results.

Read `gtm/profile.md` first (run the start skill if there is none). This skill writes to `gtm/ads/`; renders go to `out/ads/`, which is not committed.

## Rules that apply here

- **Never spend.** The founder signs in, approves the budget and the card, and clicks publish and every other button that spends money. The agent stops at the review page.
- **Never add a pixel or touch the privacy policy.** The tracking skill prepares the change; the founder decides.
- **Gate:** `python3 <path to open-gtm>/skills/tracking/scripts/gate.py check <platform>-ads` must pass before any campaign goes live.
- **Every claim in an ad is true and checkable,** from `gtm/aeo/facts.md`. No fake reviews, logos or numbers. No competitor names in ad text. No dates in ads.
- **No image looks like generic AI art,** and no generated people, ever.
- **Respect a console that blocks automation:** hand the founder a filled checklist instead of working around it.

## Scripts

| Script | Does |
|---|---|
| `scripts/payback.py` | max acquisition cost, allowed cost per signup or lead and per click, and `--compare` against dated channel medians |
| `scripts/render_ads.py` | one HTML template, every platform size, overlay and clean versions, rendered with local Chrome |
| `scripts/contact_sheet.py` | the contact sheet the founder picks from, at about a quarter size |

## 1. Readiness

Run the check in `references/readiness-and-math.md`. If it fails, say what to do first (usually outreach, launches, AI answers and the landing page) and stop.

## 2. The math

```bash
python3 <this skill>/scripts/payback.py <the company's numbers> --compare
```

Write the allowed cost per click and per signup or lead into `gtm/ads/plan.md`, with the channels that can work at median costs.

## 3. The channel

Choose from `references/channels.md` by deal size and buyer, using the math. Write the settings that must be changed from the platform's defaults.

## 4. Creative

Three to five genuinely different concepts in `templates/concepts.md`, following `references/creative.md`. Product-first: real screenshots with made-up data, or the deliverable shown as text.

## 5. Ad images

Follow `references/ad-images.md`: a background plate from ChatGPT in the founder's browser, the OpenAI image API with the founder's key, another image model, or CSS; every prompt in the labelled structure of `templates/image-prompt.md` and logged in `templates/prompt-log.csv`. Write `gtm/ads/ads.json` (example: `templates/ads.json`), then:

```bash
python3 <this skill>/scripts/render_ads.py gtm/ads/ads.json --out out/ads
python3 <this skill>/scripts/contact_sheet.py out/ads
```

Show the founder the contact sheet and let them pick.

## 6. Rules, tests and launch

Check `references/rules-testing-roles.md`: labels, reviews, ownership. Write the kill rules before launch (`templates/kill-rules.md`). Build the campaign up to the review page where the console allows it, otherwise fill `templates/platform-checklist.md`. The founder reviews and publishes.

## 7. Judge

At the checkpoints (day 5 tracking, day 10 leading signals, week 2 creative, weeks 3 to 4 conversions): compare ads on click-through and cost per click, judge the channel on tracked signups and activated accounts from the tracking skill's weekly report, apply the kill rules, and keep the spend ledger.

## Done when

- The readiness check and the math are written down, with a channel that fits or a clear "not yet".
- If ready: concepts, logged prompts, rendered ads at every size, a contact sheet the founder picked from, kill rules, and a checklist or draft up to the review page.
- Nothing has been spent by the agent.
