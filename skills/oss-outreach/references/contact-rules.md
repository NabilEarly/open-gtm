# Contact rules

Maintainers are volunteers with full inboxes. Every contact must save them time, prove itself on their own line, and be easy to ignore.

## Issues first, pull requests rarely

By 2026 many projects close unsolicited pull requests written with AI, and some ban AI-assisted contributions outright. An issue with the exact line, the date, the source and the fix is useful and cheap to read; a surprise pull request often is not.

Open a pull request instead of an issue only when all of these hold:

- the project has 1,000 or more stars;
- the use is a default or configuration in code it ships or runs;
- the replacement is the whole fix, and nothing else changes;
- the project merged pull requests from outside contributors in the last 90 days;
- nothing in its rules forbids it (below).

Make it from a fork under an account the founder controls, sign off the commit if the project asks for it, and read the diff before opening it. If the project's CI fails because of the change, close the pull request with a one-line thanks.

## Skip the project when

- it requires a contributor licence agreement;
- it requires an issue before any pull request (unless you are opening the issue);
- it forbids AI-assisted contributions;
- its issue form asks for something you cannot honestly give (a reproduction in your own setup, a report without the fix). If the form has sections, fill them truthfully; for environment fields say "Not environment-specific: found by reading the code at commit <sha>";
- it is archived or inactive.

Record each skip with its reason: `oss_pipeline.py record --repo R --status skipped --notes "<why>"`.

## Limits

- **One contact per project, ever,** unless they reply. No follow-ups, no bumps.
- **One contact per owner every 30 days.**
- **Daily caps** (`gtm/oss/caps.json`, defaults 10 issues, 3 pull requests, 10 comments). `record --status sent` refuses past a cap. Only the founder changes caps, and the number of confirmed uses, not the cap, should limit the day.
- **A comment counts as that project's one contact:** reply in an existing thread only where you add something concrete it lacks (the official date, the replacement, the parameter that changes).

## The words

- The templates in `templates/`. The date, the source link, a permalink to the line at its commit, the replacement.
- Nothing above the `---` mentions your company. The footer names it once, says plainly that you work on it, and says it is free for open source if it is. No pitch, no install command, no prices.
- Every link comes from the tracking skill's `utm.py` (channel `oss-outreach`).
- Plain and short. Say what your product does, never how it is built.
- Never name a maintainer, project or person you contacted anywhere public that they did not choose.

## Approval and sending

Nothing is posted without the founder approving the numbered items. The queue (`gtm/private/oss/queue.md`) and the approval page (`oss_pipeline.py page`) give the founder the reply to paste: `send 1-4, 7`, `skip 5`, `edit 6: <new text>`. Post only what was approved, exactly as approved, then record it: `record --repo R --status sent --channel issue --url <url>`.
