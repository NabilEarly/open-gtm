---
name: aeo-panel-weekly
description: Every Monday, asks the fixed set of buyer questions to the AI engines' APIs with web search on, within the spending caps the founder set, and records which answers name, cite and recommend the company.
schedule: "0 6 * * 1"
when: Mondays at 06:00
skill: aeo-geo
channels: ai-answers
asks: no
needs: API keys for the engines in the environment (OPENAI_API_KEY, ANTHROPIC_API_KEY, PERPLEXITY_API_KEY, GEMINI_API_KEY; an engine without a key is skipped); caps and prices set by the founder in gtm/aeo/panel.json
late_minutes: 2880
---

{{RUN_RULES}}

## This task

You run {{COMPANY}}'s weekly AI answer panel. Read `{{OPEN_GTM}}/skills/aeo-geo/references/panel-and-rechecks.md` first. The panel costs money. The caps on calls, dollars and minutes in `gtm/aeo/panel.json` are the founder's: the script refuses to run without them, and you never raise them, add an engine, or change the questions.

## Steps

1. `python3 {{OPEN_GTM}}/skills/aeo-geo/scripts/panel.py run` in the background; wait for it to finish. A second run in the same week asks only what is missing, so a cut-short run is finished by the next one and nothing is paid twice.
2. An engine that answered 401, 402, 403 or 429 is stopped by the script for this run: write which, and the line it printed.
3. `python3 {{OPEN_GTM}}/skills/aeo-geo/scripts/panel.py report` and save its output to `gtm/aeo/panel/report-<this Monday>.md`.

## Report

Three lines: per engine, recommended, cited and named out of the answers; the spend against the cap; any engine that stopped and why.
