# Keeping listings true

Directories and profiles freeze whatever you gave them on the day you listed. AI answers read them and repeat old prices, old plans and old taglines for months, and some directories charge to edit a listing. So:

## One source of facts

`gtm/aeo/facts.md` (the aeo-geo skill) holds the current facts and the retired ones. Write every pitch length from it once: 60, 75, 260, 500 and 700 characters. Every listing copies from those, word for word.

## No live numbers or dates in static copy

No user counts, no "since 2024", no percentages, no prices in taglines and descriptions. Link the pricing page instead. `check_fields.py` and `listings.py` warn on them.

## The register

`gtm/launches/listings.csv` (template: `templates/listing-register.csv`), one row per listing:

| Column | Holds |
|---|---|
| id, platform, url | where it is |
| status | planned, submitted, pending, live, rejected, removed |
| login_owner | who holds the login (the founder, by name); never the password |
| listed_on, last_checked | dates |
| description | the text as it stands on the listing |
| notes | anything odd: a paid edit, a reviewer's request |

```bash
python3 <this skill>/scripts/listings.py check --facts gtm/aeo/facts.md
```

flags listings unchecked for 30 days, pending ones to follow up, descriptions with live numbers, and descriptions still carrying a retired value. `listings.py touch <id>` records a check. The aeo-geo skill's `facts_drift.py --listings gtm/launches/listings.csv` reads the live pages too.

## On every pricing, name or product change

The same day: update facts.md, then every listing in the register (the founder edits the ones behind their logins; the agent gives them the exact text), then run both checks until clean.
