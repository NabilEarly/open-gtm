#!/usr/bin/env python3
"""Warn when a page template changes without its kind's revision date moving.

Usage: revisions_guard.py [--revisions gtm/seo/page-revisions.json] [--range origin/main..HEAD] [--strict]

page-revisions.json lists page kinds: a URL prefix, a revision date, why it moved, and the template
files that decide what those pages say. When one of those files changes in the range and the kind's
date did not, every page of that kind still claims its old lastmod although what it says changed.
"""
import argparse
import datetime as dt
import fnmatch
import json
import os
import subprocess
import sys


def changed_files(rng):
    out = subprocess.run(["git", "diff", "--name-only", rng], capture_output=True, text=True)
    if out.returncode != 0:
        return None
    return [l for l in out.stdout.splitlines() if l]


def old_revisions(rng, path):
    base = rng.split("..")[0]
    out = subprocess.run(["git", "show", f"{base}:{path}"], capture_output=True, text=True)
    if out.returncode != 0:
        return {}
    try:
        return {k["kind"]: k["date"] for k in json.loads(out.stdout).get("kinds", [])}
    except ValueError:
        return {}


def findings(kinds, files, before, today):
    out = []
    for k in kinds:
        try:
            date = dt.date.fromisoformat(k["date"])
        except (KeyError, ValueError):
            out.append(f"kind '{k.get('kind')}' has no valid date")
            continue
        if date > today:
            out.append(f"kind '{k['kind']}' is dated {date}, in the future")
        touched = [f for f in files if any(fnmatch.fnmatch(f, g) for g in k.get("templates", []))]
        if touched and before.get(k["kind"]) == k["date"]:
            out.append(f"{', '.join(touched[:3])} changed but the '{k['kind']}' revision is still {k['date']}. "
                       "If what those pages say changed, move the date and say why; a change in looks alone is not a reason.")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--revisions", default=os.path.join("gtm", "seo", "page-revisions.json"))
    ap.add_argument("--range", default="origin/main..HEAD")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    if not os.path.exists(args.revisions):
        return
    with open(args.revisions, encoding="utf-8") as f:
        kinds = json.load(f).get("kinds", [])
    files = changed_files(args.range)
    if files is None:
        print(f"revisions guard: could not diff {args.range}; skipped")
        return
    problems = findings(kinds, files, old_revisions(args.range, args.revisions), dt.date.today())
    for p in problems:
        print(f"revisions guard: {p}")
    if problems and args.strict:
        sys.exit(1)


if __name__ == "__main__":
    main()
