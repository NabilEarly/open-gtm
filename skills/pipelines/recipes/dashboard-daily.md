---
name: dashboard-daily
description: Every morning, rebuilds the go-to-market dashboard from what the other skills wrote (AI answers, search, signups by source, buyer questions, scheduled runs, tracking gates) into one HTML file, and sends it to the approver on Mondays. Reads files only; asks nothing and costs nothing.
schedule: "0 8 * * *"
when: daily at 08:00, after the morning tasks
skill: none
channels: none
asks: no
needs: Node 20.19 or later; the dashboard set up once in gtm/private/dashboard as the pipelines skill's references/dashboard.md says
late_minutes: 720
---

{{RUN_RULES}}

## This task

You rebuild {{COMPANY}}'s go-to-market dashboard. It shows only numbers the other skills already wrote into `gtm/`, each with its source and the date it was read. This run fetches nothing from the web, calls no paid API, and changes no file outside `gtm/private/dashboard/` and its run record. Read `{{OPEN_GTM}}/skills/pipelines/references/dashboard.md` once at the start.

## Steps

1. If `gtm/private/dashboard/package.json` is missing, the dashboard was never set up: write that in the run record and the report, and stop.
2. Build the data: `python3 {{OPEN_GTM}}/skills/pipelines/scripts/dashboard_data.py --gtm gtm --out gtm/private/dashboard/data/data.json`. It prints which sections it filled and why the others are empty. An empty section is reported, never filled by hand.
3. Build the page: `npm run build --prefix gtm/private/dashboard`. If `node_modules` is missing, run `npm ci --prefix gtm/private/dashboard` first. A failed build: keep yesterday's `dist/dashboard.html`, write the error line in the run record, and say so in the report.
4. Open `gtm/private/dashboard/dist/dashboard.html` as text and check it holds today's date in its data. Do not publish or upload it anywhere.

## Report

One line: "Dashboard updated: <the sections filled>", plus any section that is empty and why. On Mondays, send the approver the file `gtm/private/dashboard/dist/dashboard.html` with that line. On other days, notify only if the build failed.
