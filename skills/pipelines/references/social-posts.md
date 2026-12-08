# Company social posts

The company's own X account and LinkedIn page, written each morning, signed off by the approver, published at fixed slots. The founder's personal accounts are theirs: the agent drafts for those, the founder posts.

## The formula

Reach comes from the first line. Most company posts are seen by a few dozen people; the ones that travel ask or state something a stranger already cares about, before they know the company, and put the proof under it.

1. **First line: a stake the reader already feels.** A question every buyer asks ("How long does an agency invoice take to get paid?"), a date that changes something for them, a mistake they are probably making. Never "We're excited", "New:", "You can now" or a bare count.
2. **Second: the proof.** One dated fact from the company's own data or a public source, with where it came from: "Our count of 18,400 invoices paid from 1 June to 30 November 2026."
3. **Third: what to do or where to look.** One tagged link (a `/go/` link from the tracking skill), to the page that answers it.
4. **Short.** X under 270 by X's count (links count 23). LinkedIn 250 to 1,500 characters, with the reasoning a LinkedIn reader wants.

What goes where:

| | X | LinkedIn |
|---|---|---|
| The company's own numbers and findings | yes | yes |
| Launches and real product news | yes | yes |
| How-tos, answers to common questions, dates that matter to buyers | yes | no |
| Replies to a relevant post from the last 48 hours | yes, at most one a day | no |
| Opinions and beliefs | rarely | no |

The mix: mostly the company's own findings and answers; a product post only when something is new; one data post a week from the company's own numbers.

## Rules

- **Facts are read live** on their own page the morning they are written, and every fact that could change before the slot gets a `Recheck:` line. The publish run re-reads it and holds the post if it changed.
- **Dates as dates.** A post can go out a slot or a day late, so never "today", "tomorrow" or "in 5 days".
- **Images are the product,** never generated art: a signed-out screenshot of the page that backs the post, cropped to what matters, with made-up data where the product shows customer data. Many posts need none.
- **Never** name a private person or a customer without their written yes, never a competitor in a negative light, never invent a number, quote or result. No em dashes, hashtags, emojis or exclamation marks.
- **A name that looks like a domain** (a product called "Something.io") is turned into a link by X. Put a word joiner (U+2060) before the dot in post text, and list the name in `domain_like_names` so `social.py check` catches a missing one.
- **Replies** only to an organisation's post from the last 48 hours on something the company has a page about; one or two plain lines that add what the post leaves out, with the link. Never a sales line, never a reply to a person's complaint.
- **Up to three posts a day, never padding.** Fewer good posts beat three weak ones.

## The day file

One file a day, `gtm/social/days/<date>.md`, created once by the morning run and never overwritten. A worked example: `examples/ledgerloop-social/days/2026-12-08.md`.

````
## <n>. <Kind>: <title>

Slot: 10:00
Kind: Data                 (add "X only." for a post with no LinkedIn version)
Image: none                (or img/<date>-<slug>.png)
Sources: <url> (what it says, read <time>)
Recheck: <https url> | <exact text on that page>      (or: Recheck: none)
Reply-to: https://x.com/<handle>/status/<id>          (replies only, X only)

X:
```text
<the X text>
```

LinkedIn:
```text
<the LinkedIn text>
```

Signed off: waiting
X: queued
LinkedIn: queued          (or: LinkedIn: skipped (X only))
````

Post text is edited by hand. The last three lines are changed only by `scripts/social.py`.

## How the sign-off works

- `social.py sign <date> <n> "<the approver's exact words>"` writes the words with a hash of the X text, the LinkedIn text, the image's bytes and the reply target. Change any of them afterwards and the sign-off no longer matches: the post will not go out until it is signed again.
- `social.py next` returns only posts whose sign-off matches the current text, and only when their slot has come (an earlier day, or within 10 minutes of today's slot). A post that missed its slot goes out at the next run, oldest first, a minute apart.
- `social.py gate` is the last check before the single Post click: publishing is on, this run holds the publish lock, the sign-off matches, no earlier click is in the ledger, the site is queued, and the text in the composer has the same sha as the signed-off text. It writes the click to an append-only ledger first, then marks the site `posting`.
- After the click: `live` with the link once it is seen on the profile, or `unconfirmed` if it cannot be found, and publishing stops until a person settles it.
- `social.py stop "<reason>"` stops all publishing; only `social.py restart "<the approver's words>"` turns it back on, and it refuses while any click is unsettled.

## States

| State | Means |
|---|---|
| queued | waiting for its slot (and for a matching sign-off) |
| posting | the gate opened; Post may have been clicked |
| live | seen on the profile or page, with its link |
| unconfirmed | clicked, not found; publishing stops until a person settles it |
| held | a Recheck fact changed, or the post it answers is gone |
| dropped | the approver turned it down |
| expired | signed off but older than the window (3 days by default) |
| skipped | not going to this site (X only), or settled as never posted |

## Setting it up

1. Copy `templates/social/config.json` to `gtm/social/config.json` and fill it: the approver's name, the timezone, the slots, the company's domain in `tagged_link_domains`, banned words from the profile, domain-like names.
2. Copy `templates/social/notes.md` to `gtm/social/notes.md` and fill the account links. Publishing starts stopped.
3. Make `gtm/social/days/` and `gtm/social/img/`.
4. Run the morning recipe by hand once, sign off one post, run `social.py restart "<the approver's words>"`, and run the publish recipe by hand at its slot while the approver watches.
