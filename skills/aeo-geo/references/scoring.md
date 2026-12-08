# Scoring

## Named, cited and recommended are different

| Measure | Means | Why it is separate |
|---|---|---|
| Named | the answer mentions the company | can be "also exists" or "avoid" |
| Cited | the answer links the company's own site as a source | an answer can cite your guide and recommend three competitors |
| Recommended | the answer presents the company as a good choice for this asker | this is what wins the customer |
| Pulled (panel only) | the engine's search fetched your page, whether or not the answer cites it | a page that is pulled but never cited is read and then not trusted |

`score_answers.py score <run>` finds names (in the prose only, with links and citation labels removed, aliases counted, and look-alike companies in `not_confused_with` skipped), own-site citations and every cited domain. It cannot tell a recommendation from a warning, so after the first pass read every answer and record what it recommends.

## Filling the recommended lists

Write `filled.json`, then merge and score again:

```json
{"chatgpt/q01": ["Invoicely Pro", "Ledgerloop"], "claude/q01": [], "chatgpt/q04": {"recommended": ["Billstack"], "label": "wrong-facts"}}
```

```bash
python3 <this skill>/scripts/merge_recommended.py <run> filled.json
python3 <this skill>/scripts/score_answers.py score <run>
```

- List what the answer presents as a good choice for this asker, in its order. `[]` when it recommends nothing.
- In "alternatives to X", X itself is not recommended.
- A name only in a caveat, a warning or a list of what exists, with no verdict, is named, not recommended.
- If the answer picks per situation ("X if you bill hourly, Y if you bill by project"), every pick counts, in order.
- Aliases and domains in `brand.json` become the tracked name, so share of voice is never split between "Invoicely" and "Invoicely Pro". Names recommended in two or more answers that are not in `brand.json` are reported as untracked competitors: add them and score again.

## Why you lost each question

Every discovery answer that does not recommend you gets one label. `score_answers.py` suggests one from the answer; override it in `filled.json` when you know better (wrong facts always needs a person).

| Label | What the answer shows | The usual fix |
|---|---|---|
| `open-ground` | recommends no vendor | publish the clearest answer to that exact question; nobody owns it yet |
| `not-in-running` | neither names nor cites you | get onto the pages it cites, or build the page type it cites |
| `cited-not-picked` | cites your site, recommends others | fix the cited page: who it is for, prices, a fair comparison, proof |
| `named-not-picked` | names you, recommends others | find its reason (price, a missing capability, "for enterprises") and answer it on your site and in the third-party sources |
| `wrong-facts` | describes you incorrectly | fix the source it learned from (`accuracy-and-competitors.md`) |

The biggest label is usually the first thing to fix.

## The numbers to report

From discovery questions only, never branded ones:

- Recommended rate, named rate, own-site cited rate, first place, position ("2nd of 4").
- Share of voice: your recommendations out of all recommendations, for every company.
- Each split by engine, by question type, and by words (category against buyer).
- The words gap, stated plainly: recommended on category questions against buyer questions.
- Open ground: questions where no vendor was recommended.
- Searched or from memory: answers with no sources probably came from the model's memory. They move slowly, through how consistently you are described across the web; searched answers move when pages change.

## Honesty

- Next to every number: how many samples, which engines, which day, which country.
- Only compare runs asked the same way. `score_answers.py compare <older> <newer>` refuses when the question sets or engines differ.
- A company in 3 of 40 answers may simply be early. Report what the answers show, never a ranking you cannot back.
