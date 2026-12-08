# Scheduling the recipes

Read on 2026-12-07 from the Claude Code documentation (desktop scheduled tasks, cloud scheduled tasks), OpenAI's Codex non-interactive mode page and the Gemini CLI headless mode page. Check them again before relying on a limit.

## Which kind of schedule

| | Local task (Claude Code desktop app) | Cloud task (Claude Code) | cron plus a headless agent |
|---|---|---|---|
| Runs on | your computer | Anthropic's cloud | your computer or a server |
| Needs the computer awake and the app open | yes | no | the machine on |
| Reads local files, the `gtm/` folder, your browser | yes | no: a fresh clone of the repository | yes |
| Shortest interval | 1 hour in the form, 1 minute when Claude sets it | 1 hour | 1 minute |
| Permission prompts | set per task | auto mode by default | whatever flags you pass |
| Good for | everything here that uses the browser or `gtm/private/` | read-only reports on a repository, guides that ship by pull request | Codex, Gemini CLI and other agents |

Most recipes need the founder's signed-in browser or private files, so they are local tasks. A cloud task cannot reach `gtm/private/`, which is never committed.

## Local tasks in the Claude Code desktop app

- **Create one:** in the Code tab, Scheduled, New task, with "Only on this computer" on. Name it with the recipe's `name`, paste the filled prompt (`recipe_check.py fill`), pick the working folder (the company's folder with `gtm/`), and set the schedule. Or ask Claude in a desktop session to create it from the filled file; this skill only does that on the founder's yes.
- **The prompt file** is stored as `~/.claude/scheduled-tasks/<name>/SKILL.md` (front matter `name` and `description`, then the prompt). Edits there take effect on the next run. Schedule, folder, model and on or off are set in the app, not in the file.
- **Schedules:** Hourly, Daily, Weekdays, Weekly, Manual, or Custom cron in local time. Custom cron takes numbers only: Sunday is `0`, not `7`, and names are not accepted. The form refuses anything more often than hourly; Claude can set shorter.
- **Jitter:** each task starts a few minutes after its time, by a fixed offset per task. A 6:00 task may start at about 6:10.
- **Asleep or closed:** a task only runs while the app is open and the computer is awake. On wake, the app runs one catch-up for the most recent missed time in the last seven days and drops older ones. So a 9:00 task can run at 23:00: every recipe has a `late_minutes` rule for this.
- **Model:** set it per task in the app. A catch-up run can start on the account's default model, so the run record notes the model at the start.
- **Permissions:** set the permission mode per task. Click Run now once after creating a task, watch for permission prompts, and choose "always allow" for the ones the recipe needs, so later runs do not stall.
- **Run now and History:** the task's page has Run now, the history of runs (including skipped ones and why), and each run's session, where you can answer a stalled prompt.

## Cloud tasks

Created from the Scheduled page or with `/schedule` in Claude Code. Each run clones the repositories you added and pushes to `claude/` branches unless the prompt says otherwise. Runs start in auto mode, use the connectors you attach, and count against your account's usage, with an hourly limit on scheduled runs. Use them only for recipes that need nothing outside the repository.

## Other agents: cron and a headless run

Any agent with a non-interactive mode can run a filled prompt from cron. Write the filled prompt to `gtm/pipelines/tasks/<name>.md`, then call the agent with it from a small script:

```bash
#!/bin/sh
cd /path/to/company-folder || exit 1
mkdir -p gtm/private/runs/cron
codex exec --sandbox workspace-write "$(cat gtm/pipelines/tasks/oss-queue-daily.md)" \
  >> gtm/private/runs/cron/oss-queue-daily.log 2>&1
```

- **Codex:** `codex exec "<prompt>"` runs once and exits. It is read-only by default; `--sandbox workspace-write` lets it write files. It expects a git repository unless you pass `--skip-git-repo-check`. For automation it reads `CODEX_API_KEY`.
- **Gemini CLI:** `gemini -p "<prompt>"` runs once and prints the answer; `--output-format json` for machine-readable output. Auto-approving every action is possible with a flag; use it only in a folder that holds nothing else.
- **Claude Code:** `claude -p "<prompt>"` with the permission flags you choose.

Cron uses the machine's local time unless the crontab sets `CRON_TZ` or `TZ`. A recipe that waits for the approver's reply in the session (`asks: yes`) does not fit a headless run: run its first half headless, send the queue as a file the approver answers, and run the second half by hand with the reply.

## Cron pitfalls

- **Day of month and weekday together mean either,** not both: `0 9 1-7 * 1` runs on the 1st to the 7th and on every Monday. For "first Monday", schedule every Monday and let the run end when the date is after the 7th (as `aeo-recheck-monthly` does).
- **A pinned day and month repeats every year.** A one-day task (the launch watch) checks the full date and ends otherwise; delete it afterwards.
- **Daylight saving:** a local-time schedule moves with the clock change; a time that does not exist that night may be skipped.
- **Spread tasks out.** Two tasks that drive the same browser at the same minute fight over it. The week at a glance (`templates/schedule.md`) keeps them apart.
