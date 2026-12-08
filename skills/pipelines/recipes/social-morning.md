---
name: social-morning
description: Every morning, writes up to three company posts for X (with LinkedIn versions only for the company's own numbers and announcements), shows them to the approver, and records their sign-off. Never posts.
schedule: "15 7 * * *"
when: daily at 07:15
skill: none
channels: x, linkedin
asks: yes
needs: a browser that can read the company's X profile and LinkedIn page analytics (signed in by the approver); the social folder set up from the pipelines skill
late_minutes: 180
values: X_PROFILE_URL, LINKEDIN_ADMIN_URL
---

{{RUN_RULES}}

## This task

You write today's posts for {{COMPANY}}'s accounts: X at {{X_PROFILE_URL}} and the LinkedIn page (admin at {{LINKEDIN_ADMIN_URL}}). This run never posts: the `social-publish` task publishes signed-off posts at their slots. Read `{{OPEN_GTM}}/skills/pipelines/references/social-posts.md` in full once at the start; it is the post formula and the day file format. The only tool that changes a post's status lines is `python3 {{OPEN_GTM}}/skills/pipelines/scripts/social.py` (below, `social.py`); read its `--help` once.

## Steps

1. **Start.** Make a run id with `uuidgen` and keep it as a literal. `social.py lock acquire morning <id>`; exit 6 means another morning run is working: end with one line. Read `gtm/social/notes.md` (all of it), the day files in `gtm/social/days/` from the last 14 days, and `gtm/aeo/facts.md`, so nothing repeats and every fact matches. If `social.py status` says `Publishing: stopped`, lead today's message with that and its reason and ask whether to restart (step 8), but still write today's posts.
2. **Today's file.** If `gtm/social/days/<today>.md` exists, run `social.py check <today>`. Every post signed off or dropped: say "Today's posts are already signed off", release the lock and stop. Some waiting: release the lock and go to step 7 to show those again; write nothing new. A late run that finds no file writes the posts but moves any slot already passed to the next free one.
3. **How the last days did.** In your own browser tab, read the views, likes and replies of each post `notes.md` lists as gone out in the last seven days on {{X_PROFILE_URL}}, and the impressions and reactions of the LinkedIn ones on {{LINKEDIN_ADMIN_URL}}. Update the Numbers table in `notes.md` with Edit, one row per post. One pass per site; a page that will not load gets one line. On Fridays add one line to "What won". Lean today's choices toward what did well, without dropping the mix.
4. **Room.** `social.py expire` prints `carryOver` (signed-off posts from earlier days still queued) and `newPostsToday`. Carry-over goes out first; write at most `newPostsToday` new posts.
5. **Ideas and writing.** Follow `references/social-posts.md`: a first line a stranger feels, the dated fact as proof, one tagged link from the tracking skill (`gtm/links.csv`, or `python3 {{OPEN_GTM}}/skills/tracking/scripts/utm.py build --channel x ...`). Read every fact live today on its own page and add a `Recheck:` line for anything that could change before the slot. LinkedIn gets only the company's own numbers and announcements; the rest is X only. Images are real screenshots of the product or the page that backs the post, never generated art; read every image before you use it. Create `gtm/social/days/<today>.md` once, in the shape of `{{OPEN_GTM}}/skills/pipelines/examples/ledgerloop-social/days/2026-12-08.md`, and never overwrite a day file. Then `social.py check <today>` and fix every FAIL with Edit, and `social.py recheck <today> <n>` for each post with a Recheck line, fixing any line that fails.
6. **Release.** `social.py lock release morning <id>`.
7. **Show the approver.** Send each post's image so they see exactly what goes out. Then write every waiting post in the chat, numbered, each with its slot, its image path, and its X and LinkedIn text exactly as `social.py text <date> <n> x|li` prints them (or "LinkedIn: X only"), and ask one question: which ones they sign off, with any changes. Wait in this session for the reply and do nothing else.
8. **The reply.**
   - Exact new words for a post: apply them with Edit, then `social.py check`. If their words make the post fail a check, show the problem and a fixed version, and sign off only on their yes.
   - A described change ("shorter", "less salesy"): rewrite, show the new text, sign off only on their yes.
   - Each approved post, as it now reads: `social.py sign <date> <n> "<their exact words>"`. Any later edit voids it.
   - A post they turn down: `social.py drop <date> <n> "<their exact words>"`.
   - X only: `social.py set <date> <n> li skipped --expect queued,held "(X only: <their words>)"`, delete the LinkedIn block with Edit, check, and sign off if their words approved the X text.
   - A post the publish run held because a fact changed: fix it, show it, and on their yes sign again and `social.py set <date> <n> x|li queued --expect held`.
   - Restart: only on their words. For each site `status` shows as `posting` or `unconfirmed`, look at the profile or page yourself and ask whether it is live (with its link) or should be skipped; record it with `social.py set ... live --expect posting,unconfirmed "<url>"` or `skipped`. Then `social.py restart "<their exact words>"`.
   - Add what they said they like or do not to `notes.md`, dated, in their words.

## Report

`social.py status` in plain words: which post goes out at which slot, and anything waiting. If a slot has passed, say the next publish run takes it. Then stop.
