#!/usr/bin/env python3
"""Check built pages or a live site for the SEO mistakes that quietly cost rankings.

Usage:
  seo_check.py dist --dir dist --site https://example.com [--revisions gtm/seo/page-revisions.json] [--today 2026-12-07]
  seo_check.py live --sitemap https://example.com/sitemap.xml [--limit 200] [--revisions ...]

Checks titles (present, at most 60 characters, unique), one h1, descriptions, canonical on indexable
pages, sitemap and pages agreeing both ways, lastmod present, honest and not in the future or before
its page kind's revision, the visible "Updated" date and dateModified matching lastmod, structured data
that parses and FAQ data that matches the page, and llms.txt links that resolve.
Exit code 1 when there are errors.
"""
import argparse
import collections
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

UA = "Mozilla/5.0 (compatible; open-gtm-seo/0.1; +https://github.com/NabilEarly/open-gtm)"
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                       "september", "october", "november", "december"], 1)}
UPDATED = re.compile(r"\b(?:updated|last updated)(?: on)?:?\s+(\d{4}-\d{2}-\d{2}|[A-Z][a-z]+ \d{1,2},? \d{4}|\d{1,2} [A-Z][a-z]+ \d{4})", re.I)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title, self.h1, self.description, self.canonical, self.robots = None, 0, None, None, ""
        self.og_image, self.jsonld, self.text = None, [], []
        self._in, self._skip = None, 0

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "title":
            self._in = "title"
            self.title = ""
        elif tag == "h1":
            self.h1 += 1
        elif tag == "meta":
            name = (a.get("name") or a.get("property") or "").lower()
            if name == "description":
                self.description = a.get("content", "")
            elif name == "robots":
                self.robots = a.get("content", "").lower()
            elif name == "og:image":
                self.og_image = a.get("content")
        elif tag == "link" and a.get("rel", "").lower() == "canonical":
            self.canonical = a.get("href")
        elif tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self._in = "jsonld"
            self.jsonld.append("")
        if tag in ("script", "style", "noscript", "template"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("title", "script"):
            self._in = None
        if tag in ("script", "style", "noscript", "template") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._in == "title":
            self.title += data
        elif self._in == "jsonld":
            self.jsonld[-1] += data
        elif not self._skip:
            self.text.append(data)

    def visible(self):
        return re.sub(r"\s+", " ", " ".join(self.text)).strip()


def parse(html):
    p = Page()
    try:
        p.feed(html)
    except Exception:
        pass
    return p


def to_date(value):
    value = (value or "").strip()
    try:
        return dt.date.fromisoformat(value[:10])
    except ValueError:
        pass
    m = re.match(r"([A-Za-z]+) (\d{1,2}),? (\d{4})$", value) or re.match(r"(\d{1,2}) ([A-Za-z]+) (\d{4})$", value)
    if m:
        a, b, year = m.groups()
        month, day = (a, b) if a.isalpha() else (b, a)
        if month.lower() in MONTHS:
            return dt.date(int(year), MONTHS[month.lower()], int(day))
    return None


def jsonld_nodes(blocks):
    nodes, errors = [], 0
    for b in blocks:
        try:
            data = json.loads(b)
        except ValueError:
            errors += 1
            continue
        stack = [data]
        while stack:
            n = stack.pop()
            if isinstance(n, dict):
                nodes.append(n)
                stack += [v for v in n.values() if isinstance(v, (dict, list))]
            elif isinstance(n, list):
                stack += n
    return nodes, errors


def faq_questions(nodes):
    for n in nodes:
        types = n.get("@type")
        if "FAQPage" in (types if isinstance(types, list) else [types]):
            return [q.get("name", "") for q in n.get("mainEntity", []) if isinstance(q, dict)]
    return None


def load_revisions(path):
    if not path or not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [(k["prefix"], k["kind"], to_date(k["date"])) for k in data.get("kinds", [])]


def revision_for(path, revisions):
    best = None
    for prefix, kind, date in revisions:
        if path.startswith(prefix) and (best is None or len(prefix) > len(best[0])):
            best = (prefix, kind, date)
    return best


def check_page(url, html, lastmod, revisions, today):
    p = parse(html)
    issues = []
    indexable = "noindex" not in p.robots
    title = (p.title or "").strip()
    if not title:
        issues.append(("error", "no title"))
    elif len(title) > 60:
        issues.append(("error", f"title is {len(title)} characters (max 60)"))
    if p.h1 != 1:
        issues.append(("error", f"{p.h1} h1 elements (want 1)"))
    if p.description is None:
        issues.append(("warn", "no meta description"))
    elif not 70 <= len(p.description) <= 160:
        issues.append(("warn", f"description is {len(p.description)} characters (want 70 to 160)"))
    if indexable and not p.canonical:
        issues.append(("error", "indexable page without a canonical"))
    nodes, bad = jsonld_nodes(p.jsonld)
    if bad:
        issues.append(("error", f"{bad} structured data block(s) do not parse"))
    text = p.visible()
    faq = faq_questions(nodes)
    if faq:
        positions = [text.find(q) for q in faq]
        missing = [q for q, i in zip(faq, positions) if i < 0]
        if missing:
            issues.append(("error", f"FAQ structured data asks questions the page does not show: {missing[0]!r}"))
        elif positions != sorted(positions):
            issues.append(("error", "FAQ structured data is in a different order from the page"))
    lm = to_date(lastmod) if lastmod else None
    if indexable and lastmod is not None:
        if lm is None:
            issues.append(("error", "sitemap entry has no valid lastmod"))
        else:
            if lm > today:
                issues.append(("error", f"lastmod {lm} is in the future"))
            rev = revision_for(urlparse(url).path, revisions)
            if rev and rev[2] and lm < rev[2]:
                issues.append(("error", f"lastmod {lm} is before the '{rev[1]}' revision of {rev[2]}"))
            shown = UPDATED.search(text)
            if shown and to_date(shown.group(1)) and to_date(shown.group(1)) != lm:
                issues.append(("error", f"page says updated {to_date(shown.group(1))} but lastmod is {lm}"))
            modified = next((to_date(n.get("dateModified")) for n in nodes if n.get("dateModified")), None)
            if modified and modified != lm:
                issues.append(("error", f"dateModified {modified} differs from lastmod {lm}"))
    return {"url": url, "title": title, "indexable": indexable, "canonical": p.canonical, "issues": issues}


def parse_sitemap(xml):
    if "<sitemapindex" in xml:
        return "index", re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)
    entries = []
    for block in re.findall(r"<url>(.*?)</url>", xml, re.S):
        loc = re.search(r"<loc>\s*([^<\s]+)\s*</loc>", block)
        lm = re.search(r"<lastmod>\s*([^<\s]+)\s*</lastmod>", block)
        if loc:
            entries.append((loc.group(1), lm.group(1) if lm else ""))
    return "urlset", entries


