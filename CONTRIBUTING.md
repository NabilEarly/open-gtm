# Contributing

Thanks for helping. open-gtm gets better every time someone notices that a platform changed its rules, a check misses a real mistake, or a step does not work for their kind of company.

## Good contributions

- A correction when a platform changes a limit, a price, a policy or a flow. Include the source and the date you checked it.
- A new check in one of the scripts, with a test that fails without it.
- A step, rule or default that made a real difference, written as an instruction for the agent, not as a story.
- Support for another kind of B2B company in the evidence finder, the email shapes or the launch table.

## House rules

- **Skills, not stories.** No case studies, no "what we learned", no numbers about your own company. Turn the lesson into a step, a rule, a check, a default or a script.
- **Made-up companies only.** Examples use invented companies on the reserved `.example` domain. Never name a real customer, prospect, maintainer, project or person you contacted, and never include real email addresses, sheet ids, keys or account names.
- **Outside facts are dated.** Every benchmark, limit, price or policy carries its source and the date it was checked.
- **Plain writing.** Second person, practical, no em dashes, no hype words, no emojis. The lint enforces most of this.
- **Scripts.** Python 3.9 or later, standard library only. Keys come from environment variables by name and are never printed. Every script has tests that run offline.
- **Comments.** Only where they explain why.

## Before you open a pull request

```bash
bash tools/test_all.sh
```

```bash
claude plugin validate . --strict
```

If you changed an image, edit `tools/build_assets.py` and run it rather than editing the SVGs by hand.

## Changing what triggers a skill

A skill's `description` decides when an agent picks it. If you change one, say in the pull request which requests should and should not load it, and add or update a case in `evals/`.
