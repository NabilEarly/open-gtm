#!/usr/bin/env python3
"""Can AI engines reach and read a site? Standard library only.

Usage: site_check.py https://example.com [--pricing /pricing] [--crawl 30] [--out gtm/aeo/site-check.json]

Checks robots.txt rules per crawler and key path, whether a CDN answers crawlers differently,
pages that are empty without JavaScript, prices as text, structured data, canonical, llms.txt,
honest sitemap dates, and a sample of sitemap pages for errors, noindex and thin content.
"""
import argparse
import collections
import json
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

BROWSER = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"
CRAWLERS = {
    "OAI-SearchBot": ("answers", "ChatGPT search"),
    "ChatGPT-User": ("answers", "ChatGPT opening a page for a user"),
    "Claude-SearchBot": ("answers", "Claude search"),
    "Claude-User": ("answers", "Claude opening a page for a user"),
    "PerplexityBot": ("answers", "Perplexity's index"),
    "Perplexity-User": ("answers", "Perplexity opening a page for a user"),
    "Googlebot": ("answers", "Google Search, AI Overviews and AI Mode"),
    "Bingbot": ("answers", "Bing, which also feeds Copilot and ChatGPT search"),
    "DuckAssistBot": ("answers", "DuckDuckGo's assistant"),
    "GPTBot": ("training", "OpenAI model training"),
    "ClaudeBot": ("training", "Anthropic model training"),
    "Google-Extended": ("training", "Google's use for Gemini"),
    "Applebot-Extended": ("training", "Apple model training"),
    "CCBot": ("training", "Common Crawl, used by many models"),
    "Meta-ExternalAgent": ("training", "Meta model training"),
}
UA_SAMPLES = {
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
    "ChatGPT-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot",
    "Claude-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +https://www.anthropic.com)",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
}
KEY_PATHS = ["/", "/pricing", "/docs/", "/blog/", "/compare/"]
PRIORITY = re.compile(r"pric|plan|compar|vs|altern|use-case|solution|product|feature|integrat|docs|guide|blog", re.I)
LATER = re.compile(r"terms|privacy|legal|cookie|careers|jobs|team|press|security\.txt", re.I)
PRICE = re.compile(r"(\$|€|£|USD|EUR|GBP)\s?\d|\d+\s?(/|per)\s?(mo|month|year|user|seat)", re.I)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text, self.skip, self.jsonld, self.in_jsonld = [], 0, [], False
        self.canonical = self.robots = self.title = None
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript", "template"):
            self.skip += 1
            self.in_jsonld = tag == "script" and (a.get("type") or "").lower() == "application/ld+json"
        if tag == "link" and (a.get("rel") or "").lower() == "canonical":
            self.canonical = a.get("href")
        if tag == "meta" and (a.get("name") or "").lower() == "robots":
            self.robots = (a.get("content") or "").lower()
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "template") and self.skip:
            self.skip -= 1
            self.in_jsonld = False
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_jsonld:
            self.jsonld.append(data)
        elif self.in_title:
            self.title = (self.title or "") + data
        elif not self.skip:
            self.text.append(data)

    def visible(self):
        return re.sub(r"\s+", " ", " ".join(self.text)).strip()

    def schema_types(self):
        types = []
        for block in self.jsonld:
            try:
                data = json.loads(block)
            except ValueError:
                types.append("(invalid JSON-LD)")
                continue
            stack = data if isinstance(data, list) else [data]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    t = node.get("@type")
                    types += t if isinstance(t, list) else [t] if t else []
                    stack += [v for v in node.values() if isinstance(v, (dict, list))]
                elif isinstance(node, list):
                    stack += node
        return sorted(set(map(str, types)))


