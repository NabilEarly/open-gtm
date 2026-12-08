---
name: aeo-recheck-monthly
description: On the first Monday of each month, asks the buying questions in the AI apps buyers use and the branded questions for accuracy, scores them into a new monthly run, compares with the last one, and checks Brave ranks and fact drift.
schedule: "0 9 * * 1"
when: Mondays at 09:00; the run itself stops unless it is the first Monday of the month
skill: aeo-geo
channels: ai-answers
asks: no
needs: a browser that can open ChatGPT, Perplexity, Google AI Mode and Copilot in private or temporary chats; BRAVE_API_KEY if available
late_minutes: 2880
---

{{RUN_RULES}}

## This task

The weekly panel asks the APIs; buyers use the apps, and the apps answer differently. Once a month you repeat the audit's buying questions and branded questions in the apps, the same way each month, so months compare. Read `{{OPEN_GTM}}/skills/aeo-geo/SKILL.md`, `references/collecting.md` and `references/scoring.md` first.

**First Monday only.** If today's day of the month is after the 7th, end with one line. (A cron line cannot say "first Monday": a day-of-month and a weekday together mean either one, so this task runs every Monday and checks the date itself.)

Never change an app's settings beyond what `references/collecting.md` says, never sign in, and stop at any traffic check or CAPTCHA for that engine and note it.

## Steps

1. `python3 {{OPEN_GTM}}/skills/aeo-geo/scripts/score_answers.py new-run --kind monthly` makes this month's folder; it refuses to reuse one.
2. Ask each buying question once, word for word, in a fresh private chat, one engine at a time, as `references/collecting.md` says, and save each answer where `new-run` said. Wait between queries to the same engine.
3. Ask the branded questions the same way, and compare every claim about the company (price, plans, limits, features) with `gtm/aeo/facts.md`. List each wrong claim with the URL the answer cited for it.
4. Score: `score_answers.py score` on the new folder, fill each answer's recommended list as `references/scoring.md` says, score again, then `score_answers.py compare` with last month's folder.
5. `python3 {{OPEN_GTM}}/skills/aeo-geo/scripts/brave_rank.py` and `python3 {{OPEN_GTM}}/skills/aeo-geo/scripts/facts_drift.py`.
6. Write `gtm/aeo/monthly-<YYYY-MM>.md`: per engine, recommended in N of the buying questions against last month and the first audit; questions that moved; any new product recommended in two or more answers; wrong claims with their sources; Brave ranks; drifted pages.

## Report

Four lines: recommended per engine and the change, the questions that moved, wrong claims found, and drifted pages. Send the file.
