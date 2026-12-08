---
name: listings-weekly
description: Once a week, checks every directory, marketplace and review-site listing against the current facts, flags stale or wrong ones, and drafts the corrections for the approver. Never edits a listing.
schedule: "0 9 * * 3"
when: Wednesdays at 09:00
skill: launches, aeo-geo
channels: none
asks: no
needs: network access; the listing register from the launches skill
late_minutes: 1440
---

{{RUN_RULES}}

## This task

You keep {{COMPANY}}'s listings true. Read `{{OPEN_GTM}}/skills/launches/references/keeping-listings-true.md` first. You never sign in to a listing site and never edit a listing: corrections are drafted for the person who holds each login, as the register names them.

## Steps

1. `python3 {{OPEN_GTM}}/skills/launches/scripts/listings.py check --facts gtm/aeo/facts.md`: listings not checked in 30 days, pending listings, live numbers or dates in static text, retired values.
2. `python3 {{OPEN_GTM}}/skills/aeo-geo/scripts/facts_drift.py --listings gtm/launches/listings.csv`: the company's own pages that AI reads still say the current facts.
3. For each listing the check flags, open it in your own tab and read it as text. If it is still right, `python3 {{OPEN_GTM}}/skills/launches/scripts/listings.py touch <id>`. If it is wrong, draft the corrected text inside the platform's limits (`python3 {{OPEN_GTM}}/skills/launches/scripts/check_fields.py`) and note who holds the login.
4. Write `gtm/launches/listings-check-<today>.md`: listings checked, still right, wrong (with the drafted correction and the login owner), and pages that drifted from the facts file.

## Report

Two or three lines: listings checked, wrong ones with their owners, and drifted pages. Notify the approver only when something is wrong.
