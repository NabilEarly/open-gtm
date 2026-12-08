# Replies and the stop rule

## Read replies through the day

`oss_pipeline.py replies --me <your login>` reads every thread you posted in, including comment links, and reports new comments from other people (bots and your own left out), state changes (closed, merged, locked) and labels. Run it a few times on outreach days.

Read each thread in full and judge it yourself. Never decide by matching words or label names: "this list keeps old values on purpose" is not an objection, and a terse close is not one either.

| What happened | What you do |
|---|---|
| Fixed, merged, or a thank-you | Draft one thank-you (`templates/thank-you.md`) for approval, once per thread |
| A question | Answer it the same day, for approval: the date, the source, the line |
| "Not for us" or a decline | Thank them once, record `declined`, never argue, never contact the project again |
| They correct a fact | Thank them, fix your source of the fact, and hold that change until it is checked again |
| Closed with no comment | Nothing. Record the outcome |

## The stop rule

Stop everything only when a maintainer objects to the contact itself: they call it spam or unwanted, ask you to stop, label your item spam or invalid, or lock the thread because of it. Then:

1. Write `gtm/private/oss/HALT` with the thread link and one line on what happened.
2. While HALT exists, nothing new is searched, shortlisted or sent; only `replies` and `status` run.
3. Tell the founder. Only the founder deletes HALT.

Also stop and tell the founder if the code host warns, rate-limits or flags the account.

## Measure

- Fixes and replies per 100 issues, and how many were fixed after your issue.
- Tagged visits and signups from `oss-outreach` links (tracking skill).
- Never count stars, reactions or views as results.
