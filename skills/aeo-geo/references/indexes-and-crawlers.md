# Each engine reads a different index

Ranking on Google does not make you visible everywhere. Each assistant searches its own index or a partner's, so check and feed each one.

| Engine | Where its web answers come from | How to check you are there | How to feed it |
|---|---|---|---|
| Claude | Brave Search's index | `scripts/brave_rank.py` (needs `BRAVE_API_KEY`), or search your buyer questions at search.brave.com by hand | Brave has no webmaster console; submit key pages at search.brave.com/submit-url (pointed to by Brave's community moderators, read 2026-12-07). Pages that rank in Brave for your questions are the ones Claude can cite |
| Copilot, and ChatGPT search in part | Bing's index | Bing Webmaster Tools: indexed pages, and its AI performance report where your account has it | Verify the site in Bing Webmaster Tools, submit the sitemap, and send new and changed URLs with IndexNow (seo skill: `indexnow.py`). IndexNow reaches Bing and other participating engines; Google does not take part (indexnow.org, read 2026-12-07) |
| Google AI Overviews and AI Mode, Gemini | Google's index | Search Console: is the page indexed, and does it appear for the question | Search Console sitemap and, for a handful of key pages, "Request indexing" |
| Perplexity | its own crawler plus partners | Ask Perplexity the question; check `PerplexityBot` is allowed | Allow its crawlers; be on the pages it already cites |

What this means in practice:

- A page can rank on Google and still be invisible to Claude, because Brave ranks forums, video and small single-purpose pages differently. Check Brave with the buyer's exact words every month (`brave_rank.py` keeps a log so months compare).
- Submitting a page is a request, not a guarantee, on every engine.

## Crawler access

`scripts/site_check.py <site> --crawl 30` checks robots.txt rules per crawler and per key path, and whether the CDN answers a crawler differently from a browser.

- **Crawlers that fetch pages when an engine answers** (`OAI-SearchBot`, `ChatGPT-User`, `Claude-SearchBot`, `Claude-User`, `PerplexityBot`, `Perplexity-User`, `Googlebot`, `Bingbot`, `DuckAssistBot`): blocking one means that engine cannot read the page when it answers. Allow them.
- **Training crawlers** (`GPTBot`, `ClaudeBot`, `Google-Extended`, `Applebot-Extended`, `CCBot`, `Meta-ExternalAgent`): blocking them is the founder's choice. Models that never trained on your pages know less about you from memory.
- **A CDN or firewall** that blocks crawlers by user agent overrides a permissive robots.txt. The script fakes the user agent from your own address, and real crawlers are verified by address, so confirm in the CDN's bot logs before changing anything.
- **Pages empty without JavaScript:** most AI crawlers do not run it. Render marketing, pricing, comparison and docs pages on the server or at build time.

## Server logs

If you can read access logs (or your host's log view), count crawler fetches per page for the last 30 days:

```bash
grep -Eio "OAI-SearchBot|ChatGPT-User|Claude-SearchBot|Claude-User|PerplexityBot|Perplexity-User|bingbot|Googlebot|DuckAssistBot" access.log | sort | uniq -c | sort -rn
```

Pages no crawler fetches cannot be cited. Fetches by the "-User" crawlers mean a person just asked an assistant something and it opened your page: those are the pages being answered from right now. User agents can be faked; for a firm count, check addresses against each vendor's published ranges.
