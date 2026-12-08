#!/usr/bin/env python3
"""Follow tagged links through every redirect and confirm the tags reach the landing page.

Usage:
  check_links.py <url> [<url> ...]
  check_links.py --register gtm/links.csv      every link in the register (its /go/ link if it has one)
Exit code 1 if any link loses its tags.
"""
import argparse
import csv
import sys
import urllib.error
import urllib.request
from urllib.parse import parse_qs, urljoin, urlparse

UA = "Mozilla/5.0 (compatible; open-gtm-linkcheck/0.1; +https://github.com/NabilEarly/open-gtm)"
REDIRECTS = (301, 302, 303, 307, 308)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def head_or_get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with OPENER.open(req, timeout=timeout) as r:
            return r.status, r.headers.get("Location")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location") if e.headers else None
    except (urllib.error.URLError, OSError) as e:
        return 0, str(e)


def tags_in(url):
    p = urlparse(url)
    q = {k: v[0] for k, v in parse_qs(p.query).items() if k.startswith("utm_")}
    after_hash = "utm_" in p.fragment
    return q, after_hash


def check(url, expect=None, max_hops=10):
    hops = []
    current = url
    for _ in range(max_hops):
        status, location = head_or_get(current)
        hops.append({"url": current, "status": status})
        if status in REDIRECTS and location:
            current = urljoin(current, location)
            continue
        break
    final = hops[-1]["url"]
    start_tags, start_hash = tags_in(url)
    expect = expect if expect is not None else start_tags
    final_tags, final_hash = tags_in(final)
    problems = []
    if hops[-1]["status"] != 200:
        problems.append(f"ends with status {hops[-1]['status']}")
    if start_hash or final_hash:
        problems.append("tags sit after a #: browsers never send them to the server and most analytics ignore them")
    missing = {k: v for k, v in expect.items() if final_tags.get(k) != v}
    if missing:
        lost_at = next((i for i, h in enumerate(hops) if any(tags_in(h["url"])[0].get(k) != v for k, v in missing.items())), None)
        where = hops[lost_at - 1]["url"] if lost_at else url
        problems.append(f"loses {', '.join(sorted(missing))} after {where}")
    if not expect and not start_hash:
        problems.append("the link carries no utm tags")
    return {"url": url, "final": final, "hops": hops, "ok": not problems, "problems": problems}


def from_register(path):
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if "clean URL" in (row.get("notes") or ""):
                continue
            expect = {k: row[k] for k in ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term") if row.get(k)}
            yield row.get("go_link") or row["url"], expect, row.get("id", "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--register")
    args = ap.parse_args()
    items = [(u, None, "") for u in args.urls]
    if args.register:
        items += list(from_register(args.register))
    if not items:
        sys.exit(__doc__)
    failed = 0
    for url, expect, rid in items:
        r = check(url, expect)
        label = f"{rid} " if rid else ""
        if r["ok"]:
            print(f"ok    {label}{url} ({len(r['hops'])} hops)")
        else:
            failed += 1
            print(f"FAIL  {label}{url}")
            for p in r["problems"]:
                print(f"      {p}")
            for h in r["hops"]:
                print(f"      {h['status']}  {h['url']}")
    print(f"\n{len(items) - failed} of {len(items)} links keep their tags")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