def site_wide(pages, entries, build_day=None):
    issues = []
    titles = collections.defaultdict(list)
    for p in pages:
        if p["indexable"] and p["title"]:
            titles[p["title"]].append(p["url"])
    for t, urls in titles.items():
        if len(urls) > 1:
            issues.append(("error", f"title used on {len(urls)} pages: {t!r} ({', '.join(urls[:3])})"))
    dates = [to_date(lm) for _, lm in entries if to_date(lm)]
    if len(dates) >= 20:
        top, count = collections.Counter(dates).most_common(1)[0]
        if count / len(dates) > 0.8:
            issues.append(("error", f"{count} of {len(dates)} sitemap dates are {top}: lastmod is following the build, not the content"))
    return issues


def local_path(dist, site, url):
    path = urlparse(url).path if url.startswith(("http://", "https://")) else url
    if site and url.startswith(("http://", "https://")) and urlparse(url).netloc != urlparse(site).netloc:
        return None
    rel = path.lstrip("/")
    candidates = [os.path.join(dist, rel), os.path.join(dist, rel, "index.html"), os.path.join(dist, rel + ".html")]
    return next((c for c in candidates if os.path.isfile(c)), None)


def check_dist(dist, site, revisions, today):
    report = {"pages": [], "site": []}
    entries, queue = [], ["sitemap.xml"]
    while queue:
        name = queue.pop()
        path = os.path.join(dist, name) if not name.startswith("http") else local_path(dist, site, name)
        if not path or not os.path.isfile(path):
            report["site"].append(("error", f"sitemap {name} not found in the build"))
            continue
        with open(path, encoding="utf-8") as f:
            kind, items = parse_sitemap(f.read())
        queue += items if kind == "index" else []
        entries += items if kind == "urlset" else []
    in_sitemap = {}
    for url, lm in entries:
        in_sitemap[urlparse(url).path.rstrip("/") or "/"] = lm
        fpath = local_path(dist, site, url)
        if not fpath:
            report["site"].append(("error", f"sitemap lists {url}, which is not a page in the build"))
            continue
        with open(fpath, encoding="utf-8", errors="replace") as f:
            page = check_page(url, f.read(), lm, revisions, today)
        if not page["indexable"]:
            page["issues"].append(("error", "noindex page is listed in the sitemap"))
        report["pages"].append(page)
    for root, _, files in os.walk(dist):
        for name in files:
            if not name.endswith(".html") or name == "404.html":
                continue
            rel = os.path.relpath(os.path.join(root, name), dist)
            urlpath = "/" + (rel[: -len("index.html")] if rel.endswith("index.html") else rel[:-5]).rstrip("/")
            key = urlpath.rstrip("/") or "/"
            if key in in_sitemap:
                continue
            with open(os.path.join(root, name), encoding="utf-8", errors="replace") as f:
                p = parse(f.read())
            if "noindex" not in p.robots and not (p.canonical and urlparse(urljoin(site or "", p.canonical)).path.rstrip("/") != key):
                report["site"].append(("error", f"{urlpath} is indexable but not in any sitemap"))
    llms = os.path.join(dist, "llms.txt")
    if os.path.isfile(llms):
        with open(llms, encoding="utf-8") as f:
            for link in re.findall(r"\]\(([^)\s]+)\)", f.read()):
                if (link.startswith("/") or (site and link.startswith(site))) and not local_path(dist, site, link):
                    report["site"].append(("error", f"llms.txt links to {link}, which is not in the build"))
    report["site"] += site_wide(report["pages"], entries)
    return report


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read(3_000_000).decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        e.close()
        return e.code, "", url
    except (urllib.error.URLError, OSError):
        return 0, "", url


