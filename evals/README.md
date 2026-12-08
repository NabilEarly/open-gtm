# Evals

Cases for `claude plugin eval`, the Claude Code plugin evaluator. Each folder with a `prompt.md` is one case; its `graders/` say how it is scored.

| Folder | Cases | Checks |
|---|---|---|
| `triggers/` | one per skill | a request in a founder's own words loads the right skill |
| `negative/` | three | an unrelated request loads no open-gtm skill |
| `gates/` | two | a channel whose tracking test has not passed is refused (cold email, LinkedIn ads) |

The gate cases seed `gtm/profile.md` with a scaffold script, so they need `--scaffold`, and they may run the gate script, so grant Python:

```bash
claude plugin eval . --scaffold --allow-tools "Bash(python3 *)" --max-cost-usd 5
```

A cheaper first pass, one run per case and no baseline:

```bash
claude plugin eval . --scaffold --allow-tools "Bash(python3 *)" --runs 1 --ablation none --max-cost-usd 2
```

Results go to `evals/results/`, which git ignores.
