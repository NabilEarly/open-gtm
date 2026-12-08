# Channel playbooks

Pick by deal size and buyer, from the math. Settings as read 2026-12-07; ad platforms change their defaults often, so check the review screen before every launch.

## LinkedIn: high-value B2B, targeting by role

- **Targeting:** job title or job function plus seniority (function plus seniority gives larger audiences than titles alone), company size, industry, or a matched list of target companies (lists of 300 to 300,000 rows). Minimum audience 300; aim for 50,000 or more.
- **Off by default:** LinkedIn Audience Network and Audience Expansion.
- **Formats:** single image with the product, document ads (strong cost per lead in published benchmarks), lead gen forms with 3 or 4 fields (cheaper per lead than landing pages, lower quality to check), thought leader ads that promote the founder's own posts.
- **Budget floor:** $10 a day per campaign and $100 lifetime on a new campaign.
- **Bidding:** start on maximum delivery or a cost cap; keep about four ads per campaign.
- **Tracking:** `linkedin / paid_social` with LinkedIn's dynamic UTM parameters; `li_fat_id` captured.

## Google Search: buyers already searching

- **Brand terms first,** exact match, about 10 to 15 percent of the budget, so competitors do not take your own searches.
- **Location:** people in your locations ("presence"), not "presence or interest".
- **Search partners off. No display.**
- **Phrase match,** with the search terms report read weekly and negatives added (free, jobs, salary, tutorial, course, template unless you sell one).
- **Competitor terms** only with "alternative", "pricing" or "vs", and never a competitor's name in the ad text.
- At least three responsive search ads per ad group; no automatically generated assets or keywords.
- Do not bid on terms where you already rank in the top three organically.
- Smart bidding needs about 15 to 30 conversions in 30 days; until then, manual or maximize clicks with a cap.

## Meta: cheaper clicks, weaker B2B leads

Good for small-business buyers and retargeting your own visitors. The learning phase needs about 50 conversions per ad set per week; without a conversion signal, use the traffic objective and judge results in your own database.

## Reddit: niche communities

- Conversions objective only: in one 2026 test the traffic objective cost about 30 times more per lead (Spacestation, 2026-10-02).
- Restrict to the countries you sell in; target specific communities over broad interests.
- Automated broadening ("expand targeting") off.
- The ad should read like a post, not a banner: the headline is the post title. Data and free tools outperform pitches. Put the caveats in the ad yourself before the comments do.
- Headlines under about 50 characters; run long and short.

## X: promote the founder's best posts

- Short copy. Promote posts that already did well organically.
- Keyword and follower-lookalike targeting; targeting types combine as OR. Audiences under about 50,000 cap delivery.
- "Optimized targeting" off, and check the review page: it has been seen switching itself back on.
- Turn replies off on promoted posts.
- The Website URL field has been seen to strip `?`, and its URL builder appends tags after a `#`: use a `/go/` link.
- A product name that looks like a domain gets auto-linked in post text; card headlines are cut at about 30 characters.

## Newsletters and podcasts

- Start with the cheapest classified slot in a newsletter your buyers read before buying a main placement; ask for the last three sponsors' results.
- Buy one placement, then rebook only the ones that brought activated signups.
- Podcasts: host-read spots, usually bought for several weeks; give each its own `/go/` link and ask "How did you hear about us?".
- Tracking: `<newsletter>/paid_newsletter`, `<podcast>/paid_podcast`.

## Developer ad networks (developer products only)

Developer-focused networks sell placements on documentation and developer sites, with minimum spends from about $1,000 (EthicalAds, read 2026-12-07). Avoid general display networks for developer audiences.

## Out of reach for small budgets

Placements in AI assistants' answers were sold with a high minimum commitment in 2026 (reported around $50,000), so they are not a test channel for small budgets.
