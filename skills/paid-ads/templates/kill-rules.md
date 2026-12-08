# Kill rules: {{CAMPAIGN}}

Written {{DATE}}, before launch. Approved by {{FOUNDER}}.

- After the first {{FIRST_SPEND}} on an ad: pause it if its cost per click is above {{MAX_CPC}} (from payback.py), or its click-through rate is under half the best ad's.
- On day 7: move half of the weakest ad group's budget to the strongest.
- Stop the whole test at {{STOP_AT_SPEND}} total if no tracked signup has arrived.
- Pause at once if tracking breaks (tags missing on the landing page, sources missing on new accounts).
- Checkpoints: day 5 tracking, day 10 leading signals, week 2 creative, weeks 3 to 4 conversions, about month 3 revenue.
- Never edit a live ad: duplicate it.