def fetch(url, ua=BROWSER, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "text/html,application/xhtml+xml,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read(3_000_000).decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        e.close()
        return e.code, dict(e.headers or {}), "", url
    except (urllib.error.URLError, OSError):
        return 0, {}, "", url


def parse(html):
    p = Page()
    try:
        p.feed(html)
    except Exception:
        pass
    return p


def robots_groups(text):
    groups, agents, rules, rule_seen = [], [], [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if rule_seen:
                groups.append((agents, rules))
                agents, rules, rule_seen = [], [], False
            agents.append(value.lower())
        elif key in ("allow", "disallow") and agents:
            rules.append((key, value))
            rule_seen = True
    if agents:
        groups.append((agents, rules))
    return groups


def rule_matches(pattern, path):
    if not pattern:
        return False
    regex = "^" + re.escape(pattern).replace(r"\*", ".*")
    if regex.endswith(r"\$"):
        regex = regex[:-2] + "$"
    return re.match(regex, path) is not None


def allowed(groups, bot, path):
    bot = bot.lower()
    chosen = [rules for agents, rules in groups if any(a != "*" and bot.startswith(a) for a in agents)]
    if not chosen:
        chosen = [rules for agents, rules in groups if "*" in agents]
    rules = [r for group in chosen for r in group]
    best = None
    for kind, pattern in rules:
        if kind == "disallow" and pattern == "":
            continue
        if rule_matches(pattern, path):
            score = (len(pattern), kind == "allow")
            if best is None or score > best[0]:
                best = (score, kind)
    return best is None or best[1] == "allow"


def sitemap_urls(base, robots_text, limit=5000):
    urls, lastmods = [], []
    queue = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots_text) or [urljoin(base, "/sitemap.xml")]
    seen = set()
    while queue and len(urls) < limit and len(seen) < 20:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        status, _, body, _ = fetch(sm)
        if status != 200:
            continue
        if "<sitemapindex" in body:
            queue += re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body)
            continue
        for block in re.findall(r"<url>(.*?)</url>", body, re.S):
            loc = re.search(r"<loc>\s*([^<\s]+)\s*</loc>", block)
            if loc:
                urls.append(loc.group(1))
                lm = re.search(r"<lastmod>\s*([^<\s]+)\s*</lastmod>", block)
                lastmods.append(lm.group(1)[:10] if lm else None)
    return urls, lastmods, sorted(seen)


def crawl_order(urls):
    first = [u for u in urls if PRIORITY.search(urlparse(u).path) and not LATER.search(urlparse(u).path)]
    later = [u for u in urls if LATER.search(urlparse(u).path)]
    middle = [u for u in urls if u not in first and u not in later]
    sections = collections.OrderedDict()
    for u in first:
        sections.setdefault(urlparse(u).path.strip("/").split("/")[0], []).append(u)
    interleaved = []
    while any(sections.values()):
        for key in list(sections):
            if sections[key]:
                interleaved.append(sections[key].pop(0))
    return interleaved + middle + later


def check_page(url):
    status, headers, html, final = fetch(url)
    p = parse(html)
    text = p.visible()
    problems = []
    if status != 200:
        problems.append(f"status {status}")
    noindex = "noindex" in (p.robots or "") or "noindex" in str(headers.get("X-Robots-Tag", "")).lower()
    if noindex:
        problems.append("noindex")
    if status == 200 and not p.canonical:
        problems.append("no canonical")
    elif p.canonical and urljoin(final, p.canonical).rstrip("/") != final.split("#")[0].split("?")[0].rstrip("/"):
        problems.append(f"canonical points to {urljoin(final, p.canonical)}")
    if status == 200 and len(text) < 300:
        problems.append(f"only {len(text)} characters of text without JavaScript")
    return {"url": url, "status": status, "problems": problems, "text_chars": len(text)}


