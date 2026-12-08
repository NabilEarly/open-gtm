# Targeting and proof

## The dated changes you know about

Outreach starts from a dated change that breaks or weakens code that is already shipped: an API version being removed, an AI model being retired, a runtime past end of life, a removed function with a named replacement. Write each one into `gtm/oss/changes.json` (example: `templates/changes.json`):

- `literal`: the exact text that appears in code.
- `date` and `source`: the official date and the page that states it. A date you have not checked against the source never goes out.
- `replacement`: what to move to, from the source.
- the window: worth telling people from about 60 days before the date to 30 days after (longer for runtimes past end of life, which stay a problem).

## Finding projects

`oss_pipeline.py search` runs code search for each change inside a daily budget, paced to stay under the platform's rate limits; a run cut short resumes where it stopped. `enrich` reads each repository's facts.

- **Active only:** a commit on the default branch in the last 30 days. Never judge activity by the last push, which moves when any branch changes.
- **Real projects:** not archived, not a fork, issues turned on.
- **A mix of sizes:** the shortlist alternates a big lane (5,000 stars and up) with a small lane, so each day has both.
- **One per owner:** one project per owner per run, and one contact per owner every 30 days.

## Proving it

Only a confirmed use on a real line counts. `verify` reads the file at the commit the repository is on, records every line that uses the change, and classifies it:

| Use | Strength | Example |
|---|---|---|
| A default or configuration that users get without choosing | strong | the default endpoint in the client, the runtime in CI |
| A choice in a picker, a list, or code that runs when selected | medium | one option among several |
| Docs or examples | weak: only when it is the only use and the project is popular | a setup guide |
| Tests, fixtures, vendored code, changelogs, comments, help text, deliberate lists of old values | never | a pricing history table |

The confirm step is yours to plug in. `verify --confirm "<command>"` runs your own check for each line (for example, your product's check of that file) and keeps the line only if it prints `{"affected": true}`. Without one, read every line yourself before drafting. "Needs review" or "unresolved" from any checker never counts.

## What counts, by kind

- A model or API removal in shipped code: the bar above.
- A runtime or platform end of life with a date, in CI or in what the project ships: when the date has passed or is within 60 days, unless an update bot already opened a pull request that moves it.
- A removed or changed call with a named replacement.
- A security advisory in a dependency: only when the project has no update bot configured and no open bot pull request for it, the dependency is in shipped code, and the severity is critical or high. Otherwise the bots already cover it.
- A change that only applies in some regions: only when the project's code or default configuration targets one of them; say the regions.

One issue per project carries every qualifying finding, the most urgent first, three at most.

## Before drafting: vet each project

- Search its open and recently closed issues and pull requests for the change. If someone is on it, skip; if their thread lacks the date or the replacement, a comment can add it.
- Read the 20 lines around each finding.
- Read its contributing guide, issue templates, pull request template, and the bots on recent pull requests (`contact-rules.md`).
