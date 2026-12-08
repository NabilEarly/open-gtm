#!/usr/bin/env python3
"""Weekly table by first-touch source, from an export of your accounts.

Usage: report.py accounts.csv [--week-of 2026-12-07] [--days 7]

The CSV needs created_at and ft_source; it may also have ft_medium, activated_at, trial_at, paid_at,
demo_at, self_reported_category, email and is_test. Test accounts (is_test true, or a test+ address) are left out.
"""
import argparse
import collections
import csv
import datetime as dt
import sys

STAGES = [("activated_at", "Activated"), ("trial_at", "Trials"), ("demo_at", "Demos"), ("paid_at", "Paid")]


def parse_date(value):
    value = (value or "").strip()
    if not value:
        return None
    try:
        return dt.date.fromisoformat(value[:10])
    except ValueError:
        return None


def is_test(row):
    return (row.get("is_test") or "").lower() in ("1", "true", "yes") or "test+" in (row.get("email") or "").lower()


def weekly(rows, start, days=7):
    end = start + dt.timedelta(days=days)
    present = [s for s in STAGES if rows and s[0] in rows[0]]
    groups = collections.OrderedDict()
    self_reported = collections.Counter()
    total = no_source = 0
    for row in rows:
        created = parse_date(row.get("created_at"))
        if not created or not (start <= created < end) or is_test(row):
            continue
        total += 1
        source = (row.get("ft_source") or "").strip().lower()
        medium = (row.get("ft_medium") or "").strip().lower()
        key = f"{source} / {medium}" if source else "(no source)"
        if not source:
            no_source += 1
        g = groups.setdefault(key, collections.Counter())
        g["Signups"] += 1
        for col, label in present:
            if parse_date(row.get(col)):
                g[label] += 1
        self_reported[(row.get("self_reported_category") or "").strip().lower() or "(no answer)"] += 1
    return total, no_source, groups, self_reported, [label for _, label in present]


def render(start, days, total, no_source, groups, self_reported, labels):
    end = start + dt.timedelta(days=days - 1)
    cols = ["Signups"] + labels
    lines = [f"Week of {start.isoformat()} to {end.isoformat()}: {total} signups, "
             f"{(no_source / total * 100 if total else 0):.0f}% with no source", "",
             "| First touch | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for key, c in sorted(groups.items(), key=lambda kv: (-kv[1]["Signups"], kv[0])):
        lines.append(f"| {key} | " + " | ".join(str(c[x]) for x in cols) + " |")
    lines += ["", "| Self-reported | Signups |", "|---|---|"]
    for key, n in self_reported.most_common():
        lines.append(f"| {key} | {n} |")
    if total and no_source / total > 0.3:
        lines += ["", "More than 30% of signups have no source: something is dropping tags. Run the gate test again."]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--week-of", help="first day of the week (default: 7 days ago)")
    ap.add_argument("--days", type=int, default=7)
    args = ap.parse_args()
    start = dt.date.fromisoformat(args.week_of) if args.week_of else dt.date.today() - dt.timedelta(days=args.days)
    with open(args.csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if rows and ("created_at" not in rows[0] or "ft_source" not in rows[0]):
        sys.exit("The CSV needs created_at and ft_source columns.")
    print(render(start, args.days, *weekly(rows, start, args.days)))


if __name__ == "__main__":
    main()
