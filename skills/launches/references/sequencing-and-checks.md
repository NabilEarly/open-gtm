# Sequencing and checks

## Sequencing

- **Never Hacker News and Product Hunt on the same day.** Each needs the founder present all day.
- **Directories over the following weeks,** one or two a week, so each gets its own read and nothing floods the founder.
- **A deploy freeze** from the day before to the day after, except fixes for reported bugs.
- **Nothing the founder must do before the earliest time in the profile.** Schedule what can be scheduled (Product Hunt, posts) the day before.
- **One real launch every few weeks** beats one big bang: each release that changes what a reader can do is a reason to launch again. A launch is told as what a reader can now do, with a screenshot and one real result.
- **A launch week** (one release a day for five days) only with five or more real things already shipped, each relaunched on its own day.

## Before any channel runs

Each channel on the calendar must have passed its tracking test:

```bash
python3 <path to open-gtm>/skills/tracking/scripts/gate.py check <channel>
```

A blocked channel keeps its date in the plan, but nothing is scheduled, submitted or posted until the gate passes.

## The night before

`templates/night-before-checklist.md`: every link, every sign-in path, the demo or first minute, the pricing against facts.md, scheduled times, the freeze, alerts. Any failure that cannot be fixed tonight moves the launch to the fallback date.

## The day

`templates/launch-day-watch.md`: hourly, uptime, links, tags, signups by source, and the founder's queue of questions with facts to check.

## After

Write the launch log entry the same day (`templates/launch-log.md`): what went live where, with links, and whether it really went live. At 30 days, the activated and paying accounts by source, from the weekly report.
