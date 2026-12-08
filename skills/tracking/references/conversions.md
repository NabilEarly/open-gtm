# Ad platform conversions

Only needed once the paid-ads skill's readiness check has passed and a platform is about to get money. Everything here needs the privacy policy change from `consent-and-pixels.md` first, and the founder's decision.

## The minimum, in order

1. **Before any pixel:** UTMs and click ids are captured onto the account (`source-capture.md`). This alone answers "which platform and which ad brought signups", by joining the account's `ft_*` fields to the platform's spend report on `utm_campaign` and `utm_content`. No policy change needed.
2. **Until a conversion signal exists, buy traffic, not conversions.** Use the traffic objective, turn audience expansion and "optimized targeting" off, and judge results in your own database. Without a conversion signal, platforms optimize for people who click, not people who sign up.
3. **When you want the platform to optimize:** one server-side "signup" conversion per platform, sent from your signup handler with the click id and a SHA-256 hash of the trimmed, lowercased email, only for visitors whose consent allows it, and deduplicated against the browser pixel by a shared event id.
4. **After about 30 conversions a month on one platform:** add an offline "qualified" or "paid" conversion from your CRM, uploaded at least weekly inside the platform's window.

## Per platform

Read each platform's current docs before you build; these paths change. As read on 2026-12-07:

| Platform | Server API | Match keys | Deduplication | Offline upload | Test with |
|---|---|---|---|---|---|
| Google Ads | Offline and enhanced conversions for leads moved to Google's Data Manager API; legacy Google Ads API uploads were blocked from 2026-06-15 for developer tokens not allowlisted (support.google.com/google-ads/answer/15713840) | `gclid`, `gbraid`, `wbraid`, hashed email and phone | order or transaction id | click-id uploads up to 90 days old, user-data uploads up to 63 days | Tag Assistant, conversion diagnostics |
| Meta | Conversions API | `fbc`, `fbp`, hashed email, external id, IP, user agent | same event name and event id within 48 hours | through the Conversions API | Events Manager test events with a `test_event_code` (remove it after) |
| LinkedIn | Conversions API | `li_fat_id` (sent as the first-party ads tracking id), hashed email | event id | CRM Sync with major CRMs, or the API | Campaign Manager data source status |
| X | Conversion API (needs Ads API access) | `twclid` (not hashed), hashed email or phone | same conversion id in pixel and API | through the API | Events Manager |
| Reddit | Conversions API | `click_id` from `rdt_cid`, hashed email, IP, user agent | conversion id and event name; standard events include `SignUp` and `Lead` | through the API | Reddit Pixel Helper, event testing |

## Budget floors, for sizing tests

LinkedIn: $10 a day per campaign and $100 lifetime on a new campaign (linkedin.com/help/lms/answer/a422101, read 2026-12-07). X: no minimum spend. Reddit: about $5 a day per ad group (third-party figure, not confirmed by Reddit).

## Who does what

The agent prepares: the event schema, the hashing code, the consent check, the deduplication id, and a filled checklist for the platform's set-up screens. The founder signs in, accepts the platform's terms, creates the pixel or API credentials and pastes them into the environment. The agent never types a key.
