---
name: oss-outreach
description: Community and open-source outreach for products that touch public code. Finds active public projects whose shipped code a dated change will break (a removed API, a retiring model, a runtime past end of life), proves each use on a real line, and drafts one respectful issue per project with the line, the date, the source and the fix, posted only on approval, with replies read and a stop rule. Builds public proof and name recognition without spam. Use when someone wants developer outreach, to tell maintainers about breaking changes, or GitHub issues as a channel. Skip it for products with no public-code angle.
---

# oss-outreach

Telling maintainers, with proof, that their shipped code is affected by a dated change, in a way they are glad to receive. Only for companies whose product or audience lives in public code; the profile's `Product touches public code` decides.

Read `gtm/profile.md` first. The channel must be on and its tracking gate passed:

```bash
python3 <path to open-gtm>/skills/tracking/scripts/gate.py check oss-outreach
```

## Rules that apply here

- **Only a confirmed use on a real line counts.** Tests, fixtures, docs-only mentions, comments and deliberate lists never do.
- **One contact per project, ever, unless they reply.** One per owner every 30 days. No follow-ups, no bumps.
- **Issues first, pull requests rarely** (`references/contact-rules.md`).
- **Respect each project's rules:** contribution guides, licence agreements, issue-first rules, bans on AI-assisted contributions, issue forms filled honestly or skipped.
- **Nothing is posted without the founder approving the numbered items.** Posts on the founder's personal accounts are the founder's to make.
- **Stop on an objection** (`references/replies-and-stop.md`), and never decide one by matching words.
- **Never name a project, maintainer or person you contacted** anywhere public they did not choose.

## The pipeline

`scripts/oss_pipeline.py`, Python 3.9+ with SQLite, standard library only. It needs a read-only GitHub token (`GITHUB_TOKEN`, or `gh auth login` by the founder). It never posts anything.

```bash
python3 <this skill>/scripts/oss_pipeline.py targets --changes gtm/oss/changes.json
python3 <this skill>/scripts/oss_pipeline.py search --budget 20
python3 <this skill>/scripts/oss_pipeline.py enrich
python3 <this skill>/scripts/oss_pipeline.py verify [--confirm "<your checker>"]
python3 <this skill>/scripts/oss_pipeline.py shortlist --size 20
python3 <this skill>/scripts/oss_pipeline.py page
```

## 1. Write the dated changes

`gtm/oss/changes.json` from `templates/changes.json`: the literal text in code, the official date and source, the replacement, and the window. Check each date against its source the day you add it.

## 2. Search, read, prove

Run `targets`, `search`, `enrich` and `verify`, then read `references/targeting-and-proof.md`. Plug your product's own check into `--confirm` if you have one; otherwise read every line yourself.

## 3. Shortlist and vet

`shortlist` writes the queue skeleton to `gtm/private/oss/queue.md`: projects from the big and small lanes, active in the last 30 days, never contacted, one per owner, each with its findings and permalinks. Vet each one by hand: already reported? real use? contribution rules? channel? Record every skip with its reason.

## 4. Draft

Fill each queue item from `templates/issue.md` (or `multi-issue.md`, `comment.md`, `pull-request.md`). Plain, short, the date and source, the permalink, the replacement. The footer names your company once, says you work on it, and uses a link from the tracking skill's `utm.py`.

## 5. Approval

`page` builds a static approval page from the queue; the founder picks and pastes the reply into the chat (`send 1-4, 7`, `skip 5`, `edit 6: <text>`). Post exactly what was approved, then record each one:

```bash
python3 <this skill>/scripts/oss_pipeline.py record --repo owner/name --status sent --channel issue --url <url>
```

The ledger refuses a second contact with the same project and anything past the day's cap.

## 6. Replies and the stop rule

`replies --me <login>` a few times on outreach days; read every thread in full and act on `references/replies-and-stop.md`. On an objection, write the HALT file and tell the founder.

## Done when

- Every sent item was approved by number and is in the ledger with its URL.
- Replies are read the same day, thank-yous drafted once per fixed thread, and HALT written if anyone objected.
- Fixes and replies per 100 issues are reported weekly.
