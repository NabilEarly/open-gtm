# Compliance

A practical summary of rules for business-to-business email as read on 2026-12-07. It is not legal advice. The founder decides; ask counsel where the profile's regions or industry are unusual.

## On by default in the script

- An opt-out line in every email, honored at once: an opted-out person is never emailed again.
- A `List-Unsubscribe` header.
- The sender's real name and the company in every email, sent from the company's own domain.
- A postal address in every email. The script refuses to send without one unless `allowMissingPostalAddress` is set to `true`, which the founder does knowingly.
- Business contacts only, at work addresses the lead database marks as verified. Never personal addresses, never addresses guessed from a pattern.

## By region

| Region | What applies to B2B cold email |
|---|---|
| United States | The CAN-SPAM Act applies to commercial email, including B2B: no false or misleading header information or subject lines, a valid postal address, a clear way to opt out, opt-outs honored within 10 business days (Federal Trade Commission, "CAN-SPAM Act: A Compliance Guide for Business") |
| United Kingdom | Emailing a company's corporate address is allowed without prior consent under PECR, if you identify yourself and offer an opt-out; sole traders and some partnerships count as individuals and need consent. UK GDPR still applies to the person's data: rely on legitimate interests, write the assessment down, tell people where you got their details if they ask, and stop when they object (Information Commissioner's Office guidance) |
| European Union | GDPR applies, and national e-privacy rules differ: some countries require prior consent even for B2B email. Check each country you target before sending there |
| Canada | CASL requires consent. Implied consent can cover a business address that is published conspicuously, without a statement refusing email, when the message is relevant to the person's role. Include identification and an unsubscribe in every message |
| Australia | The Spam Act requires consent (inferred consent can come from a conspicuously published business address relevant to the role), sender identification and an unsubscribe |

Write the rule that applies to the profile's regions into the profile's Compliance section and into the prospecting prompt's compliance note.

## Records

Keep the evidence source and the date for every contact, and where the contact's details came from (the lead database and its id). That is what you show if someone asks why they were emailed.
