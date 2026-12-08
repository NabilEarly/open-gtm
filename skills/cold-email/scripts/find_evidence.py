#!/usr/bin/env python3
"""Find a public, dated fact that shows each company has your problem now. No evidence, no email.

Usage:
  find_evidence.py --companies companies.csv --signals gtm/cold-email/signals.json
                   [--people people.csv] [--state gtm/private/cold-email/evidence.json] [--drafts drafts.csv]

companies.csv has domain and name. signals.json says what to look for (see templates/signals.json):
pages and patterns, words in job posts, technologies in the page source, and optional commands you
write yourself for anything else (one JSON finding list on stdout). Each company is re-checked after
14 days. With people.csv (email, first_name, domain) it writes draft rows for the sheet's Drafts tab,
built on the strongest finding, with the second kept for the follow-up.
"""
import argparse
import csv
import datetime as dt
import html
import json
import os
import re
import shlex
import subprocess
import sys
import urllib.error
import urllib.request
from urllib.parse import urljoin

UA = "Mozilla/5.0 (compatible; open-gtm-evidence/0.1; +https://github.com/NabilEarly/open-gtm)"
RELATIVE = re.compile(r"\b(in|within) \d+ (days?|weeks?|months?)\b|\b(tomorrow|next week|yesterday)\b", re.I)
LINK = re.compile(r"https?://|www\.", re.I)


def fetch(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(1_500_000).decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        e.close()
        return e.code, "", url
    except (urllib.error.URLError, OSError):
        return 0, "", url


def text_of(raw):
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw))).strip()


def page_date(raw):
    m = re.search(r'(?:datePublished|dateModified|datePosted)"\s*:\s*"(\d{4}-\d{2}-\d{2})', raw) or \
        re.search(r'<time[^>]+datetime="(\d{4}-\d{2}-\d{2})', raw)
    return m.group(1) if m else None


def check_pages(base, spec, today, get):
    findings = []
    for rule in spec:
        status, raw, final = get(urljoin(base, rule["path"]))
        if status != 200:
            continue
        text = text_of(raw)
        present = re.search(rule["present"], text, re.I) if rule.get("present") else None
        if rule.get("present") and not present:
            continue
        if rule.get("absent") and re.search(rule["absent"], text, re.I):
            continue
        match = present.group(0) if present else ""
        findings.append({
            "kind": rule.get("kind", "page"),
            "fact": rule["fact"].replace("{match}", match),
            "source": final,
            "date": page_date(raw) or today,
            "dated_by": "page" if page_date(raw) else "checked",
            "strength": rule.get("strength", 2),
            "quote": quote_around(text, present) if present else "",
        })
    return findings


