---
name: tracking-retest-monthly
description: Once a month, re-runs the automatic half of every channel's tracking test (tagged links, redirects, tags surviving signup) and tells the approver which channels need the full test before their gate closes. Never marks a gate passed by itself.
schedule: "0 9 1 * *"
when: on the 1st of every month at 09:00
skill: tracking
channels: none
asks: no
needs: nothing beyond the working folder; network access to the company's site
late_minutes: 4320
values: SIGNUP_URL
---

{{RUN_RULES}}

## This task

Every channel's tracking gate closes 35 days after its test passed. This run re-checks what can be checked without a person, so a broken link is found before a channel spends or sends on it, and it lists the channels whose full test is due. Read `{{OPEN_GTM}}/skills/tracking/SKILL.md` and `references/gate-test.md` first.

It never runs `gate.py pass`: the full test includes a test signup and a person reading the account's source, so the approver runs it in a session.

## Steps

1. `python3 {{OPEN_GTM}}/skills/tracking/scripts/gate.py status`: every channel that is on, its tracking state and the date it passed.
2. `python3 {{OPEN_GTM}}/skills/tracking/scripts/utm.py lint` and `python3 {{OPEN_GTM}}/skills/tracking/scripts/check_links.py --register gtm/links.csv`.
3. `python3 {{OPEN_GTM}}/skills/start/scripts/quick_check.py {{WEBSITE}} --signup {{SIGNUP_URL}} --out gtm/private/tracking/quick-check-<today>.json`: analytics present, tags surviving the signup redirect, nothing firing before consent where the profile says it must not.
4. For any link that loses its tags or any check that got worse since last month: `python3 {{OPEN_GTM}}/skills/tracking/scripts/gate.py fail <channel> --note "<what broke, found by the monthly re-check>"` for each channel it affects, so no skill runs that channel on a broken link.
5. Write `gtm/tracking/retest-<today>.md`: what was checked, what passed, what failed with the link, and each channel's gate date with the day it closes.

## Report

Three lines: links checked and broken, channels failed this run, and the channels whose full test is due within 10 days, with "run the tracking skill's gate test for <channel>" for the approver.
