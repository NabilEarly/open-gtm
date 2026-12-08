# Approval patterns for unattended runs

A scheduled run has no one watching. These patterns keep it from sending what nobody approved, sending twice, or carrying on after something broke.

## Numbered queues

Every run that wants something to go out writes a numbered queue: one item per number, each with exactly what will go out (the text, the link, the recipient or place) and why it is worth sending. The approver answers in plain words. `scripts/approvals.py` reads the answer with the same grammar the cold-email sending script uses:

| The approver writes | Means |
|---|---|
| `send 1-4, 7` | 1, 2, 3, 4 and 7 go; nothing else |
| `1 to 3 and 5`, `#2 and #4`, an en dash range | the same, in other spellings |
| `send all`, `all except 3`, `send all but 2-3, 5` | everything, minus the exceptions, which are held |
| `don't send 2`, `skip 2`, `hold 2` | 2 is held for later |
| `reject 5`, `never 5`, `drop 5` | 5 never comes back |
| `posted 8` | the approver posted 8 themselves; record it, do not post it |
| `edit 6: <new text>` | 6 goes out with the rest of that line as its text |
| `Don't send 3. Send 1-2` | clauses are read in order; a later one wins for the same item |
| `thanks, looks good` | approves nothing: no numbers, no `all` |

Quoted text, anything below "On ... wrote:", and the queue itself (below a `-- open-gtm ... --` line) are ignored. A number that is not in the queue is ignored. When the parse and your reading of the reply disagree, ask; never send on a guess.

## Sign-offs bound to the exact text

An approval is for the words the approver saw. Store it with a hash of the text, the image bytes and any target (the post replied to), as `social.py sign` does. Any later edit, even a fixed typo, makes the hash stale and the item goes back to waiting. This is what lets a morning run get the sign-off and an afternoon run publish safely.

## Append-only ledgers

Every send, post or click is written to an append-only ledger before the action and settled after it (`gate`, then `live` or `unconfirmed`). The ledger outranks the working file: if a crash leaves a post marked `queued` but the ledger has an open gate, it reads as `posting`, and nothing clicks it again until a person looks. Caps are counted from the ledger (`oss_pipeline.py record` refuses past the day's cap and a second contact with the same project).

## Locks

One lock per task kind (`social.py lock acquire publish <run id>`), made with an atomic directory create and an owner file. A second run that finds the lock busy ends with one line. A lock older than its stale limit (30 minutes by default) is taken over and the takeover is logged, so a crashed run does not block the next one forever. Only the owner can release it, and the gate checks that the clicking run holds the publish lock.

## Compare-and-set

Status changes say what they expect: `social.py set <date> <n> x live --expect posting,unconfirmed "<url>"`. If the state is not one of those, the change is refused. Two runs, or a run and a person, can never overwrite each other's change unseen. Some moves are never allowed: a post that may be live never goes back to `queued`; only the run that opened a gate can release it.

## Stop and restart

Anything unexpected stops everything (`social.py stop "<reason>"`), not just the one post: a sign-in page, the wrong account, a composer that does not match, a click that cannot be confirmed. Only the approver's words restart it, and restart refuses while a click is unsettled. A stopped pipeline still writes its drafts; it just sends nothing.

## Holds

The profile's Holds table pauses something with an owner and an expiry: "no posts about pricing until 15 January, owner Maya". Every run reads it first, obeys every active row, and says when one has expired. Only the owner lifts a hold early.

## Standing approvals

Some approvals cover a kind of action rather than items, such as "guides may ship without review". Record them at fill time as a recipe value (`SHIP_MODE=direct`), in the approver's presence, never from a run. Everything that reaches a person outside the company (emails, issues, comments, posts, replies, listings) still needs item-by-item approval.

## The second channel for approvals

The cold-email script reads the approver's reply to its morning digest; the other recipes wait in the run's session. A run that asks must also say how long it waits and what happens to items nobody answered: they stay in the queue, are shown again next time, and never go out by default.
