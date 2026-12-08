# Readiness and the math

Paid acquisition amplifies a funnel that already works. Before one, it buys clicks that go nowhere.

## The readiness check

All of these, before any money goes in:

| Check | Pass when | If it fails, do this first |
|---|---|---|
| Customers won by hand | about 10 to 20 paying customers from outreach, launches or referrals | cold-email, launches, aeo-geo |
| Warm traffic converts | visitors from the channels you already have sign up or book at a steady rate | fix the landing page and the first minute after the click |
| Retention read | you know how many stay past the first month | measure it before buying more of what leaks |
| Tracking | the ad platform's gate has passed (`gate.py check <platform>-ads`): a test click reaches a test signup with its source and click id | the tracking skill |
| Privacy | the privacy policy allows the pixel or conversion API you plan, or you run without one | the founder decides and publishes the change (tracking skill) |
| The math | the allowed cost per click is near the channel's median (below) | a different channel, or a higher-value offer |
| A budget and an owner | the founder approved a test budget and someone reads results weekly | the founder decides |

If the check fails, say plainly what to do first and stop. Most companies in their first months fail it, and that is the right answer.

## The math

```bash
python3 <this skill>/scripts/payback.py --price 39 --margin 0.8 --churn 0.04 --payback-months 12 --signup-to-paid 0.08 --click-to-signup 0.04 --compare
python3 <this skill>/scripts/payback.py --deal 18000 --margin 0.5 --one-off --lead-to-customer 0.10 --click-to-lead 0.03 --compare
```

- **Max acquisition cost** = the lower of gross profit per month times the payback months you accept, and a third of lifetime gross profit. For a one-off deal: a third of its gross profit.
- **Allowed cost per signup or lead** = max acquisition cost x signup-to-paid (or lead-to-customer).
- **Allowed cost per click** = that x click-to-signup (or click-to-lead).
- Use your own conversion rates where you have them. Published anchors, for a first guess only: free-to-paid around 8 percent median; trials without a card 4 to 6 percent is good; visitor-to-signup about 9 percent for freemium and 4.5 percent for trials (ChartMogul, 2026-02-04).

`--compare` sets your allowed cost per click and per lead against each channel's published median (`templates/benchmarks.json`, each dated with its source) and takes the worse of the two.

What the two worked examples show:

- **A $39 a month self-serve product** can afford about $0.83 a click and $21 a signup. No channel's median gets there. Cold paid acquisition rarely pays back at a low price; spend the money on content, AI answers, launches and outreach instead.
- **An $18,000 sales-led engagement** can afford about $9 a click and $300 a lead. Google Search can work, LinkedIn needs better than median conversion, and Reddit's median cost per B2B lead is too high.

Payback benchmarks vary: 12 to 18 months is often called good for B2B software, with a median around 16 months in one 2026 survey (Benchmarkit, 2026).