def check_live(sitemap, revisions, today, limit=200):
    report = {"pages": [], "site": []}
    entries, queue, seen = [], [sitemap], set()
    while queue and len(seen) < 50:
        sm = queue.pop()
        if sm in seen:
            continue
        seen.add(sm)
        status, body, _ = fetch(sm)
        if status != 200:
            report["site"].append(("error", f"sitemap {sm} answered {status}"))
            continue
        kind, items = parse_sitemap(body)
        queue += items if kind == "index" else []
        entries += items if kind == "urlset" else []
    for url, lm in entries[:limit]:
        status, html, final = fetch(url)
        if status != 200:
            report["site"].append(("error", f"sitemap lists {url}, which answers {status}"))
            continue
        if final.rstrip("/") != url.rstrip("/"):
            report["site"].append(("warn", f"sitemap lists {url}, which redirects to {final}"))
        page = check_page(url, html, lm, revisions, today)
        if not page["indexable"]:
            page["issues"].append(("error", "noindex page is listed in the sitemap"))
        report["pages"].append(page)
    report["site"] += site_wide(report["pages"], entries)
    if len(entries) > limit:
        report["site"].append(("warn", f"checked {limit} of {len(entries)} sitemap URLs (raise --limit for more)"))
    return report


def summarize(report):
    lines, errors = [], 0
    for level, msg in report["site"]:
        errors += level == "error"
        lines.append(f"{level.upper():5} {msg}")
    for p in report["pages"]:
        for level, msg in p["issues"]:
            errors += level == "error"
            lines.append(f"{level.upper():5} {p['url']}: {msg}")
    lines.append(f"\n{len(report['pages'])} pages checked, {errors} errors")
    return "\n".join(lines), errors


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["dist", "live"])
    ap.add_argument("--dir", default="dist")
    ap.add_argument("--site", default="")
    ap.add_argument("--sitemap")
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--revisions")
    ap.add_argument("--today")
    args = ap.parse_args()
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    revisions = load_revisions(args.revisions)
    if args.mode == "dist":
        report = check_dist(args.dir, args.site.rstrip("/"), revisions, today)
    else:
        if not args.sitemap:
            sys.exit("live mode needs --sitemap")
        report = check_live(args.sitemap, revisions, today, args.limit)
    text, errors = summarize(report)
    print(text)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