def quote_around(text, m, width=90):
    start = max(0, m.start() - width // 2)
    return text[start:start + width].strip()


def check_jobs(base, spec, today, get):
    for path in spec.get("paths", ["/careers", "/jobs"]):
        status, raw, final = get(urljoin(base, path))
        if status != 200:
            continue
        text = text_of(raw)
        for word in spec.get("keywords", []):
            m = re.search(r"\b" + re.escape(word) + r"\b", text, re.I)
            if m:
                return [{"kind": "job post", "fact": spec.get("fact", "is hiring for {match}").replace("{match}", m.group(0)),
                         "source": final, "date": page_date(raw) or today, "dated_by": "page" if page_date(raw) else "checked",
                         "strength": spec.get("strength", 3), "quote": quote_around(text, m)}]
    return []


def check_stack(base, spec, today, get):
    status, raw, final = get(base)
    if status != 200:
        return []
    out = []
    for name, rule in spec.items():
        if re.search(rule["pattern"], raw, re.I):
            out.append({"kind": "stack", "fact": rule["fact"], "source": final, "date": today, "dated_by": "checked",
                        "strength": rule.get("strength", 1), "quote": name})
    return out


def check_commands(domain, commands):
    out = []
    for cmd in commands:
        try:
            run = subprocess.run(shlex.split(cmd.replace("{domain}", domain)), capture_output=True, text=True, timeout=300)
            for f in json.loads(run.stdout or "[]"):
                if f.get("fact") and f.get("source") and f.get("date"):
                    out.append({"kind": f.get("kind", "custom"), "strength": f.get("strength", 2), "dated_by": "source", "quote": "", **f})
        except (subprocess.SubprocessError, ValueError, OSError) as e:
            print(f"{domain}: checker '{cmd}' failed: {e}", file=sys.stderr)
    return out


def rank(findings):
    return sorted(findings, key=lambda f: (f["strength"], f["dated_by"] == "page", f["date"]), reverse=True)


def find(domain, signals, today, get=fetch):
    base = f"https://{domain}/" if not domain.startswith("http") else domain
    findings = []
    findings += check_jobs(base, signals["jobs"], today, get) if signals.get("jobs") else []
    findings += check_pages(base, signals.get("pages", []), today, get)
    findings += check_stack(base, signals["stack"], today, get) if signals.get("stack") else []
    findings += check_commands(domain, signals.get("commands", []))
    findings = [f for f in rank(findings) if f["strength"] >= signals.get("min_strength", 2)]
    return findings[:2]


def draft(person, company, findings, signals, profile):
    best = findings[0]
    first = person.get("first_name") or "there"
    subject = signals.get("subject", "{company} {kind}").replace("{company}", company).replace("{kind}", best["kind"])
    fact = best["fact"][0].upper() + best["fact"][1:]
    body = "\n\n".join([
        f"Hey {first},",
        f"{company} {best['fact']} (as of {best['date']})." if not fact.startswith(company) else f"{fact} (as of {best['date']}).",
        profile["pitch"],
        signals.get("ask", "Want me to send you the details?"),
        profile["sender"],
    ])
    follow = (f"One more thing I noticed: {company} {findings[1]['fact']}. {signals.get('ask', '')}".strip()
              if len(findings) > 1 else signals.get("ask", "Still happy to send the details if useful."))
    evidence = f"Evidence: {best['fact']}, {best['source']}, {best['date']}"
    return {"Work email": person["email"], "Subject": subject, "Email 1": body, "Email 2 (follow-up)": follow, "Evidence": evidence}


def lint_draft(d):
    problems = []
    words = len(d["Email 1"].split())
    if words > 110:
        problems.append(f"{words} words (aim for about 70)")
    if RELATIVE.search(d["Email 1"]) or RELATIVE.search(d["Email 2 (follow-up)"]):
        problems.append("a relative date: write the date itself, drafts wait for approval")
    if LINK.search(d["Email 1"]):
        problems.append("a link in the first email")
    if not 2 <= len(d["Subject"].split()) <= 6:
        problems.append("subject should be 3 to 5 words")
    return problems


def run(companies, signals, state_path, today, people=(), profile=None, get=fetch, recheck_days=14):
    state = {}
    if os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as f:
            state = json.load(f)
    checked, skipped = 0, 0
    for c in companies:
        domain = c["domain"].strip().lower()
        prior = state.get(domain)
        if prior and (today - dt.date.fromisoformat(prior["checked"])).days < recheck_days:
            skipped += 1
            continue
        state[domain] = {"name": c.get("name", domain), "checked": today.isoformat(), "findings": find(domain, signals, today.isoformat(), get)}
        checked += 1
    os.makedirs(os.path.dirname(state_path) or ".", exist_ok=True)
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, sort_keys=True)
    drafts, no_evidence = [], []
    for p in people:
        entry = state.get(p["domain"].strip().lower())
        if not entry or not entry["findings"]:
            no_evidence.append(p["email"])
            continue
        d = draft(p, entry["name"], entry["findings"], signals, profile)
        d["problems"] = "; ".join(lint_draft(d))
        drafts.append(d)
    return {"checked": checked, "skipped_recent": skipped, "drafts": drafts, "no_evidence": no_evidence}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--companies", required=True)
    ap.add_argument("--signals", default=os.path.join("gtm", "cold-email", "signals.json"))
    ap.add_argument("--people")
    ap.add_argument("--state", default=os.path.join("gtm", "private", "cold-email", "evidence.json"))
    ap.add_argument("--drafts", default=os.path.join("gtm", "private", "cold-email", "drafts.csv"))
    ap.add_argument("--recheck-days", type=int, default=14)
    args = ap.parse_args()
    with open(args.signals, encoding="utf-8") as f:
        signals = json.load(f)
    with open(args.companies, newline="", encoding="utf-8") as f:
        companies = list(csv.DictReader(f))
    people = []
    if args.people:
        with open(args.people, newline="", encoding="utf-8") as f:
            people = list(csv.DictReader(f))
    profile = {"pitch": signals.get("pitch", ""), "sender": signals.get("sender_first_name", "")}
    if people and (not profile["pitch"] or not profile["sender"]):
        sys.exit("signals.json needs pitch and sender_first_name to draft emails")
    result = run(companies, signals, args.state, dt.date.today(), people, profile, recheck_days=args.recheck_days)
    if result["drafts"]:
        os.makedirs(os.path.dirname(args.drafts) or ".", exist_ok=True)
        with open(args.drafts, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["Work email", "Subject", "Email 1", "Email 2 (follow-up)", "Evidence", "problems"])
            w.writeheader()
            w.writerows(result["drafts"])
    print(f"checked {result['checked']} companies ({result['skipped_recent']} checked in the last {args.recheck_days} days), "
          f"{len(result['drafts'])} drafts, {len(result['no_evidence'])} people with no evidence (no email)")
    if result["drafts"]:
        print(f"drafts: {args.drafts}")


if __name__ == "__main__":
    main()
