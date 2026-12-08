# Building the question set

Everything after this step depends on it. An audit built from the keywords you already rank for, or from questions that name you, measures nothing useful.

## Where buyers' words come from

In this order, stopping when you have enough:

1. The founder's own sources: sales call notes, demo request forms, support tickets, and "How did you hear about us?" answers.
2. Public threads where people ask for a recommendation in your category: forums, community sites, Q&A sites. Copy how they phrase the need, not the answers.
3. Review sites: what reviewers say they were trying to do before they bought.
4. Competitors' "alternatives" and "vs" pages: the questions they are trying to win.

## The mix

About 20 to 25 discovery questions. None of them names you.

| Type | Share | Ledgerloop example |
|---|---|---|
| best, in category words | 1 in 8 | "best invoicing software for small agencies" |
| best, in buyer words | 1 in 8 | "how do i get clients to pay my studio on time" |
| persona, size, budget, region or use case | 1 in 6 | "invoicing for a 10 person agency that bills in three currencies" |
| alternatives to a named competitor | 1 in 6 | "alternatives to PaidLater" |
| competitor vs competitor | 1 in 8 | "Billstack vs PaidLater for a design studio" |
| price or value | 1 in 8 | "cheapest invoicing tool with automatic reminders" |
| a problem where the product is one answer | 1 in 6 | "what to say to a client who is 60 days late" |

Write the important category questions twice: once in the words the market uses about itself, once in the words a buyer uses for the problem, with the category's product words left out. A company that shows up for one and not the other has found its biggest gap. Aim for about half the questions in buyer words.

Mark the questions closest to buying (alternatives, vs, price, and the sharpest "best" questions). They get three samples each and weigh most in the fix list.

## Branded questions and agent tasks

Kept out of the score:

- **Branded (b01 to b05):** "what is <brand>", "how much does <brand> cost", "does <brand> <do a real capability>", "<brand> vs <main competitor>", "is <brand> good for <main use case>". They feed the accuracy check.
- **Agent tasks (a01 to a03), only if an AI agent might pick or install the product:** a task a developer or operator would hand an agent, such as "add automatic payment reminders to an invoicing workflow". They feed `agents.md`.

## Rules

- Never name the company in a discovery question.
- Write the way people type: short, sometimes lowercase, with context ("we're 12 people on google workspace").
- One question per line.
- Never "this app" or "my project": agents go looking on disk. Say "a 10 person agency".
- Ids never change. To change a question, retire its id and add a new one, so earlier runs stay comparable. `score_answers.py compare` refuses to compare runs whose question sets differ.

Write them to `gtm/aeo/questions.md` (template: `templates/questions.md`), show the founder the list, and let them cut or edit it before anything is collected.