def run(site, pricing="/pricing", crawl=0):
    if not urlparse(site).scheme:
        site = "https://" + site
    status, headers, html, base = fetch(site)
    home = parse(html)
    r_status, _, robots, _ = fetch(urljoin(base, "/robots.txt"))
    robots = robots if r_status == 200 else ""
    groups = robots_groups(robots)
    blocked = {}
    for bot, (role, what) in CRAWLERS.items():
        paths = [p for p in KEY_PATHS if not allowed(groups, bot, p)]
        if paths:
            blocked[bot] = {"role": role, "what": what, "paths": paths}
    cdn = {}
    for bot, ua in UA_SAMPLES.items():
        s, _, _, _ = fetch(base, ua=ua)
        if s != status:
            cdn[bot] = s
    p_status, _, p_html, p_final = fetch(urljoin(base, pricing))
    p_page = parse(p_html)
    l_status, _, llms, _ = fetch(urljoin(base, "/llms.txt"))
    urls, lastmods, sitemaps = sitemap_urls(base, robots)
    dated = [d for d in lastmods if d]
    most_common = collections.Counter(dated).most_common(1)
    result = {
        "site": base,
        "status": status,
        "home_text_chars": len(home.visible()),
        "home_schema": home.schema_types(),
        "home_canonical": home.canonical,
        "robots_found": bool(robots),
        "blocked": blocked,
        "cdn_differs_for": cdn,
        "pricing": {"url": p_final, "status": p_status, "prices_as_text": bool(PRICE.search(p_page.visible())), "text_chars": len(p_page.visible())},
        "llms_txt": {"found": l_status == 200 and "<html" not in llms[:300].lower(), "links": len(re.findall(r"\]\((https?://[^)]+)\)", llms))},
        "sitemap": {"files": sitemaps, "urls": len(urls), "with_lastmod": len(dated),
                    "newest": max(dated) if dated else None,
                    "share_on_one_date": round(most_common[0][1] / len(dated), 2) if dated else None},
        "pages": [check_page(u) for u in crawl_order(urls)[:crawl]] if crawl else [],
    }
    result["problems"] = problems(result)
    return result


def problems(r):
    out = []
    if r["status"] != 200:
        out.append(f"The home page answered {r['status']}.")
    for bot, b in r["blocked"].items():
        if b["role"] == "answers":
            out.append(f"robots.txt blocks {bot} ({b['what']}) from {', '.join(b['paths'])}: that engine cannot read those pages when it answers.")
    for bot, s in r["cdn_differs_for"].items():
        out.append(f"The site answered {s} to a request that looked like {bot}, but {r['status']} to a browser: check the CDN or firewall bot settings (results from your own IP can differ from the real crawler's).")
    if r["home_text_chars"] < 300:
        out.append(f"The home page has only {r['home_text_chars']} characters of text before JavaScript runs; most AI crawlers do not run it.")
    if r["pricing"]["status"] == 200 and not r["pricing"]["prices_as_text"]:
        out.append("The pricing page has no prices in its text: AI will quote prices from other sites instead.")
    if not r["home_schema"]:
        out.append("No structured data on the home page (Organization and the product type help engines identify you).")
    if not r["home_canonical"]:
        out.append("The home page has no canonical link.")
    if not r["sitemap"]["urls"]:
        out.append("No sitemap found.")
    elif r["sitemap"]["share_on_one_date"] and r["sitemap"]["share_on_one_date"] > 0.8 and r["sitemap"]["with_lastmod"] > 20:
        out.append("Most sitemap dates are the same day: lastmod probably shows the build date, not when pages changed.")
    for p in r["pages"]:
        if p["problems"]:
            out.append(f"{p['url']}: {', '.join(p['problems'])}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site")
    ap.add_argument("--pricing", default="/pricing")
    ap.add_argument("--crawl", type=int, default=0)
    ap.add_argument("--out")
    args = ap.parse_args()
    r = run(args.site, args.pricing, args.crawl)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(r, f, indent=2)
    if r["status"] == 0:
        sys.exit(f"Could not reach {args.site}")
    print(f"{r['site']}: {len(r['problems'])} problems")
    for p in r["problems"]:
        print(f"- {p}")
    blocked_training = [b for b, v in r["blocked"].items() if v["role"] == "training"]
    if blocked_training:
        print(f"\nTraining crawlers blocked (your choice, not a problem for answers): {', '.join(blocked_training)}")


if __name__ == "__main__":
    main()
