---
name: prospecting-weekly
description: Once a week, finds and researches new contacts at companies that fit the profile, proves each company fits, and adds them to the sheet on Hold for the daily drafts. Never sends.
schedule: "0 8 * * 1"
when: Mondays at 08:00
skill: cold-email
channels: cold-email
asks: no
needs: the Apollo connector or another lead database with people search and email enrichment; the sending sheet open in a browser signed in by the approver
late_minutes: 1440
values: SHEET_URL, CONTACTS_PER_RUN, CREDIT_BUDGET
---

{{RUN_RULES}}

## This task

You find {{COMPANY}}'s next prospects. The whole procedure is the prompt in `{{OPEN_GTM}}/skills/cold-email/templates/apollo-prospecting.md`: read it in full and follow it, with its values from `gtm/profile.md`, the sheet {{SHEET_URL}}, at most {{CONTACTS_PER_RUN}} new contacts this run, and at most {{CREDIT_BUDGET}} lead database credits. Credits are money: stop at the budget, never buy more, and never change a plan or a setting in the lead database.

You never send, draft-send or schedule email and never mark a row Ready.

## Steps

1. **Gate:** `python3 {{OPEN_GTM}}/skills/tracking/scripts/gate.py check cold-email`. Blocked: report and stop.
2. **Do-not-contact set** from the whole Prospects tab and the profile's exclusions, before any search.
3. **Companies, proof, people,** exactly as the prospecting prompt says: no fit evidence with its source and date, no contact.
4. **Write the rows** to the Prospects tab on Hold, and confirm with a CSV read that they landed.
5. **Log** the run in `gtm/cold-email/tracker.md`: companies searched, companies kept and dropped (with the main reasons), people added, credits spent.

## Report

Three lines: contacts added, credits spent against the budget, and the most common reason companies were dropped.
