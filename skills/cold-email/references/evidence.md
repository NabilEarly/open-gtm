# Finding the evidence

Every email opens with one real, dated fact about the prospect's own business, checked in public. The profile's `Fit evidence` says what to look for. No evidence, no email: a row with an empty Evidence column, or one that does not start with `Evidence:`, never sends.

## By kind of business

| Kind | Where the fact lives | Strong | Weak, never enough alone |
|---|---|---|---|
| Developer tools, infrastructure | their public code, docs, changelog, status page | something dated in shipped code: a runtime past end of life, a retiring API or model, a removed function, a deprecated version pinned in CI | they use a language your product supports |
| Finance, billing, operations software | careers pages, their own terms and pricing pages, reviews | a job post for the role your product replaces; payment terms of 30 days or more on their own site | they are a services company |
| Security and compliance | security and trust pages, careers, customer logos, funding news | a role asking for the certification you prepare for; a security page with no audit report while enterprise customers are named | they handle data |
| Sales and marketing tools | careers, the page source, recent funding | a job post for the work your tool does; a tool in their page source that yours replaces | they have a website |
| HR and people software | careers, office pages, headcount | open roles above a threshold; a new office | they are growing |
| Vertical software | public registers, licences, filings, regulations for their region | a filing, inspection or deadline that applies to them, with its date | they are in the industry |
| Services and agencies | their own site and marketing | a visible gap in exactly what you do (no case studies, a slow site), a job post for your service | they could use help |

A fact is strong when it is specific to them, dated, checkable by anyone, and points straight at the problem you solve.

## Rules

- Read the source yourself, or let `find_evidence.py` read it and then open the top finding to confirm it says what the draft claims.
- Record the source URL and the date: the date the page shows, or the date you checked it.
- Rank by strength, then by recency. Keep the best one for Email 1 and a second for the follow-up.
- Re-check each company every 14 days; facts change (a job post closes, a report gets published). The finder skips companies checked more recently.
- Never invent a reason to write, and never stretch a weak fact into a strong claim.
- Respect the profile's holds: a fact under a hold (for example "no pricing claims until January") is not used.

## `signals.json`

Copy `templates/signals.json` (a worked example for a made-up SOC 2 readiness firm) to `gtm/cold-email/signals.json` and change it to your fit evidence:

- `jobs`: careers paths and the words in job posts that mean they have the problem.
- `pages`: a path, a `present` pattern that must appear, an optional `absent` pattern that must not, the fact sentence (written to follow the company name), and a strength from 1 to 3.
- `stack`: patterns in the home page source that reveal a tool.
- `commands`: your own checkers, for anything the rules above cannot see.
- `pitch`, `ask`, `sender_first_name`, `subject`: what the draft uses.
- `min_strength`: findings below it never make an email on their own (default 2).

## Your own checker (developer products and anything else)

A command in `commands` gets `{domain}` filled in and must print a JSON list of findings:

```json
[{"kind": "public code", "fact": "still pins a runtime version that reached end of life on 30 April 2025 (ci.yml, line 12)", "source": "https://code.example/acme/app/blob/main/.github/workflows/ci.yml#L12", "date": "2025-04-30", "strength": 3}]
```

For developer products, this is where your own product's check of their public code plugs in. Only a confirmed use on a real line counts (the oss-outreach skill's `references/proving.md` explains what counts and what never does).

## Then draft

```bash
python3 <this skill>/scripts/find_evidence.py --companies companies.csv --people people.csv
```

writes starting drafts to `gtm/private/cold-email/drafts.csv`, with any problems flagged (too long, a relative date, a link, a long subject). Rewrite each one in the founder's voice from the profile's samples, keeping the fact exact, then paste the rows into the sheet's Drafts tab. The script moves them onto Hold.
