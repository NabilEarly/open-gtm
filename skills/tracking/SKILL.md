---
name: tracking
description: Sets up and proves measurement before any go-to-market channel runs, so every signup, trial, demo request or reply traces to the channel and campaign that brought it. One UTM scheme with a link builder and register, tags that survive redirects and Google or GitHub sign-in, first and last touch saved on the account at signup, consent and pixels by region, ad platform conversions, a weekly report by source, and the click test that gates every channel. Use when someone asks where signups come from, sets up UTMs, analytics or attribution, wants to add a pixel or conversion API, or before launching any channel, campaign or ad. Not for SEO rankings or AI answer visibility.
---

# tracking

Most go-to-market efforts fail blind before they fail on creative: analytics that load only after consent, links with no tags, a platform that strips the query string, a sign-in that loses it, signups that never store where they came from. This skill sets up measurement and proves it with a click test. Every other channel waits until its test has passed.

Read `gtm/profile.md` first. If there is none, run the start skill.

## Rules that apply here

- **Never add a pixel or edit the privacy policy.** Prepare the change with `templates/privacy-change.md`; the founder decides and publishes.
- **Never type a key or sign in.** Platform set-up screens get a filled checklist for the founder.
- **Test accounts are marked.** Use `test+<channel>-<consent>-<browser>@<company domain>` and flag or delete them afterwards so reports leave them out.
- **Numbers are read, not assumed.** A check you could not run is written "not checked" with the reason.

## Scripts

All in `scripts/`, Python 3.9+, standard library only.

| Script | Does |
|---|---|
| `utm.py` | `init` the scheme and register; `build` a tagged link (and a `/go/` link) from the closed scheme, refusing unknown values; `lint` the register; `export-go` for your redirect handler |
| `check_links.py` | follows links through every redirect and reports the hop that loses the tags, or tags stuck after a `#` |
| `attribution.py` | the tested reference for source capture: first and last touch, click ids, server-set cookies, OAuth `state`, account fields, a WSGI middleware |
| `gate.py` | `check <channel>` exits 1 until that channel's test has passed in the last 35 days; `pass`, `fail`, `status` |
| `report.py` | the weekly table by first-touch source from an accounts export |

## 1. Analytics

If `quick_check.py` from the start skill found no analytics, pick a tool with `references/analytics-and-events.md` and add it. Define the activation event once and write it into the profile. Fire `signed_up`, `activated`, `trial_started`, `demo_booked` and `subscription_started` from the server.

## 2. The link scheme

```bash
python3 <this skill>/scripts/utm.py init --site <website>
```

This writes `gtm/tracking/scheme.json` (sources, mediums and per-channel defaults from `references/link-scheme.md`) and an empty register at `gtm/links.csv`. Remove channels that are off in the profile; add the slugs you already know (newsletters, directories) to `extra_sources`. From now on, every link the agent puts anywhere comes from:

```bash
python3 <this skill>/scripts/utm.py build --channel <channel> --campaign <yyyymm-motion-topic> --url <target> [--content ...] [--slug ...]
```

Set up the AI assistant custom channel group in your analytics (`references/link-scheme.md`).

## 3. Keep the tags alive

Read `references/keeping-tags-alive.md`, then:

1. Run `check_links.py` on a tagged link to every page channels will point at, and on the signup or demo page.
2. Fix any redirect that drops the query, at its source (CDN rule, host setting, framework redirect).
3. Add the `/go/<slug>` handler (`templates/snippets/express.js` has one) and export its map with `utm.py export-go`.
4. If people sign in with Google, GitHub or SSO, carry the attribution through `state` as described there.

## 4. Capture the source at signup

Follow `references/source-capture.md`.

- **You have the code:** add the middleware (`scripts/attribution.py` for Python, `templates/snippets/` for Express, Next.js, Django and Rails, `capture.js` for single-page apps and declined consent). Add the account columns, write them in the signup transaction, and test every sign-in method.
- **A site builder or a form tool, no code:** use the form tool's hidden fields for `utm_*` and click ids, and make sure it passes them into the CRM or sheet. Note in the profile what it cannot capture.
- Add "How did you hear about us?" right after signup or at demo booking, stored next to the UTM fields.
- For products that people connect from inside AI apps: store the OAuth client fields.

## 5. Consent and pixels

Read `references/consent-and-pixels.md`. Check, for each region in the profile, what the consent banner does to analytics. Where analytics waits for a decline-by-default banner in a place that does not require it, prepare the fix for the founder. If the paid-ads skill will need a pixel or a conversion API, prepare the privacy change with `templates/privacy-change.md` and stop there until the founder has decided and published it.

## 6. Ad platform conversions

Only when paid ads are next, and only after the privacy change. Follow `references/conversions.md`: until a conversion is set up, ads run on a traffic objective with audience expansion off.

## 7. Reporting

Weekly, from the database: `python3 <this skill>/scripts/report.py <accounts export.csv> --week-of <monday>` or `templates/weekly-report.sql`. Report the share of signups with no source first. Judge each channel on one number (`references/reporting.md`).

## 8. The gate test

For each channel that is on, run the test in `references/gate-test.md`: pre-flight checks, the click matrix with consent declined and accepted, a test signup through every sign-in method, and the source checked in the database, analytics, CRM and (for ads) the ad platform. Then record it:

```bash
python3 <this skill>/scripts/gate.py pass <channel> --note "<what was tested>"
python3 <this skill>/scripts/gate.py fail <channel> --note "<what broke>"
```

Re-run it monthly (the gate blocks after 35 days) and whenever a link path, the sign-in flow, the consent banner or the signup form changes.

## How the other skills use the gate

Before any channel's first send, post, listing or spend, the skill runs:

```bash
python3 <path to open-gtm>/skills/tracking/scripts/gate.py check <channel>
```

and stops if it exits 1, telling the founder which test to run. Channel names are the rows of the profile's Channels table.

## Done when

- Every link the agent makes comes from `utm.py` and is in the register.
- A tagged click reaches a tagged signup on the live site, through every sign-in method, with consent declined and accepted.
- Every channel that is on shows `passed` with a date in the profile.
- The weekly report runs, and its share of signups with no source is known.
