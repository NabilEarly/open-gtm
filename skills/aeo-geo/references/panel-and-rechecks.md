# The weekly panel and the re-checks

## The weekly panel

`scripts/panel.py` asks a fixed set of questions to the engines' APIs with web search on, every week, and records for each answer:

- whether your page was pulled into its sources, cited in the answer, and whether you were named;
- every domain it used;
- what it recommends, in order, read by one structured judge call per answer (never parsed from prose);
- what it cost.

### Set-up

1. Copy `templates/panel.json` to `gtm/aeo/panel.json`.
2. Choose 20 to 40 questions: the buying questions from the audit, the questions you most want to win, and a few open-ground ones. Give each a stable `key`. To change a question's wording, give it a new key, so weeks stay comparable.
3. Set each engine's model, and copy its prices from the provider's pricing page with the date you checked. The script refuses to run with a missing price or a missing cap on calls, dollars or minutes.
4. Put keys in the environment by name: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `PERPLEXITY_API_KEY`, `GEMINI_API_KEY`. An engine without a key is skipped. The founder creates the keys and pays for them; the agent never types one.
5. Probe first, one question per engine, to check keys and real costs:

```bash
python3 <this skill>/scripts/panel.py run --probe
```

### Each week

```bash
python3 <this skill>/scripts/panel.py run
python3 <this skill>/scripts/panel.py report
```

- Rows go to `gtm/aeo/panel/<monday>.jsonl`. A second run in the same week asks only what is missing or failed, so a run cut short is finished by the next one and nothing is paid for twice.
- A 401, 402, 403 or 429 means the account cannot ask (no credit, a bad key, a quota). That engine stops and saves nothing, and the run exits with code 3 so a scheduled task reports it.
- A model that declines a question is recorded as a failed answer. It is never answered by a fallback model, so every row is the named model's own answer.
- Panel answers come from APIs. They track change week to week; they are not the same as what a buyer sees in the app. Keep the monthly app re-check.

## Re-checks

| When | What | Folder |
|---|---|---|
| Weekly | the panel | `gtm/aeo/panel/` |
| Monthly, first Monday | the buying questions in two or three apps, and the branded questions for accuracy | `score_answers.py new-run --kind monthly` |
| Monthly | `brave_rank.py` for the same questions; `facts_drift.py` | `gtm/aeo/brave-ranks.csv` |
| Quarterly, and 3 to 4 weeks after a batch of fixes ships | the full audit, same questions, same engines, same settings, agent tasks included | `score_answers.py new-run --kind quarterly` |

Every kind of run gets its own folder, named by `new-run`, which refuses to reuse one. Compare only like with like:

```bash
python3 <this skill>/scripts/score_answers.py compare gtm/aeo/runs/<older> gtm/aeo/runs/<newer>
```

refuses when the questions or the engines differ.

The pipelines skill has recipes for the weekly panel and the monthly re-check.
