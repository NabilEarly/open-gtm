---
name: launch-day-watch
description: Every hour on a launch day, checks the site, signups and tagged links, lists new comments and questions for the founder with the facts to answer them, and writes one line to the launch log. Never posts or replies.
schedule: "0 {{WATCH_HOURS}} {{LAUNCH_DAY}} {{LAUNCH_MONTH}} *"
when: hourly from the first to the last watch hour on the launch day ({{LAUNCH_DAY}}/{{LAUNCH_MONTH}})
skill: launches, tracking
channels: none
asks: no
needs: the launch plan and calendar from the launches skill; a browser that can read each launch page
late_minutes: 30
values: LAUNCH_NAME, LAUNCH_DATE, LAUNCH_PAGES, SIGNUP_URL, WATCH_HOURS, LAUNCH_DAY, LAUNCH_MONTH
---

{{RUN_RULES}}

## This task

You watch {{COMPANY}}'s launch, "{{LAUNCH_NAME}}", hour by hour. Read `gtm/launches/plan.md` and `{{OPEN_GTM}}/skills/launches/templates/launch-day-watch.md` first. The launch pages are: {{LAUNCH_PAGES}}.

You never post, comment, reply, vote or message anywhere, and never ask anyone for votes. The founder posts and replies on their own accounts; you hand them what they need. A day-and-month schedule comes round again next year, so: **if today is not {{LAUNCH_DATE}}, end with one line.** After the last watch hour, tell the approver the task can be deleted.

## Steps

1. **The site:** {{WEBSITE}} and {{SIGNUP_URL}} answer, and a signup page loads with no errors in the page text. Broken: tell the founder at once, with what you saw.
2. **Links:** `python3 {{OPEN_GTM}}/skills/tracking/scripts/check_links.py --register gtm/links.csv` for this launch's links. A link that loses its tags: tell the founder at once.
3. **Signups:** new accounts since the last hour and their first-touch source, from the same read-only export the scoreboard uses, if one is set up; otherwise "not read".
4. **Each launch page,** read as text in your own tab: its position or rank if the page shows one, and every new comment or question since the last hour. For each question, draft the facts the founder may want (from `gtm/aeo/facts.md` and the product's own pages), never a reply to paste.
5. **One line** in `gtm/launches/log.md`: the time, signups so far by source, new questions, anything broken.

## Report

Two lines unless something is broken: signups so far by source, and the questions waiting for the founder. Notify the founder only for a broken site or link or a question that needs them now.
