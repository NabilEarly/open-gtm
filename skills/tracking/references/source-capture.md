# Capturing the source at signup

The account row in your own database is the source of truth. Analytics is a view of it. Capture the source from the landing URL, carry it to signup, and write it onto the user and the account in the same transaction that creates them. This works even when analytics is blocked or declined.

## What to capture on every landing

- `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`, `utm_id`
- click ids: `gclid`, `gbraid`, `wbraid`, `fbclid`, `li_fat_id`, `rdt_cid`, `twclid`, `msclkid`, `ttclid`
- fallback source parameters: `ref`, `via`, `source` (Product Hunt adds `ref=producthunt`)
- the referrer's origin (browsers send only the origin across sites by default)
- the landing path, without the fragment
- the time

Keep `fbclid` exactly as it arrived: Meta builds its click identifier from it and it is case sensitive (Meta, "fbp and fbc parameters", developers.facebook.com, read 2026-12-07).

## First touch and last touch

- **First touch** is the first tagged or referred visit. It is never overwritten.
- **Last touch** is the most recent tagged or referred visit before signup. A direct visit, or a click from your own pages, does not change it.

Report by first touch for "which channel finds people" and by last touch for "which channel closes". Where they disagree, both are true.

## Where to keep them before signup

| Consent state | Where |
|---|---|
| Consent given, or not required where the visitor is | a first-party cookie set by your server on your root domain (so subdomains share it, and browsers keep it longer than script-written storage) |
| Declined, where consent is required | nothing on the device. Keep the values in page memory, add them to the signup links and to a hidden field on the signup form, and carry them through sign-in in the OAuth `state` |

Whether a cookie that only holds attribution needs consent in the EU is a legal question; treat it as needing consent unless counsel says otherwise.

## What to write on the account

On both the user and the account (the account inherits the creating user's first touch; invited users get source `invite`):

| Column | Holds |
|---|---|
| `ft_source`, `ft_medium`, `ft_campaign`, `ft_content`, `ft_term`, `ft_referrer`, `ft_landing`, `ft_at` | first touch |
| the same set as `lt_*` | last touch |
| `click_ids` | JSON of any click ids seen |
| `signup_method` | `email`, `google`, `github`, `sso`, `oauth-client`, `cli` |
| `oauth_client` | for signups from inside AI apps and other OAuth clients: client id or metadata URL, `client_name`, redirect host |
| `self_reported`, `self_reported_category` | the answer to "How did you hear about us?" and its category |
| `consent_state_at_signup` | `accepted`, `declined`, `not asked` |

`scripts/attribution.py` returns exactly these fields from `signup_fields()`. Write them in the same transaction as the account; an analytics call afterwards can fail or be blocked. Also send them as properties on a server-side `signed_up` event, and onto the CRM contact.

Click ids are only useful for weeks: ad platforms accept offline conversions for a limited window (Google: click-id uploads up to 90 days, user-data uploads up to 63 days, support.google.com/google-ads/answer/10029210, read 2026-12-07). Purge them after about 120 days; keep the UTM fields.

## "How did you hear about us?"

AI answers, private chats, podcasts, communities and word of mouth carry no tags. Ask, and store the answer next to the UTM fields.

- Free text finds sources you did not know about; a short list confirms what you already believe. Early on, use free text and read every answer.
- Ask it right after signup, at demo booking, or on the first onboarding screen, so the signup form stays short.
- Add a category when you read it: `ai-assistant`, `search`, `linkedin`, `x`, `reddit`, `hackernews`, `podcast`, `newsletter`, `colleague`, `community`, `event`, `other`.
- Treat promo codes and vanity URLs as a floor, not the total.

## Signups from inside AI apps and OAuth clients

When someone signs up by connecting your product inside an AI app or another OAuth client, there is no landing page. Store on the account: the OAuth client id (or client metadata document URL), the client's self-declared name, the redirect URI's host and the user agent of the authorize request. Map known redirect hosts to a source (`chatgpt.com` to `chatgpt`, `claude.ai` to `claude`). The client name is self-declared and can be spoofed, so treat it as a hint and check your logs.

## Install commands and copied snippets

A copied install line or a CLI login carries no source. Options: a channel-specific install line (`yourtool init --ref=hn`), a device-code login URL that carries `ref`, or a docs page per channel whose copy button embeds the ref. Ask the self-reported question on first login.

## Snippets

`templates/snippets/` has the same rules for common stacks: a browser script for single-page apps and declined consent, Express, Next.js middleware, Django middleware and Rails. The Python module is the tested reference; port from it when your stack is not listed.
