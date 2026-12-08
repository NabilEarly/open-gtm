#!/usr/bin/env python3
"""Check that the pages AI reads still say your current facts, and that retired facts are gone.

Usage: facts_drift.py [--facts gtm/aeo/facts.md] [--listings gtm/launches/listings.csv]

The facts file has three tables: Current (fact, value), Retired (fact, old value, retired on) and
Pages (page URL, the current facts it must state, or "all"). Every listed page must contain each of
its current values and none of the retired ones. Listings from the launches skill's register are
checked for retired values only. Exit code 1 when anything has drifted.
"""
import argparse
import csv
import html
import os
import re
import sys
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (compatible; open-gtm-facts/0.1; +https://github.com/NabilEarly/open-gtm)"


def tables(text):
    out, section, lines = {}, "", text.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].startswith("## "):
            section = lines[i][3:].strip().lower().split(" ")[0]
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            header = [c.strip().lower() for c in lines[i].strip().strip("|").split("|")]
            rows, i = [], i + 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(dict(zip(header, [c.strip() for c in lines[i].strip().strip("|").split("|")])))
                i += 1
            out[section] = rows
            continue
        i += 1
    return out


def load(path):
    with open(path, encoding="utf-8") as f:
        t = tables(f.read())
    current = {r["fact"]: r["value"] for r in t.get("current", []) if r.get("fact")}
    retired = [(r["fact"], r.get("old value", "")) for r in t.get("retired", []) if r.get("old value")]
    pages = []
    for r in t.get("pages", []):
        names = list(current) if r.get("facts", "").strip().lower() == "all" else [x.strip() for x in r.get("facts", "").split(",") if x.strip()]
        pages.append((r.get("page", ""), names))
    return current, retired, pages


def page_text(url, fetch=None):
    if fetch:
        return fetch(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read(2_000_000).decode("utf-8", "replace")
    except (urllib.error.URLError, OSError) as e:
        return None
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    return normalize(html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def normalize(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def check(current, retired, pages, listings=(), fetch=None):
    findings = []
    for url, names in pages:
        text = page_text(url, fetch)
        if text is None:
            findings.append((url, "could not be read"))
            continue
        text = normalize(text)
        for name in names:
            value = current.get(name)
            if value is None:
                findings.append((url, f"lists unknown fact '{name}'"))
            elif normalize(value) not in text:
                findings.append((url, f"does not say {name}: {value}"))
        for name, old in retired:
            if normalize(old) in text:
                findings.append((url, f"still says the retired {name}: {old}"))
    for url in listings:
        text = page_text(url, fetch)
        if text is None:
            continue
        text = normalize(text)
        for name, old in retired:
            if normalize(old) in text:
                findings.append((url, f"listing still says the retired {name}: {old}"))
    return findings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--facts", default=os.path.join("gtm", "aeo", "facts.md"))
    ap.add_argument("--listings")
    args = ap.parse_args()
    current, retired, pages = load(args.facts)
    listings = []
    if args.listings and os.path.exists(args.listings):
        with open(args.listings, newline="", encoding="utf-8") as f:
            listings = [r["url"] for r in csv.DictReader(f) if r.get("url")]
    findings = check(current, retired, pages, listings)
    if not findings:
        print(f"{len(pages)} pages and {len(listings)} listings match the facts file")
        return
    for url, problem in findings:
        print(f"- {url}: {problem}")
    sys.exit(1)


if __name__ == "__main__":
    main()
