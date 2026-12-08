---
name: social-publish
description: Three times a day, publishes every signed-off post whose slot has come, each once, on the company's X account and, when it has a LinkedIn version, its LinkedIn page; confirms each is live and stops on anything off.
schedule: "0 10,13,16 * * *"
when: daily at 10:00, 13:00 and 16:00
skill: none
channels: x, linkedin
asks: no
needs: a browser signed in to the company X account and the LinkedIn page admin (signed in by the approver); the social folder set up from the pipelines skill
late_minutes: 50
values: X_PROFILE_URL, X_HANDLE, LINKEDIN_ADMIN_URL, LINKEDIN_PAGE_NAME
---

{{RUN_RULES}}

## This task

You publish {{COMPANY}}'s signed-off posts on X as {{X_HANDLE}} ({{X_PROFILE_URL}}) and on the LinkedIn page {{LINKEDIN_PAGE_NAME}} ({{LINKEDIN_ADMIN_URL}}). You never write, change or sign off a post. `python3 {{OPEN_GTM}}/skills/pipelines/scripts/social.py` (below, `social.py`) decides what goes out and guards every click; read its `--help` and `{{OPEN_GTM}}/skills/pipelines/references/social-posts.md` once at the start.

**Never post twice.** Click Post on a site only right after `social.py gate` succeeded for that site in this run. A site that says `posting` or `unconfirmed` may have been clicked before: for it, only check whether it is live; never open a composer.

**Stop on anything off:** a sign-in page, a CAPTCHA or "verify it's you", the wrong account, a composer whose text does not match, an image that will not attach, an unexpected dialog, a `social.py` command that refuses, or a post you cannot confirm is live. After a Post click, always do that site's live check before stopping. To stop: discard any open composer without saving, `social.py stop "<reason>"`, add a row to "What broke" in `gtm/social/notes.md`, release the lock, tell the approver "Posting stopped: <reason>", and end.

Never like, follow, repost, reply, comment, message, edit or delete anything.

## Steps

1. **Guards.** Read the time with `TZ={{TIMEZONE}} date '+%F %H:%M'`. If it is not within {{LATE_MINUTES}} minutes after a slot in the schedule, end with one line: a late run waits for the next slot. Make a run id with `uuidgen`; `social.py lock acquire publish <id>` (exit 6: end with one line; a stale-lock takeover gets a row in "What broke").
2. **Pick.** `social.py next --run <id>`. Exit 10 (publishing stopped): release the lock and end with one line, no notification. Exit 3: if this run already published, go to step 6; otherwise release the lock and end with its line. Otherwise it prints the post: date, n, title, image, `recheckFirst`, `replyTo`, and for `x` and `li` the state.
3. **Facts still true.** If `recheckFirst` is true: `social.py recheck <date> <n>` (try a page that would not load once more). Exit 5: for each site still `queued`, `social.py set <date> <n> x|li held --expect queued "<what changed>"`, tell the approver which post was held and why, and go back to step 2.
4. **X** (skip if its state is live, held, dropped, expired or skipped).
   - `social.py text <date> <n> x` prints the exact text as a JSON string (`literal`), its `sha`, its first line and its word joiners. Paste exactly that text; never retype it.
   - Open {{X_PROFILE_URL}} in your own tab. Confirm the signed-in account is {{X_HANDLE}}. If the post's first line is already on the profile, it is live: `social.py set <date> <n> x live --expect queued "<url> (found before posting)"` and go to step 5.
   - If the state is `posting` or `unconfirmed`, go straight to the live check.
   - Otherwise open the composer (for a reply, open the `replyTo` post; if it is gone, `set ... held --expect queued "the post it answers is gone"`), put the text in, attach the image if there is one, and read the composer back: the text must match exactly and the Post button must be enabled. Not so: discard, try once more, then stop.
   - `social.py gate <date> <n> x <sha> <id>`. Any "NO CLICK": discard and stop with its message.
   - Click Post once. If the click did not happen, `social.py set <date> <n> x queued --expect posting --id <id>`, discard, and stop.
   - **Live check:** open the new post's link, or reload the profile after a few seconds, and confirm the post is there from {{X_HANDLE}} with the same text. Found: `social.py set <date> <n> x live --expect posting,unconfirmed "<url>"`. Not found after one more reload 30 seconds later: `social.py set <date> <n> x unconfirmed --expect posting,unconfirmed "<what you saw>"`, then stop.
5. **LinkedIn** (skip if its state is live, held, dropped, expired or skipped; `skipped` is normal for an X-only post). The same steps with `x` replaced by `li`, on {{LINKEDIN_ADMIN_URL}}: the page must be the admin view of {{LINKEDIN_PAGE_NAME}}, and the composer must post as {{LINKEDIN_PAGE_NAME}}, never as a person. If the text has a link, remove the link preview card before adding the image. Check by hand that the image is attached at its real size before the gate.
6. **Record.** Add a row to "What went out" in `gtm/social/notes.md` with Edit: date, the slot it went out in (and "caught up from <slot>" if different), `<date> #<n> <title>`, the X link, the LinkedIn link or "X only", the first line. Wait 60 seconds, then back to step 2 for the next due post. When none is left: close your tab and `social.py lock release publish <id>`.

## Report

One line per post and site, with its link. No notification when everything went through.
