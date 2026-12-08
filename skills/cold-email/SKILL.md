---
name: cold-email
description: Researched, evidence-led B2B outbound email. Finds the right people at companies that fit (Apollo or any lead database), proves each company has the problem with one public, dated fact, drafts a short plain email in the founder's voice, gets approval by number in one morning digest, and sends from a Google Sheet with an Apps Script inside a sending window, with daily caps, same-thread follow-ups, bounce and reply handling and compliance on by default. Use when someone wants cold email, outbound, prospecting, lead lists, Apollo, or a sales email sequence. Not for newsletters to existing users, and not for open-source maintainers (use oss-outreach).
---

# cold-email

Outbound that opens with one real, dated fact about the prospect's own business, checked in public. No evidence, no email.

Read `gtm/profile.md` first (run the start skill if there is none). Contacts and drafts live in the founder's Google Sheet and in `gtm/private/cold-email/`, which is never committed.

## Rules that apply here

- **Nothing sends without the approver naming the items.** The script sends only rows whose Status is Ready, and only a digest reply or the founder sets Ready. An approval also sends that email's follow-up 3 days later, unless they reply; the digest says so every time.
- **No evidence, no email.** A row without `Evidence:` never sends.
- **Every reply is read and judged.** Never decide by matching words.
- **Business contacts only:** verified work addresses, never guessed, never personal, never taken from code commits.
- **Compliance on by default:** opt-out line, postal address, real sender name, list-unsubscribe header (`references/compliance.md`).
- **The founder owns the account:** the founder authorizes the script and the sending account. The agent never signs in or types a password.
- **Gate:** before the first send, `python3 <path to open-gtm>/skills/tracking/scripts/gate.py check cold-email` must pass.

## Scripts and files

| File | Does |
|---|---|
| `templates/apollo-prospecting.md` | the prospecting prompt: companies, proof, people, verified emails, research, rows on Hold |
| `scripts/find_evidence.py` | checks each company's public pages through rules you set in `signals.json`, keeps the two strongest dated findings, re-checks after 14 days, and drafts starting emails with problems flagged |
| `scripts/apps-script/Code.gs` | the sending script: drafts in, the digest out, your reply read, one email per 5 minutes inside the window |
| `scripts/apps-script/test/` | offline tests for the script: `node --test scripts/apps-script/test/` |
| `templates/email.md` | the email and follow-up shape, the sources behind it, what never to send |

## 1. Set up the sheet and the script

Follow `references/sheet-and-script.md`: three tabs from the header templates, `Code.gs` and `appsscript.json` pasted in, `CONFIG` filled from the profile (sender name exactly as it should appear, title, company, a tagged site link, opt-out line, postal address, time zone, window), a test email read on a phone, then the schedule installed by the founder. Run the offline tests before every change you deploy.

## 2. Prospect

Fill `templates/apollo-prospecting.md` from the profile and run it: 10 contacts the first time, then more once every row has been read. Rows land on Hold. Without a lead database, research companies from public pages and have the founder add the people.

## 3. Find the evidence and draft

Write `gtm/cold-email/signals.json` from the profile's fit evidence (`references/evidence.md`, example in `templates/signals.json`), then run `find_evidence.py` on the companies and people. Open the top finding for each and confirm it says what the draft claims. Rewrite every starting draft in the founder's voice from the profile's samples, in the shape of `templates/email.md`: about 70 words, the fact with its date, one line on what you do, one small ask, the first name. Paste the rows into the Drafts tab.

## 4. Approval

The script sends the founder one numbered digest each send-day morning. The founder replies in plain words ("send 1-4, 7", "all except 3", "don't send 2", "reject 5"); a later reply corrects an earlier one. Nothing else approves anything.

## 5. Sending

The script sends inside the window, one email at a time, new ones first, follow-ups after, within the ramped daily cap and one person per company per day. It stops for the day after three bounces of its own emails.

## 6. Replies

Read every reply the same day and act on it with `references/replies-and-measurement.md`: a yes gets what was offered, drafted for approval, the same day; a no or an opt-out is never emailed again, and neither is anyone at a company that asked to stop.

## 7. Measure and change one thing

Weekly: emails sent, replies, positive replies per 100, opt-outs, bounces. After the first 100 emails, read every reply and change one thing.

## Done when

- The sheet and script are installed, the offline tests pass, the founder has read a test email, and the cold-email gate has passed.
- Prospects are on Hold with evidence and sourced drafts.
- The founder knows how to answer the digest.
