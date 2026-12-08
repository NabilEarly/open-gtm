# Reporting

## The weekly table

One table, from your database, not from analytics:

- **Rows:** first-touch source and medium, then a second small table by self-reported category.
- **Columns:** signups, activated, trials, demos or qualified, paid; for paid channels add spend, cost per activated signup.
- **Above the table:** total signups and the share with no source.

`scripts/report.py` builds it from a CSV export of your accounts; `templates/weekly-report.sql` is the same query for a SQL database. Test accounts (plus-addressed `test+` emails, or an `is_test` flag) are left out.

## One number per channel

Judge each channel on one decision number, with a couple of health numbers beside it:

| Channel | Decision number |
|---|---|
| Paid ads | cost per activated signup (later, cost per qualified account) |
| Launches and community posts | activated signups within 14 days |
| Cold email | positive replies per 100 emails sent |
| Open-source outreach | fixes or replies per 100 issues |
| Directories, marketplaces, partners | activated signups per month |
| AI answers and SEO | the monthly re-check of buyer questions, plus self-reported "ai-assistant" and "search" |

## The no-source share

Watch it every week. A rising share means something is dropping tags: a new redirect, a changed sign-in flow, a banner update. Above 30 percent, rerun the gate test before anything else. Split it by `signup_method` and by browser to find where.

## Cohorts and payback

Monthly, by channel cohort: activation, paid conversion and revenue at 7, 30 and 90 days after signup. Payback months = acquisition cost / (revenue per account per month x gross margin). Compute it per channel; a blended number hides the weak ones. Early on, report the leading numbers weekly (signups, activated, demos per channel) and payback monthly.

## Tying people to companies

With a CRM or a sheet:

- Key companies by work-email domain (ignore free-mail domains) and your own account id.
- Copy the account's first touch onto the company (the first user wins) and each user's own fields onto their contact.
- Create a deal for every demo request, and for accounts that hit your product-qualified signal.
- Keep stage dates (signed up, activated, demo, qualified, paid) on the company, so cohorts can be built without an event history.
- If you create CRM contacts through an API, write your own source fields. Some CRMs mark API-created contacts as "offline" and lose the original source; their forms path keeps it.
