#!/usr/bin/env python3
"""What is already in place on a company's site, seen from outside. Standard library only.

Usage: quick_check.py https://example.com [--signup https://example.com/signup] [--out gtm/start/quick-check.json]
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import urljoin, urlparse, urlencode, parse_qs

UA = "Mozilla/5.0 (compatible; open-gtm-check/0.1; +https://github.com/NabilEarly/open-gtm)"
TEST_TAGS = {"utm_source": "open-gtm-check", "utm_medium": "referral", "utm_campaign": "start-check"}

ANALYTICS = {
    "Google Analytics 4": r"googletagmanager\.com/gtag/js\?id=G-|gtag\(\s*['\"]config['\"],\s*['\"]G-",
    "Google Tag Manager": r"googletagmanager\.com/gtm\.js|['\"]GTM-[A-Z0-9]{4,}['\"]",
    "PostHog": r"posthog\.init|posthog\.com/static/array\.js|i\.posthog\.com",
    "Plausible": r"plausible\.io/js",
    "Fathom": r"cdn\.usefathom\.com",
    "Simple Analytics": r"simpleanalyticscdn\.com",
    "Umami": r"/umami\.js|cloud\.umami\.is",
    "Matomo": r"matomo\.js|piwik\.js|_paq\.push",
    "Segment": r"cdn\.segment\.com",
    "Mixpanel": r"mixpanel\.init|cdn\.mxpnl\.com",
    "Amplitude": r"cdn\.amplitude\.com|amplitude\.init",
    "HubSpot": r"js\.hs-scripts\.com|js\.hs-analytics\.net",
    "Vercel Web Analytics": r"/_vercel/insights/script\.js",
    "Cloudflare Web Analytics": r"static\.cloudflareinsights\.com/beacon",
}
CONSENT = {
    "OneTrust": r"cdn\.cookielaw\.org|otSDKStub",
    "Cookiebot": r"consent\.cookiebot\.com",
    "CookieYes": r"cdn-cookieyes\.com",
    "Termly": r"app\.termly\.io",
    "Osano": r"cmp\.osano\.com",
    "iubenda": r"cdn\.iubenda\.com",
    "Usercentrics": r"usercentrics\.eu",
    "Google consent mode": r"gtag\(\s*['\"]consent['\"]\s*,\s*['\"]default['\"]",
}
PIXELS = {
    "Meta pixel": r"connect\.facebook\.net/[^\"']*/fbevents\.js|fbq\(\s*['\"]init",
    "LinkedIn Insight Tag": r"snap\.licdn\.com/li\.lms-analytics|_linkedin_partner_id",
    "Reddit pixel": r"redditstatic\.com/ads/pixel\.js|rdt\(\s*['\"]init",
    "X pixel": r"static\.ads-twitter\.com/uwt\.js|twq\(\s*['\"]config",
    "Google Ads tag": r"['\"]AW-\d{6,}",
    "Microsoft Advertising UET": r"bat\.bing\.com/bat\.js",
}
VERIFY = {
    "Google Search Console": r"name=[\"']google-site-verification",
    "Bing Webmaster Tools": r"name=[\"']msvalidate\.01",
}
SEARCH_BOTS = ["Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User"]
OTHER_BOTS = ["GPTBot", "ClaudeBot", "Google-Extended", "Applebot-Extended", "CCBot"]
SCRIPT = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.I | re.S)
GATED = re.compile(r"type=[\"']text/plain[\"']|data-cookieconsent|data-category=|data-consent|data-cookiecategory|data-cookieyes", re.I)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
    try:
        with OPENER.open(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read(2_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        body = e.read(200_000).decode("utf-8", "replace") if e.fp else ""
        return e.code, dict(e.headers or {}), body
    except (urllib.error.URLError, OSError) as e:
        return 0, {}, str(e)


def follow(url, max_hops=10):
    hops = []
    for _ in range(max_hops):
        status, headers, body = fetch(url)
        hops.append({"url": url, "status": status})
        location = headers.get("Location") or headers.get("location")
        if status in (301, 302, 303, 307, 308) and location:
            url = urljoin(url, location)
            continue
        return hops, status, body
    return hops, 0, ""


def find(patterns, text):
    return [name for name, pat in patterns.items() if re.search(pat, text, re.I)]


def consent_state(html, analytics, consent):
    if not analytics:
        return "no analytics found"
    gated = any(GATED.search(attrs) and find(ANALYTICS, attrs + body) for attrs, body in SCRIPT.findall(html))
    if gated:
        return "waits for consent"
    if analytics == ["Google Tag Manager"]:
        return "loads through Google Tag Manager: check in a clean browser"
    if consent:
        return "consent banner present: check in a clean browser whether analytics waits for it"
    return "loads without a consent banner"


def robots_rules(text):
    groups, agents, rules, last_was_rule = [], [], [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if last_was_rule:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value.lower())
            last_was_rule = False
        elif key in ("allow", "disallow"):
            rules.append((key, value))
            last_was_rule = True
    if agents:
        groups.append((agents, rules))
    return groups


def blocked_at_root(groups, bot):
    chosen = None
    for agents, rules in groups:
        if bot.lower() in agents:
            chosen = rules
            break
    if chosen is None:
        for agents, rules in groups:
            if "*" in agents:
                chosen = rules
                break
    if not chosen:
        return False
    disallow_root = any(k == "disallow" and v == "/" for k, v in chosen)
    allow_root = any(k == "allow" and v in ("/", "/*") for k, v in chosen)
    return disallow_root and not allow_root


def sitemap_summary(base, robots_text):
    urls = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots_text) or [urljoin(base, "/sitemap.xml")]
    status, _, body = fetch(urls[0])
    if status != 200 or "<" not in body:
        return {"url": urls[0], "found": False}
    if "<sitemapindex" in body:
        return {"url": urls[0], "found": True, "kind": "index", "sitemaps": len(re.findall(r"<loc>", body))}
    locs = len(re.findall(r"<loc>", body))
    return {"url": urls[0], "found": True, "kind": "urlset", "urls": locs, "with_lastmod": len(re.findall(r"<lastmod>", body))}


def tag_survival(url):
    parts = urlparse(url)
    query = parse_qs(parts.query)
    query.update({k: [v] for k, v in TEST_TAGS.items()})
    tagged = parts._replace(query=urlencode(query, doseq=True)).geturl()
    hops, status, _ = follow(tagged)
    final = urlparse(hops[-1]["url"])
    kept = parse_qs(final.query).get("utm_source") == [TEST_TAGS["utm_source"]]
    dropped_at = None
    if not kept:
        for i, hop in enumerate(hops):
            if parse_qs(urlparse(hop["url"]).query).get("utm_source") != [TEST_TAGS["utm_source"]]:
                dropped_at = i
                break
    return {"start": tagged, "hops": hops, "final_status": status, "kept": kept, "dropped_at_hop": dropped_at}


def check(site, signup=None):
    if not urlparse(site).scheme:
        site = "https://" + site
    hops, status, html = follow(site)
    base = hops[-1]["url"]
    analytics = find(ANALYTICS, html)
    consent = find(CONSENT, html)
    r_status, _, robots = fetch(urljoin(base, "/robots.txt"))
    robots = robots if r_status == 200 else ""
    groups = robots_rules(robots)
    l_status, l_headers, l_body = fetch(urljoin(base, "/llms.txt"))
    llms = l_status == 200 and "<html" not in l_body[:500].lower()
    result = {
        "site": site,
        "final_url": base,
        "status": status,
        "renders_in_browser_only": status == 200 and len(re.sub(r"<script.*?</script>|<[^>]+>|\s+", "", html, flags=re.S)) < 200,
        "analytics": analytics,
        "consent_tools": consent,
        "analytics_consent": consent_state(html, analytics, consent),
        "ad_pixels": find(PIXELS, html),
        "verification_tags": find(VERIFY, html),
        "robots_found": bool(robots),
        "search_bots_blocked": [b for b in SEARCH_BOTS if blocked_at_root(groups, b)],
        "other_bots_blocked": [b for b in OTHER_BOTS if blocked_at_root(groups, b)],
        "sitemap": sitemap_summary(base, robots),
        "llms_txt": llms,
    }
    result["tags"] = tag_survival(signup or base)
    return result


def todo(result):
    you, agent = [], []
    if result["status"] != 200:
        agent.append(f"The site answered {result['status']}: check it loads before anything else")
    if not result["analytics"]:
        agent.append("Add analytics (the tracking skill helps you pick one)")
    elif result["analytics_consent"] == "waits for consent":
        agent.append("Analytics waits for consent: most visits may be invisible. Review with the tracking skill")
    if result["ad_pixels"]:
        you.append("Ad pixels are on the site (" + ", ".join(result["ad_pixels"]) + "): confirm your privacy policy covers them")
    if "Google Search Console" not in result["verification_tags"]:
        you.append("If not verified yet: add the domain at https://search.google.com/search-console (3 min)")
    if "Bing Webmaster Tools" not in result["verification_tags"]:
        you.append("If not verified yet: import the site at https://www.bing.com/webmasters (2 min)")
    if result["search_bots_blocked"]:
        agent.append("robots.txt blocks " + ", ".join(result["search_bots_blocked"]) + ": these feed search and AI answers")
    if not result["sitemap"].get("found"):
        agent.append("Add a sitemap and list it in robots.txt")
    if not result["tags"]["kept"]:
        hop = result["tags"]["dropped_at_hop"]
        where = result["tags"]["hops"][hop - 1]["url"] if hop else result["tags"]["start"]
        agent.append(f"Tags are dropped after {where}: fix the redirect before any channel runs (tracking skill)")
    return you, agent


def report(result):
    yes = lambda b: "yes" if b else "no"
    rows = [
        ("Site", f"{result['final_url']} ({result['status']})"),
        ("Analytics", ", ".join(result["analytics"]) or "none found"),
        ("Analytics and consent", result["analytics_consent"]),
        ("Consent tool", ", ".join(result["consent_tools"]) or "none found"),
        ("Ad pixels", ", ".join(result["ad_pixels"]) or "none found"),
        ("Verification tags", ", ".join(result["verification_tags"]) or "none found (may be verified by DNS)"),
        ("Search and AI crawlers blocked", ", ".join(result["search_bots_blocked"]) or "none"),
        ("Training crawlers blocked", ", ".join(result["other_bots_blocked"]) or "none"),
        ("Sitemap", f"{result['sitemap']['url']}: " + (json.dumps({k: v for k, v in result['sitemap'].items() if k not in ('url', 'found')}) if result["sitemap"].get("found") else "not found")),
        ("llms.txt", yes(result["llms_txt"])),
        ("Tags survive the signup path", yes(result["tags"]["kept"]) + f" ({len(result['tags']['hops'])} hops)"),
    ]
    lines = ["| Check | Result |", "|---|---|"] + [f"| {a} | {b} |" for a, b in rows]
    if result["renders_in_browser_only"]:
        lines.append("\nThe page has almost no text before scripts run. Some checks may miss things a browser would see.")
    you, agent = todo(result)
    if you:
        lines += ["", "You"] + [f"- {t}" for t in you]
    if agent:
        lines += ["", "Agent"] + [f"- {t}" for t in agent]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site")
    ap.add_argument("--signup", help="the signup or demo URL to test tag survival on (default: the home page)")
    ap.add_argument("--out", help="write the full result as JSON here")
    args = ap.parse_args()
    result = check(args.site, args.signup)
    if args.out:
        import os
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
    print(report(result))
    if result["status"] == 0:
        sys.exit(2)


if __name__ == "__main__":
    main()
