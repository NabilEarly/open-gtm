---
name: pipelines
description: Puts the other open-gtm skills on a schedule once each has run by hand, and shows the results on a go-to-market dashboard. Fifteen scheduled-task recipes (prospecting, cold email drafts, the open-source queue, guides, Search Console, the weekly scoreboard, social drafts and publishing, the AI answer panel and monthly re-check, tracking re-tests, listing checks, ads reviews, the launch-day watch, the daily dashboard), filled from the company profile into prompts that stand on their own, for Claude Code scheduled tasks or cron with any agent. Also the tools that keep unattended runs safe: the numbered approval grammar, sign-offs bound to a hash of the exact text, ledgers, locks, and stop and restart. Use when someone wants go-to-market work to run daily or weekly, sets up a scheduled task, asks how unattended runs get approved, or wants a dashboard of their AI answer visibility, search and signups. Not for running a skill the first time: do that by hand with the skill itself.
---

# pipelines

Every recipe here is a skill's own procedure, put on a clock. The approver still approves every item that reaches a person; the schedule only makes sure the drafts, reads and checks are ready when they look.

Read `gtm/profile.md` first (run the start skill if there is none). This skill writes to `gtm/pipelines/`, `gtm/social/`, `gtm/private/runs/` and `gtm/private/dashboard/`.

## Rules that apply here

- **By hand first.** A recipe is scheduled only after its skill has run by hand at least once in this company's folder and its output was reviewed.
- **Creating a task needs the approver's yes,** naming the tasks. It runs on their computer, their accounts and, for paid APIs, their money. Show them the filled prompt and the schedule first.
- **Gates and holds apply to every run.** Each recipe runs `gate.py check` for its channel and reads the Holds table before anything else.
- **Nothing goes out without approval that names the items,** in the approver's words, read with `scripts/approvals.py`. A standing approval (guides that ship without review) is set when the recipe is filled, in the approver's presence, never by a run.
- **Runs never change** their own prompt, schedule, caps, playbooks or config.

## Scripts

| Script | Does |
|---|---|
| `scripts/recipe_check.py` | `list` the recipes; `check` them (front matter, cron, placeholders, every path they name); `fill` one from the profile into a prompt with no placeholders left, and print the schedule to set |
| `scripts/approvals.py` | reads an approval reply to a numbered queue: `send 1-4, 7`, `all except 3`, `don't send 2`, `reject 5`, `posted 8`, `edit 6: <text>` |
| `scripts/social.py` | the sign-off and publish tool for the company's X and LinkedIn posts: check, sign, next, gate, set, recheck, expire, stop, restart, locks |
| `scripts/dashboard_data.py` | gathers what the other skills wrote into the dashboard's data file; estimates nothing and keeps private rows private |
| `dashboard/` | the dashboard template (Vite and React, with free Arc UI components), built into one HTML file |

## 1. Choose the recipes

`python3 <this skill>/scripts/recipe_check.py list`. Pick only what fits the profile's Channels table and what has run by hand:

| Recipe | Default schedule | From skill | Waits for the approver |
|---|---|---|---|
| `prospecting-weekly` | Mondays 08:00 | cold-email | no |
| `cold-email-drafts-daily` | weekdays 06:30 | cold-email | no (the sheet's digest asks) |
| `oss-queue-daily` | weekdays 06:00 | oss-outreach | yes |
| `guides-daily` | 08:30, 12:30, 16:30 | seo | no |
| `search-console-weekly` | Tuesdays 10:30 | seo | no |
| `aeo-panel-weekly` | Mondays 06:00 | aeo-geo | no |
| `aeo-recheck-monthly` | first Monday 09:00 | aeo-geo | no |
| `scoreboard-weekly` | Mondays 07:00 | tracking | no |
| `tracking-retest-monthly` | the 1st, 09:00 | tracking | no |
| `listings-weekly` | Wednesdays 09:00 | launches | no |
| `launch-day-watch` | hourly on one launch day | launches | no |
| `ads-review-weekly` | Tuesdays 08:00 while ads run | paid-ads | no |
| `social-morning` | daily 07:15 | this skill | yes |
| `social-publish` | 10:00, 13:00, 16:00 | this skill | no |
| `dashboard-daily` | daily 08:00 | this skill | no |

Times are local to the approver's timezone. Move them to suit the approver's day, keeping browser tasks at least 15 minutes apart.

## 2. Fill each recipe

```bash
python3 <this skill>/scripts/recipe_check.py fill oss-queue-daily \
  --set GITHUB_LOGIN=<login> --set SEARCH_BUDGET=20 \
  --out gtm/pipelines/tasks/oss-queue-daily.md
```

The company's name, site, approver, timezone and working folder come from the profile; the shared run rules (`templates/run-rules.md`) are written into the prompt so every run stands on its own. Values a recipe needs beyond the profile are named in its `values` line, and the fill refuses until each is set. It also refuses a recipe whose channel is off, and warns when a channel's tracking test has not passed (the run will stop at its gate).

## 3. Create the tasks

On the approver's yes, following `references/scheduling.md`:

- **Claude Code desktop app:** a local scheduled task per recipe, named as the recipe, in the company's folder, with the filled prompt and the printed schedule. Set its model and permission mode.
- **Codex, Gemini CLI or another agent:** a cron line that runs the agent's headless mode on the filled prompt.
- **Cloud tasks** only for recipes that need nothing outside the repository.

Then **Run now** once per task while the approver watches. Answer each permission prompt the recipe needs with "always allow", so later runs do not stall, and read the run record it wrote.

Write `gtm/pipelines/schedule.md` from `templates/schedule.md`: every task, its time, what it needs, and whether it waits for the approver.

## 4. Social posts

If the profile has X or LinkedIn on for the company's own accounts, set up `gtm/social/` as `references/social-posts.md` says (config, notes, days, images). Publishing starts stopped; it starts with `social.py restart "<the approver's words>"` after the first post is signed off. A worked day file for a made-up company is in `examples/ledgerloop-social/`.

## 5. Approvals

Every queue is numbered, and every reply is read with `approvals.py` and by reading it yourself; `references/approval-patterns.md` has the grammar and the patterns (hash-bound sign-offs, ledgers, locks, compare-and-set, stop and restart, holds).

## 6. The dashboard

Set up `gtm/private/dashboard/` once as `references/dashboard.md` says, build it by hand, open `dist/dashboard.html` with the approver, then schedule `dashboard-daily`. It shows only what the skills wrote, each number with its source and date; a section with nothing behind it says which recipe fills it.

## 7. Keep it running

Weekly, read the run records in `gtm/private/runs/` and each task's History in the app, as `references/keeping-it-running.md` says: tasks that did not run, runs that died, the same failure twice. Fix the recipe, `check`, fill again, replace the prompt, and run it once by hand.

## Done when

- `recipe_check.py check` passes, and every chosen recipe is filled into `gtm/pipelines/tasks/`.
- Each task exists with the approver's yes, ran once by hand without stalling, and left a run record.
- `gtm/pipelines/schedule.md` lists every task.
- For social: `social.py check` passes on the first day file, and the first post went out through `gate` with its link recorded.
- The dashboard builds from the company's own `gtm/` folder, and the approver has opened it.
