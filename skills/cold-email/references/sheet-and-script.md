# The sheet and the sending script

## The sheet

One Google Sheet in the founder's company account, with three tabs:

| Tab | Holds |
|---|---|
| `Prospects` | one row per person. Paste `templates/prospects-header.csv` as the first row |
| `Drafts` | where drafts are pasted. Paste `templates/drafts-header.csv` as the first row. The script moves each draft onto its Prospects row (matched by work email), sets it to Hold, and empties the tab |
| `Sending log` | created by the script: one row per action |

`Status` is the only switch: `Hold` (waiting), `Ready` (approved, will send), `Rejected` (never sends, never shown again). Only a digest reply or the founder by hand sets Ready.

The script needs these columns, by name, in any order: Sent, Status, Name, Company, Work email, Subject, Email 1, Email 2 (follow-up), Sent on, Follow-up on, Reply, Order, Evidence. Research columns can sit beside them.

## What the script does

Every 5 minutes:

1. Moves new drafts from Drafts onto Hold.
2. Reads the founder's replies to the digests of the last 3 days.
3. On send days after the digest time, sends the founder one numbered digest of rows on Hold that have evidence: at most 20, one per company, rows shown less often first. It says plainly that approving an email also sends its follow-up 3 days later, in the same thread, unless they reply.
4. Inside the sending window, sends at most one email: a new one first (in Order), else a due follow-up.

Limits, all in `CONFIG`:

- Daily new emails ramp by week from the first sending day: 15, then 25, then 40. Follow-ups have the same limit, counted apart.
- At most one person per company per day (free-mail domains excepted), and never anyone at a company where someone replied.
- Three bounces from this script's own emails in one calendar day stop sending until the next day. A bounced row is marked and gets no follow-up.
- No sending without a postal address, unless `allowMissingPostalAddress` is set knowingly (`compliance.md`).

## Answering the digest

Reply in the digest's thread, in plain words:

| You write | It does |
|---|---|
| `send 1-4, 7` (also `1 to 4`, `1–4`, `#2`) | sets 1, 2, 3, 4 and 7 to Ready |
| `send all`, `all except 3`, `all but 2-3` | Ready for all, except the ones named (they stay on Hold) |
| `don't send 2`, `skip 2`, `hold 2` | back to Hold |
| `reject 5`, `never 5` | Rejected: never sent, never shown again |
| a second reply later | corrects the first, for anything not yet sent |

Only your own words count: quoted text and everything below the digest marker are ignored. A reply the script cannot read approves nothing and says so in the log. Replies are read only from the account that owns the script.

## Install

1. In the sheet: Extensions, Apps Script. Replace the default file's contents with `scripts/apps-script/Code.gs`.
2. Project settings: show `appsscript.json` in the editor and replace it with `scripts/apps-script/appsscript.json` (it turns on the Gmail service the script sends through).
3. Edit `CONFIG`: tab names, time zone, window, sender (name, title, company, site), opt-out line, postal address. Put a tagged link in `sender.site` (the tracking skill's `utm.py`, channel `cold-email`).
4. Save. Reload the sheet. A "Cold email" menu appears.
5. "Send me a test of the next email". Read it on a phone: sender name, subject, words, signature, opt-out line, address.
6. "Install the schedule (once)". Google asks the founder to authorize the script; the founder clicks through that, never the agent.

## Deploy a change

The editor only keeps what is saved from the editor itself, so a change made anywhere else is not live until it is pasted and saved:

1. Run the offline tests: `node --test scripts/apps-script/test/`.
2. Pause sending from the menu.
3. Paste the whole file into the editor, replacing everything, and save.
4. Reload the editor and confirm the saved file is your version: its last line number matches `wc -l Code.gs` on your copy, and a line you changed reads the new way.
5. "Send me a test of the next email" and read it.
6. Resume sending.

With `clasp` installed, copy `clasp.json.example` to `.clasp.json` with the script id from Project settings, and `clasp push` replaces steps 3 and 4.

## When something looks wrong

- **A row shows "sending ..." in Sent on.** The script marked it, then failed before marking it sent. It will not try again. Check the Sent folder: if the email went, tick Sent and set the date; if not, clear the cell.
- **"not understood" in the log.** Reply again in the same thread with numbers.
- **Nothing sends.** "Show status" says why: paused, outside the window, a missing postal address, the day's limit, or the bounce stop.
