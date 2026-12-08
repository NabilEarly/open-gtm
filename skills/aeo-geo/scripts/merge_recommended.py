#!/usr/bin/env python3
"""Merge hand-filled recommendation lists into a run's results.json, with names normalized.

Usage: merge_recommended.py <run folder> <filled.json> [--aeo gtm/aeo]

filled.json maps "engine/question id" to a list of names in the order the answer recommends them,
or to {"recommended": [...], "label": "wrong-facts"}. Aliases and domains in brand.json become the
tracked name, so "Ledger Loop" and "ledgerloop.example" both count as Ledgerloop.
Run score_answers.py score <run folder> afterwards.
"""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score_answers import LABELS, canonical, load_brand  # noqa: E402


def merge(run, filled, aeo):
    _, entities, _ = load_brand(aeo)
    path = os.path.join(run, "results.json")
    with open(path, encoding="utf-8") as f:
        results = json.load(f)
    unknown_keys, untracked = [], collections.Counter()
    known = {e["name"] for e in entities}
    for key, value in filled.items():
        if key not in results["answers"]:
            unknown_keys.append(key)
            continue
        entry = value if isinstance(value, dict) else {"recommended": value}
        names, seen = [], set()
        for n in entry.get("recommended", []):
            c = canonical(n, entities)
            if c.lower() not in seen:
                seen.add(c.lower())
                names.append(c)
                if c not in known:
                    untracked[c] += 1
        results["answers"][key]["recommended"] = names
        if entry.get("label"):
            if entry["label"] not in LABELS:
                raise SystemExit(f"{key}: label must be one of {', '.join(LABELS)}")
            results["answers"][key]["label"] = entry["label"]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    return unknown_keys, untracked


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("filled")
    ap.add_argument("--aeo", default=os.path.join("gtm", "aeo"))
    args = ap.parse_args()
    with open(args.filled, encoding="utf-8") as f:
        filled = json.load(f)
    unknown_keys, untracked = merge(args.run, filled, args.aeo)
    print(f"merged {len(filled) - len(unknown_keys)} answers")
    if unknown_keys:
        print("no such answer in results.json: " + ", ".join(unknown_keys))
    if untracked:
        print("names not in brand.json: " + ", ".join(f"{n} ({c})" for n, c in untracked.most_common()))
    print(f"now run: score_answers.py score {args.run}")


if __name__ == "__main__":
    main()
