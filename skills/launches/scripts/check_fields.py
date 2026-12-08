#!/usr/bin/env python3
"""Check a launch or listing draft against a platform's field limits.

Usage: check_fields.py <draft.md> --platform producthunt [--limits templates/platform-limits.json] [--name Ledgerloop]

The draft has one "## field" heading per field, with the value under it. Topics are one per line.
Fails on a missing required field, a field over its limit, or the product name inside a field that
must not repeat it. Warns on live numbers or dates in static copy (listings freeze them).
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = [
    (re.compile(r"\b(19|20)\d{2}\b"), "a year"),
    (re.compile(r"\b\d[\d,.]*\s*\+?\s*(users|customers|teams|companies|downloads|stars|installs|agencies|members|signups)\b", re.I), "a count"),
    (re.compile(r"\b\d+(\.\d+)?\s?%"), "a percentage"),
    (re.compile(r"[$€£]\s?\d"), "a price"),
    (re.compile(r"\b(new|latest|just launched|this week|today)\b", re.I), "a word that goes stale"),
]


def parse(text):
    fields, current = {}, None
    for line in text.splitlines():
        m = re.match(r"^##\s+([\w ]+?)\s*$", line)
        if m:
            current = m.group(1).strip().lower().replace(" ", "_")
            fields[current] = []
        elif current:
            fields[current].append(line)
    return {k: "\n".join(v).strip() for k, v in fields.items()}


def check(fields, spec, name=None):
    errors, warnings = [], []
    for field, rules in spec["fields"].items():
        value = fields.get(field, "")
        if rules.get("required") and not value:
            errors.append(f"{field}: missing")
            continue
        if not value:
            continue
        if "max" in rules and len(value) > rules["max"]:
            errors.append(f"{field}: {len(value)} characters, the limit is {rules['max']}")
        if "max_items" in rules:
            items = [l for l in value.splitlines() if l.strip()]
            if len(items) > rules["max_items"]:
                errors.append(f"{field}: {len(items)} items, the limit is {rules['max_items']}")
        if rules.get("no_name") and name and name.lower() in value.lower():
            errors.append(f"{field}: must not repeat the product name")
        if rules.get("static"):
            for pattern, what in LIVE:
                if pattern.search(value):
                    warnings.append(f"{field}: contains {what} ({pattern.search(value).group(0)!r}); listings freeze it, and AI answers repeat it after it goes stale")
    unknown = [f for f in fields if f not in spec["fields"]]
    if unknown:
        warnings.append(f"fields this platform does not take: {', '.join(unknown)}")
    return errors, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("draft")
    ap.add_argument("--platform", required=True)
    ap.add_argument("--limits", default=os.path.join(HERE, "..", "templates", "platform-limits.json"))
    ap.add_argument("--name")
    args = ap.parse_args()
    with open(args.limits, encoding="utf-8") as f:
        limits = json.load(f)
    if args.platform not in limits:
        sys.exit(f"No limits for '{args.platform}'. Known: {', '.join(k for k in limits if not k.startswith('_'))}")
    spec = limits[args.platform]
    with open(args.draft, encoding="utf-8") as f:
        fields = parse(f.read())
    errors, warnings = check(fields, spec, args.name)
    print(f"{args.platform} limits as checked on {spec.get('checked', '?')} ({spec.get('source', '')})")
    for e in errors:
        print(f"ERROR {e}")
    for w in warnings:
        print(f"WARN  {w}")
    if not errors:
        print("fits")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
