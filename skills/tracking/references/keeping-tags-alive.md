# Keeping tags alive

Every hop between the post and your signup page can drop the tags. Test each one with `scripts/check_links.py`, and fix it before the channel runs.

## The default fix: your own redirect links

Post `https://yourdomain/go/<slug>` instead of a long tagged URL. Your server looks up the slug, counts the click without setting a cookie, and redirects to the full tagged URL. The post stays clean, the tags cannot be stripped by the platform, and you get a click count that does not depend on analytics or consent.

`utm.py build ... --slug <slug>` records the slug, and `utm.py export-go` prints the slug-to-URL map your handler reads. Handlers for common stacks are in `templates/snippets/`. Rules for the handler:

- Redirect with 302, so you can change the target later.
- Append the tags server-side, keep any query already on the target.
- Count the click in a server log or a table: slug, time, referrer host, user agent class. No cookie.
- Unknown slugs go to the home page, never to a 404.

## The 21 ways tags get lost, and how to catch each

| Where | What happens | How to catch it |
|---|---|---|
| Analytics behind a consent banner | analytics loads only after consent and the banner defaults to decline, so most visits are invisible | compare server or `/go/` landings with analytics sessions per day |
| Untagged or uncounted links | signups with no source | weekly share of signups with no source; source values not in the register |
| Ad URL fields | some platforms strip `?` from the URL field or append tags after a `#` | read back the served URL in the ad preview; post a `/go/` link instead |
| Redirects | CDN, host, shortener or bucket redirects drop the query by default (for example Cloudflare Bulk Redirects' `preserve_query_string` is off by default, developers.cloudflare.com, read 2026-12-07) | `check_links.py` on every link and short link |
| Hosts that rewrite values | some caching hosts replace `utm_*` values before your server sees them | log the raw query server-side and compare |
| Email clients and scanners | some mail apps strip known tracking parameters; security scanners click links first | send a seed test to several mail clients; expect inflated clicks |
| Private browsing | Safari's Link Tracking Protection removes click ids such as `gclid` and `fbclid` in private browsing and from Mail and Messages, and keeps UTMs (vendor test, ablecdp.com, 2026-08-23) | compare signups carrying a click id with the platform's own count |
| Script-written storage | Safari deletes script-written cookies and storage after 7 days without interaction (webkit.org, 2020-03-24) | set the attribution cookie from the server |
| Sign in with Google or GitHub | the callback returns `code` and `state`, not your landing query | split the no-source share by `signup_method`; carry the attribution id in `state` |
| Single-page apps | a router or login redirect rewrites the URL before the tag reads it | watch the first page view's URL in your analytics' live view |
| Cross-domain hops | site and app on different domains lose the visitor without a shared cookie or `_gl` parameter | your own domain showing up as a referrer |
| Auth or payment domains | `accounts.google.com` or a payment page credited as the source | add them as unwanted referrals |
| Case and typos | `LinkedIn` and `linkedin` counted apart | `utm.py lint`; weekly distinct-values check |
| Internal tags | your own campaign names appear mid-visit | grep built pages for own-domain links with `utm_` |
| Ad blockers | analytics requests blocked | weekly gap between analytics signups and database signups |
| In-app browsers | the ChatGPT app and others strip the referrer | a custom AI channel matched on source (see `link-scheme.md`) |
| Pixel and server events counted twice | platform conversions about double your signups | a shared event id; the platform's deduplication view |
| Server events sent without consent | conversions sent for visitors who declined | log the consent state on every event you send |
| Modeled data assumed | Google's consent-mode modeling needs 1,000 denied events a day for 7 days and 1,000 consenting daily users (support.google.com/analytics/answer/11161109, read 2026-12-07); small sites never qualify | treat declined visits as missing |
| Calendar and form tools | demo bookings arrive in the CRM with no source | make one test booking per channel |
| Link preview crawlers | platform clicks far above landings | compare platform clicks with `/go/` counts |

## Sign-in with Google, GitHub or SSO

The identity provider sends the visitor back with `code` and `state` only, and Google rejects redirect URIs with extra parameters. So:

1. Before redirecting to the provider, save the visitor's first and last touch: in the attribution cookie if consent allows, and always in a short server-side record keyed by a random attribution id.
2. Put that id inside `state`, next to the CSRF value: `state = "<csrf>.<attribution id>"`.
3. On the callback, check the CSRF part, look up the record by the id, and write the fields onto the account in the same transaction that creates it.

`scripts/attribution.py` implements this (`oauth_state`, `parse_oauth_state`), and its tests run a full sign-in through a simulated provider. Test every sign-in method you offer, not just email.

## X, LinkedIn and Reddit specifics

- X ads: the Website URL field has been seen to strip `?`, and the URL tracking builder appends parameters after any `#fragment`, where they are lost. Point X ads at a path with no fragment, or at a `/go/` link, and read back the served URL.
- LinkedIn ads: use LinkedIn's dynamic UTM parameters (campaign or account level) and remove any static UTM that duplicates one (Microsoft Learn, "Dynamic UTM tracking", updated 2026-08-17).
- Reddit ads: parameters are set per ad; there is no account or campaign default.
- Hacker News: whether it keeps query strings on submitted URLs is not documented. Post the clean URL and count by referrer.

Re-check these against each platform's current help pages before a paid launch; they change.
