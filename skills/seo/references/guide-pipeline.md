# The guide pipeline

One guide per run. The pipelines skill can run it up to three times a day. Keep a tracker at `gtm/seo/guides.md` (template: `templates/guides-tracker.md`).

## 1. Unfinished work first

A tracker row marked `blocked`, `committed` or `waiting` is retried first, and nothing new is written in that run.

## 2. Urgent refreshes

On any run, before anything new:

- a guide whose facts no longer match your data or `facts.md`;
- a guide that still describes in the future tense a date that passed two or more days ago. Rewrite it in the past tense and keep the path.

## 3. A new topic, with evidence

Pick from demand, in this order (`territory.md`):

1. A page at positions 5 to 15 with real impressions and no supporting guide.
2. A buyer question from the aeo-geo audit where you were not in the running, written in the buyer's words.
3. A panel question no assistant cites you for.
4. A query with impressions and no clicks.
5. The backlog.

A guide whose facts are 14 or more days old is due for a refresh when no new topic has evidence.

Research before writing: the top results and the AI answers for the question, what they cover, and the one thing none of them has. The guide must cover everything true that they cover and add that thing. It must not overlap an existing guide; extend that one instead. One primary query and three to six secondary ones.

## 4. Write

The shape is in `templates/guide.md`:

- A header note (not published): the query, the demand seen, what the others lack, each source with its date, every command run.
- Title at most 60 characters, description 70 to 160, an h1 in the reader's words, and a 40 to 60 word opening that answers the question.
- Five to nine sections, each headed by a question and answered in its first sentence.
- Tables with real values. Code lines short enough to read on a phone.
- Four to six FAQ entries of two to four sentences.
- A closing section that says, honestly and briefly, where your product fits and where it does not.
- Three to five related guides, and links to the exact data pages it draws on.

Rules:

- Check every fact that day. Run every command for real and use its real output. Read prices from the vendor's own page and date them.
- First person, plain, with contractions. The answer first. Opinions come with their trade-off.
- Banned: `delve`, `tapestry`, `in today's`, `fast-paced`, `game changer`, `unlock`, `unleash`, `seamless`, `supercharge`, `elevate`, `empower`, `embark`, `journey`, `leverage`, `robust`, `landscape`, `navigate`; promises about how fresh the page will stay.
- Comparison and "best" guides: the pick first; each option with who it is best for, a dated price, pros and cons; one table on the same criteria; your own place stated honestly with its limits, never ranked first by default. A page about one competitor says what it does well first.

## 5. Wire it in

Add it to its hub, its group and the related guides that should link to it. Generate its social card if your site has them.

## 6. Check

The site's own build, then `seo_check.py dist`, then read the built page once as a stranger and once as an assistant would. If a check fails because of someone else's change, mark the guide `blocked` and do not commit.

## 7. Commit and ship

Commit only the guide's own paths, with a message such as "Guide: <h1>". Never sweep in other changes, amend, rebase or force-push. If the main branch moved, mark the row `waiting` and stop.

## 8. Check it is live

Poll for up to 15 minutes until the page answers 200 with its h1, and its Markdown copy, `llms.txt` and sitemap entry are live.

## 9. Get it indexed

- IndexNow (`scripts/indexnow.py`): new and changed URLs reach Bing and the other participating engines.
- Brave's submit page (search.brave.com/submit-url), a real click, for Claude's search.
- Search Console: inspect the URL and request indexing. Google limits these requests; stop for the day when it says so.

## 10. Record it

The tracker row: date, kind, query, title, URL, words, status, and later whether Bing, Google and assistants have read it.
