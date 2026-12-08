#!/usr/bin/env python3
"""Keep every listing true: what is listed where, who holds the login, and when it was last checked.

Usage:
  listings.py check [--register gtm/launches/listings.csv] [--days 30] [--facts gtm/aeo/facts.md]
  listings.py touch <id> [--register ...]

The register has one row per listing: id, platform, url, status, login_owner, listed_on, last_checked,
description (the text as it stands on the listing), notes. `check` flags listings not checked in --days,
pending listings, descriptions with live numbers or dates, and descriptions that carry a retired value
from the canonical facts file. Update every listing the same day pricing or the product changes.
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_fields import LIVE  # noqa: E402

FIELDS = ["id", "platform", "url", "status", "login_owner", "listed_on", "last_checked", "description", "notes"]


def read(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in FIELDS} for r in rows)


def retired_values(facts_path):
    if not facts_path or not os.path.exists(facts_path):
        return []
    with open(facts_path, encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"## Retired\s*\n(.*?)(\n## |\Z)", text, re.S)
    if not m:
        return []
    out = []
    for line in m.group(1).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[1] and not set(cells[1]) <= set("-: ") and cells[1].lower() != "old value":
            out.append(cells[1])
    return out


def check(rows, today, days=30, retired=()):
    findings = []
    for r in rows:
        rid = r.get("id") or r.get("url")
        if r.get("status", "").lower() in ("pending", "submitted", "in review"):
            findings.append((rid, f"still {r['status']} since {r.get('listed_on') or 'unknown'}: check whether it went live"))
        try:
            last = dt.date.fromisoformat(r.get("last_checked", ""))
            if (today - last).days > days:
                findings.append((rid, f"last checked {last}, more than {days} days ago"))
        except ValueError:
            findings.append((rid, "never checked"))
        desc = r.get("description", "")
        for pattern, what in LIVE:
            if pattern.search(desc):
                findings.append((rid, f"description contains {what} ({pattern.search(desc).group(0)!r})"))
        for old in retired:
            if old.lower() in desc.lower():
                findings.append((rid, f"description still says the retired value {old!r}"))
        if not r.get("login_owner"):
            findings.append((rid, "no login owner recorded"))
    return findings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["check", "touch"])
    ap.add_argument("id", nargs="?")
    ap.add_argument("--register", default=os.path.join("gtm", "launches", "listings.csv"))
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--facts", default=os.path.join("gtm", "aeo", "facts.md"))
    args = ap.parse_args()
    rows = read(args.register)
    if args.command == "touch":
        hit = [r for r in rows if r["id"] == args.id]
        if not hit:
            sys.exit(f"No listing with id {args.id}")
        hit[0]["last_checked"] = dt.date.today().isoformat()
        write(args.register, rows)
        print(f"{args.id} checked today")
        return
    findings = check(rows, dt.date.today(), args.days, retired_values(args.facts))
    for rid, problem in findings:
        print(f"- {rid}: {problem}")
    print(f"{len(rows)} listings, {len(findings)} things to fix")
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()
