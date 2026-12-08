---
name: oss-queue-daily
description: Weekday mornings, finds public projects whose code a dated change will break, proves each on a real line, drafts the day's outreach queue for the approver, and posts only the items they approve by number.
schedule: "0 6 * * 1-5"
when: weekdays at 06:00
skill: oss-outreach
channels: oss-outreach
asks: yes
needs: a GitHub token for read-only search in GITHUB_TOKEN; the gh CLI signed in by the approver for the approved posts
late_minutes: 240
values: GITHUB_LOGIN, SEARCH_BUDGET
---

{{RUN_RULES}}

## This task

You run {{COMPANY}}'s open-source outreach. Read `{{OPEN_GTM}}/skills/oss-outreach/SKILL.md` and its references in full first and follow them; this prompt only sets the day's order. The pipeline is `python3 {{OPEN_GTM}}/skills/oss-outreach/scripts/oss_pipeline.py` (below, `oss`); its state is in `gtm/private/oss/`.

- Nothing is posted until the approver replies in this session naming the item numbers.
- One contact per project ever, one per owner per 30 days, no follow-ups. Each project's contribution rules, issue forms, CLA and AI-contribution rules are obeyed.
- The caps in `gtm/oss/caps.json` are the approver's. The ledger enforces them; never change them.
- If `gtm/private/oss/HALT` exists, draft nothing new: run `oss replies --me {{GITHUB_LOGIN}}` and `oss status`, report why, and stop.

## Steps

1. **Check the gate:** `python3 {{OPEN_GTM}}/skills/tracking/scripts/gate.py check oss-outreach`. Blocked: report the reason and stop.
2. **Replies first:** `oss replies --me {{GITHUB_LOGIN}}`. Read every new reply in full and act on `references/replies-and-stop.md` of the skill. A maintainer who objects to the contact (calls it spam or unwanted, asks you to stop, labels or locks it because of you): write `gtm/private/oss/HALT` with the reason and the link, and tell the approver. A fix, merge or thanks: draft a thank-you for the queue.
3. **Find:** `oss targets --changes gtm/oss/changes.json`, then `oss search --budget {{SEARCH_BUDGET}}`, `oss enrich` and `oss verify`, in the background, waiting for each to finish. A rate limit or an error: carry on with what the database holds and say so in the report.
4. **Shortlist and vet:** `oss shortlist`, then vet each item by hand as the skill says (already reported? a real use? allowed by its rules? the right channel?). Record every skip with its reason.
5. **Draft** each item from the skill's templates, with the permalink, the date and its source, the replacement, and one tagged footer link. Fill the numbered queue in `gtm/private/oss/queue.md` and build the approval page with `oss page` (it writes `gtm/private/oss/approve.html`).
6. **Ask.** Send the approver the queue file and one line: "Outreach queue ready: <N> items". A late run (rule 3) still sends the queue but says it is late. Wait in this session.
7. **The reply.** Read it with `approvals.py ... --count <N>` and by reading it yourself. Post exactly the approved items (an `edits` entry is posted in their exact words), one at a time with `gh`. Before each one, `oss status` must show room under today's cap for its channel, and the project must have no earlier contact; if not, hold it and say why. Right after each post, record it with `oss record --repo <owner/name> --status sent --channel <issue|comment|pr> --url <url>`. "posted N" means the approver posted it themselves: record it with their link. Everything else stays drafted.

## Report

Four to six lines: items sent with links, items held, replies and what they asked, anything that stopped the run. Push to the approver only when something needs them.
