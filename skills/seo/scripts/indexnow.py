#!/usr/bin/env python3
"""Send new, changed and removed sitemap URLs to IndexNow (Bing and the other engines that take part).

Usage: indexnow.py --site https://example.com [--sitemap URL] [--state gtm/seo/indexnow-state.json] [--dry-run]

The key comes from INDEXNOW_KEY (or --key) and must be served at <site>/<key>.txt. The state file
remembers every URL's lastmod, so each run sends only what changed. Removed URLs are sent once.
A 429 stops the run without saving, so the next run sends the same batch.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import urljoin, urlparse

ENDPOINT = "https://api.indexnow.org/indexnow"
BATCH = 10000
UA = "Mozilla/5.0 (compatible; open-gtm-indexnow/0.1; +https://github.com/NabilEarly/open-gtm)"


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read(20_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        e.close()
        return e.code, ""
    except (urllib.error.URLError, OSError):
        return 0, ""


def http_post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status
    except urllib.error.HTTPError as e:
        e.close()
        return e.code
    except (urllib.error.URLError, OSError):
        return 0


def sitemap_entries(sitemap, get):
    found, queue, seen = {}, [sitemap], set()
    host = urlparse(sitemap).netloc
    while queue:
        sm = queue.pop()
        if sm in seen or urlparse(sm).netloc != host:
            continue
        seen.add(sm)
        status, xml = get(sm)
        if status != 200:
            raise SystemExit(f"{sm} answered {status}; nothing sent")
        if "<sitemapindex" in xml:
            queue += re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)
            continue
        for block in re.findall(r"<url>(.*?)</url>", xml, re.S):
            loc = re.search(r"<loc>\s*([^<\s]+)\s*</loc>", block)
            lm = re.search(r"<lastmod>\s*([^<\s]+)\s*</lastmod>", block)
            if loc and urlparse(loc.group(1)).netloc == host:
                found[loc.group(1)] = lm.group(1) if lm else ""
    return found


def plan(current, state):
    known = state.get("urls", {})
    new = [u for u in current if u not in known]
    changed = [u for u in current if u in known and known[u] != current[u]]
    gone = [u for u in known if u not in current and u not in state.get("gone_sent", [])]
    return new, changed, gone


def run(site, key, sitemap, state_path, get=http_get, post=http_post, dry_run=False):
    site = site.rstrip("/")
    key_location = f"{site}/{key}.txt"
    status, body = get(key_location)
    if status != 200 or body.strip() != key:
        raise SystemExit(f"The key file {key_location} is not live (status {status}). Publish it first; nothing sent.")
    current = sitemap_entries(sitemap or urljoin(site + "/", "sitemap.xml"), get)
    state = {}
    if os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as f:
            state = json.load(f)
    new, changed, gone = plan(current, state)
    urls = new + changed + gone
    result = {"new": len(new), "changed": len(changed), "gone": len(gone), "sent": 0, "status": None}
    if dry_run or not urls:
        return result
    for i in range(0, len(urls), BATCH):
        batch = urls[i:i + BATCH]
        code = post(ENDPOINT, {"host": urlparse(site).netloc, "key": key, "keyLocation": key_location, "urlList": batch})
        result["status"] = code
        if code == 429:
            result["stopped"] = "429: too many requests; nothing recorded, the next run sends these again"
            return result
        if code not in (200, 202):
            raise SystemExit(f"IndexNow answered {code}; nothing recorded")
        result["sent"] += len(batch)
    state = {"urls": current, "gone_sent": sorted(set(state.get("gone_sent", [])) | set(gone))}
    state["gone_sent"] = [u for u in state["gone_sent"] if u not in current]
    os.makedirs(os.path.dirname(state_path) or ".", exist_ok=True)
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1, sort_keys=True)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--site", required=True)
    ap.add_argument("--key", default=os.environ.get("INDEXNOW_KEY", ""))
    ap.add_argument("--sitemap")
    ap.add_argument("--state", default=os.path.join("gtm", "seo", "indexnow-state.json"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not args.key:
        sys.exit("Set INDEXNOW_KEY (and serve it at <site>/<key>.txt) or pass --key.")
    print(json.dumps(run(args.site, args.key.strip(), args.sitemap, args.state, dry_run=args.dry_run), indent=2))


if __name__ == "__main__":
    main()
