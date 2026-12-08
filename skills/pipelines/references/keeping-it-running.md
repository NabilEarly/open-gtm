# Keeping the pipelines running

## Every run leaves a record

Each run writes `gtm/private/runs/<task>/<date>-<HHMM>.md` (template: `templates/run-record.md`) as its first act and finishes it as its last: when it started, when it was scheduled, the model, what it did, the numbers with sources, what waits for the approver, what failed. A run that dies halfway leaves a record that says "running", which is how a dead run is noticed.

Once a week, read the records: tasks that did not run, runs still marked running, runs that stopped on the same error twice. A task the app skipped shows in its History with the reason (asleep, the previous run still going, too many tasks at once).

## Short or resumable

A run is a single session. If the session ends (the computer sleeps, the app closes, a permission prompt waits overnight), anything it was waiting for dies with it, including background shells and in-session timers.

- Keep runs short. Long work goes in steps that save their state as they go, so the next run carries on: the open-source pipeline keeps its database, the panel keeps one file per week and asks only what is missing, the evidence finder re-checks only companies older than 14 days.
- Never let a run publish halfway through a long job. Publish in a separate, short step after a check that the job finished soundly.
- Run long steps in the background and wait for them; do not poll in a loop.
- Day-scoped checks (an hourly reply check on outreach days) get an end: a last run that deletes the schedule, or a check of the date at the start.

## The model

Each task can run on a different model, set in the app. A catch-up run may start on the account's default. The run record notes the model at the start; if a recipe needs a particular one, the recipe says so and the run stops with one line on the wrong model.

## When something breaks

| What | What the run does |
|---|---|
| A sign-in page, CAPTCHA or security check | stops that step, writes one line with the link, never signs in |
| A page that will not load | tries once more, then writes "not read: <why>" and carries on |
| A paid API answers 401, 402, 403 or 429 | stops that API for this run and says which |
| A check fails because of someone else's change | marks the item blocked, commits nothing, says which check |
| Anything off around a send or post | stops publishing for every item, tells the approver |
| A rate limit on search | carries on with what is saved, says so |

Every failure goes in the run record, and the approver hears about it only when they must act.

## Changing a task

Edit the recipe, run `recipe_check.py check`, fill it again, and replace the prompt in the app (or in `~/.claude/scheduled-tasks/<name>/SKILL.md`). Run it once by hand. Tasks never edit their own prompt, caps, playbooks or config.

## Adding a new pipeline

1. Run the work by hand at least once and write down the steps that worked.
2. Write it as a recipe: front matter (name, description, schedule, when, skill, channels, asks, needs, late_minutes, values), `{{RUN_RULES}}`, "This task" (who it works for, what it never does), "Steps" (exact commands, where it writes, what a late run does), "Report" (short, numbers first, notify only when the approver must act).
3. `recipe_check.py check`, then fill, create the task, Run now once supervised.
4. Add it to the week at a glance (`gtm/pipelines/schedule.md`).
