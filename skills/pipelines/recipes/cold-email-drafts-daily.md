---
name: cold-email-drafts-daily
description: Weekday mornings before the digest, finds a dated public fact for each new prospect's company, rewrites the drafts in the founder's voice, puts them in the sheet on Hold for the digest, and reads replies. Never sends.
schedule: "30 6 * * 1-5"
when: weekdays at 06:30, before the sending script's digest
skill: cold-email
channels: cold-email
asks: no
needs: the sending sheet open in a browser signed in by the approver; the sending script installed from the cold-email skill
late_minutes: 60
values: SHEET_URL
---

{{RUN_RULES}}

## This task

You prepare {{COMPANY}}'s cold email drafts. Read `{{OPEN_GTM}}/skills/cold-email/SKILL.md` and its references first and follow them. The sheet is {{SHEET_URL}}. Only the sending script sends, and only rows the approver approved by replying to its digest. You never send, reply to or schedule an email, never mark a row Ready, and never change the script, its settings or the email style.

Every draft stands on evidence: a public, dated fact that this company has the problem now, read by you on its source page. No evidence, no draft.

## Steps

1. **Gate:** `python3 {{OPEN_GTM}}/skills/tracking/scripts/gate.py check cold-email`. Blocked: report and stop.
2. **Read the sheet** in your own tab as CSV: the Prospects tab, and the Sending log since the last run. List the companies that have no draft yet and those whose evidence is older than 14 days.
3. **Find the evidence:** write those companies to `gtm/private/cold-email/companies.csv` (domain, name) and the people to `people.csv` (email, first_name, domain), then run `python3 {{OPEN_GTM}}/skills/cold-email/scripts/find_evidence.py --companies gtm/private/cold-email/companies.csv --people gtm/private/cold-email/people.csv --signals gtm/cold-email/signals.json --drafts gtm/private/cold-email/drafts.csv` in the background and wait for it.
4. **Confirm and rewrite.** Open the top finding for each company and confirm it says what the draft will claim. Rewrite every starting draft in the voice of the profile's samples, in the shape of the skill's `templates/email.md`. A draft whose finding you could not confirm is dropped, with the reason.
5. **Paste** the rows into the Drafts tab and confirm with a CSV read that they landed. The script moves them to Hold for the digest. A late run (rule 3) that would miss today's digest still pastes; the rows wait for the next one.
6. **Replies:** in the sending inbox, read replies from prospects since the last run and judge each yourself, never by matching words. A yes: draft the answer, with what was offered, for the approver to approve. A no or an opt-out: name the row that should be marked; do not edit the sheet. Someone who asks the company to stop: every person at that company.
7. **Tracker:** add today's row to `gtm/cold-email/tracker.md`: companies checked, drafts added, yesterday's sends from the Sending log, replies, positive replies, opt-outs, bounces.

## Report

Four to six lines: drafts added, how many wait for the next digest, yesterday's sends and replies, any drafted answer written out in full for approval, anything broken. Notify the approver only when a reply needs them.
