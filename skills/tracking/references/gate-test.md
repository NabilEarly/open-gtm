# The gate test

Run it for each channel before the channel's first send, post, listing or dollar. When it passes, record it:

```bash
python3 <this skill>/scripts/gate.py pass <channel> --note "<what was tested>"
```

Every other skill runs `gate.py check <channel>` before it starts and stops if it is blocked. Re-run the test monthly (the gate blocks after 35 days) and whenever a link path, the sign-in flow, the consent banner or the signup form changes.

## 1. Before opening a browser

1. `utm.py lint`: every link uses the scheme, lowercase, no tags after a `#`.
2. No internal tags: search the built site for links to your own domain that carry `utm_`.
3. `check_links.py --register gtm/links.csv`: every link and `/go/` link keeps its tags through every redirect. Add one link with a `#fragment` to the test.
4. For ad platforms and social posts: paste the link into the composer and read back the served or preview URL.
5. Load the landing page with no consent given and list every request and cookie. For EU and UK visitors nothing non-essential may fire, and nothing may contradict the privacy policy.
6. If a pixel or conversion API is planned: confirm the privacy policy, banner and footer were changed first.

## 2. The click test

For the channel's link, in a clean browser profile each time:

| Run | Consent |
|---|---|
| Chrome | declined |
| Chrome | accepted |
| Safari or another WebKit browser | no interaction |
| With an ad blocker | accepted |
| Inside an in-app browser (LinkedIn or X app), where you can | any |

For each run:

1. Open the tagged link. After all redirects, the address bar still holds the tags, before any `#`.
2. Check storage: declined means nothing stored on the device; accepted means the attribution cookie holds first touch.
3. Visit two more pages, reload, open a new tab. Accepted: first touch is still there. Declined: the signup link still carries the attribution.
4. Sign up with a test account, `test+<channel>-<consent>-<browser>@<your domain>`, once with email and once with every sign-in method you offer (Google, GitHub, SSO, each OAuth client).
5. Answer "How did you hear about us?" with a marker such as `gate-test-<channel>`.

The founder may need to do the clicks where a sign-in is involved. Give them the list with the exact links; never sign in for them.

## 3. Check every system

1. **Database:** the test accounts hold the expected `ft_*`, `lt_*`, click ids, `signup_method`, self-reported marker and consent state.
2. **Analytics:** the visit's source, medium and campaign match, and `signed_up` carries the attribution properties. On declined runs, only cookieless counts or nothing, matching the policy.
3. **CRM:** contact and company exist with the source fields, not "offline" or the sign-in provider.
4. **Ad platform** (only where a pixel or conversion API is in scope): the platform's test-events view shows the event, deduplicated. Real click ids only come from real ad clicks, so the founder runs one smallest-budget live click per platform on desktop and phone, and you confirm the click id reached the account.
5. **Clean up:** flag or delete the test accounts so reports leave them out, and remove any test event codes.

## 4. Record the result

- Passed: `gate.py pass <channel> --note "email + google signup, declined and accepted, chrome and safari"`.
- Failed: `gate.py fail <channel> --note "<what broke and where>"`, then fix it and run the test again. Nothing in that channel runs meanwhile.

## Monitors between tests

- Daily: share of new accounts with no first-touch source. Alert above 30 percent.
- Weekly: source values not in the register; the gap between analytics signups and database signups; platform clicks against `/go/` counts.
