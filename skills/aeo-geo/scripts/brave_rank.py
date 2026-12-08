#!/usr/bin/env python3
"""Where your site ranks in Brave Search for your buyer questions. Claude's web search draws on Brave,
so a page can rank on Google and still be invisible to Claude.

Usage: brave_rank.py [--aeo gtm/aeo] [--ids q01,q02] [--log gtm/aeo/brave-ranks.csv]

Needs BRAVE_API_KEY (Brave Search API). Without it, the script prints the questions so you can check
them by hand at search.brave.com. Appends one row per question to the log, so months compare.
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score_answers import host, load_brand, load_questions, owns  # noqa: E402

API = "https://api.search.brave.com/res/v1/web/search"


def search(query, key, get=None):
    if get:
        return get(query)
    req = urllib.request.Request(f"{API}?{urlencode({'q': query, 'count': 10})}",
                                 headers={"X-Subscription-Token": key, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode())
    return [x.get("url", "") for x in (data.get("web") or {}).get("results", [])]


def rank(urls, domain):
    for i, u in enumerate(urls, 1):
        if owns(host(u), domain):
            return i
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aeo", default=os.path.join("gtm", "aeo"))
    ap.add_argument("--ids")
    ap.add_argument("--log", default=os.path.join("gtm", "aeo", "brave-ranks.csv"))
    args = ap.parse_args()
    brand, entities, _ = load_brand(args.aeo)
    own = next(e for e in entities if e["own"])
    questions = {k: v for k, v in load_questions(args.aeo).items() if k.startswith("q")}
    if args.ids:
        questions = {k: v for k, v in questions.items() if k in args.ids.split(",")}
    key = os.environ.get("BRAVE_API_KEY", "").strip()
    if not key:
        print("BRAVE_API_KEY is not set. Check these by hand at https://search.brave.com and note your rank in the top 10:")
        for k, q in questions.items():
            print(f"  {k}  {q['question']}")
        return
    today = dt.date.today().isoformat()
    new = not os.path.exists(args.log)
    with open(args.log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "id", "question", "rank", "first_result"])
        for k, q in questions.items():
            try:
                urls = search(q["question"], key)
            except (urllib.error.URLError, OSError) as e:
                print(f"{k}: failed ({e}); stopping")
                break
            r = rank(urls, own["domain"])
            w.writerow([today, k, q["question"], r or "", host(urls[0]) if urls else ""])
            print(f"{k}  {'#' + str(r) if r else 'not in top 10':>14}  {q['question']}")
            time.sleep(1.1)


if __name__ == "__main__":
    main()
