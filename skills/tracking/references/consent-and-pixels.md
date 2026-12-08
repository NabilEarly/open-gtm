# Consent and pixels

A summary of regulator and law-firm guidance as read on 2026-12-07. It is not legal advice; anything that decides whether you may run a pixel is the founder's decision, with counsel where needed.

## By region

| Region | Analytics | Ad pixels and conversion APIs |
|---|---|---|
| EU | Anything stored on or read from a device that is not strictly necessary needs prior opt-in, and withdrawing must be as easy as giving. Narrow national exemptions exist for first-party audience measurement (for example France's CNIL, guidance of 2025-07-04), and most large analytics products do not qualify. A proposed change to move cookie rules into the GDPR was still in the legislative process on 2026-10-23 | opt-in first |
| UK | Since the Data (Use and Access) Act 2025, storage used only to collect statistics about your own service, to improve it, needs no consent but must offer a simple, free opt-out. The exception does not apply if the same tool serves any other purpose, such as advertising (ICO guidance on storage and access technologies, updated 2026-04-29) | opt-in first |
| US | No general prior-consent rule. About 20 state privacy laws give opt-out rights for "sale", "sharing" and targeted advertising, and about 12 require honoring Global Privacy Control (trackers from Baker Hostetler, Q1 2026, and others). In California, third-party ad pixels used for cross-context advertising count as "sharing": a "Do Not Sell or Share My Personal Information" link, honoring opt-outs and Global Privacy Control, and from 2026-01-01 a documented risk assessment, for businesses the law applies to | notice, opt-out, Global Privacy Control |

## What a decline-by-default banner does to the numbers

If analytics loads only after consent and the banner defaults to decline, everyone who declines or ignores it is invisible to analytics. Google's consent-mode modeling would fill the gap only at volumes small B2B sites do not reach. So:

- Carry attribution in the URL and store it on the account (`source-capture.md`). It does not depend on the banner.
- Count landings without cookies: `/go/` redirect counts, server logs, or a cookieless analytics mode.
- Check whether your banner is required everywhere you show it. Showing it only where the law requires it is common practice; whether that fits your obligations is a question for counsel.

## Server-side events still need consent

Server-side tagging and conversion APIs do not pass through the cookie banner, so your server must check the visitor's stored consent before it sends anything to an ad platform. Log the consent state with every event you send.

## Change the privacy policy first

Before the first ad pixel, conversion tag or conversion API call, the privacy policy must change if any of these is true:

1. It promises no advertising networks, no sharing, or no tracking across sites.
2. You will send identifiers (click ids, hashed emails, IP addresses) to an ad platform. Name each platform, the purpose, the data and the opt-out; add the "Do Not Sell or Share" link and honor Global Privacy Control where California's law applies to you; gate EU and UK visitors on consent.
3. It says you will tell users before adding processors or making material changes. Then tell them first.

Platform terms also require notice: Meta's Business Tools Terms and X's conversion tracking policy both require notice to visitors about third-party collection, and X's terms cover its Conversion API as well as its pixel (read 2026-12-07).

**The agent never adds a pixel and never edits the privacy policy.** It prepares the change for the founder with `templates/privacy-change.md`: what would be added, which platforms, which data, which regions get which treatment, and the exact paragraphs to review. The founder decides and publishes.
