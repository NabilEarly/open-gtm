# Analytics and events

## Picking a tool

Prices and limits as published on each vendor's pricing page, read 2026-12-07. Check them again before you buy.

| Tool | Best at | Free tier | Cookieless option |
|---|---|---|---|
| Google Analytics 4 | free web analytics, the Google Ads link, the AI Assistant channel | free | Consent Mode "advanced" sends cookieless pings, but its modeling needs volumes small sites do not reach |
| PostHog | product and web analytics, first and last touch per person, session replay, surveys | 1M events a month | yes, including a mode for visitors who decline |
| Plausible | simple, cookieless web analytics | 30-day trial, then paid | yes |
| Fathom | simple, cookieless web analytics | 7-day trial, then paid | yes |
| Mixpanel | funnels, retention, cohorts | 1M events a month | not documented |
| Amplitude | product analytics at larger volumes | 2M events a month | not documented |

Defaults:

- **Self-serve product with a signup flow:** a product analytics tool (PostHog or Mixpanel) for product events and per-person first touch, plus a cookieless counter for visitors who decline. Add Google Analytics 4 only if you will buy Google Ads or want its AI Assistant channel.
- **Sales-led or services:** Google Analytics 4 or a cookieless counter for the site, a CRM for contacts and deals, and a calendar or form tool that passes the tags into the CRM.
- Skip a customer data platform until the same events go to three or more tools.
- Ad blockers drop requests to known analytics domains. A reverse proxy on a neutral subdomain of your own (no words like "analytics" or "tracking" in it) recovers many of them.

## The events every B2B funnel needs

Name them once, in snake case, and fire the important ones from the server.

| Stage | Event | Fired from |
|---|---|---|
| Visit | `page_view` | browser, automatic |
| Signup | `signed_up`, with every attribution field and `signup_method` | server, in the signup transaction |
| Account created | `account_created`, with the account id | server |
| Activation | `activated`: your product's first real value, defined once and written down | server |
| Key action | `<core_action>`: the repeatable thing that predicts paying | server |
| Trial | `trial_started`, `trial_ended` | server |
| Demo or lead | `demo_booked` (`generate_lead` in Google Analytics 4) | calendar or form webhook |
| Qualified | `qualify_lead` | CRM |
| Paid | `subscription_started` with amount and plan (`close_convert_lead` for sales-led) | billing webhook or CRM |
| Reply | `reply_received` for outbound, with the campaign | your sending tool or sheet |

Write the activation definition into the profile's Notes, so every report uses the same one.
