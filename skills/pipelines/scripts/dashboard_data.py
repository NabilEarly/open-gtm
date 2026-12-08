#!/usr/bin/env python3
"""Gather what the other skills already wrote into one data file for the dashboard.

Usage: dashboard_data.py [--gtm gtm] [--accounts <export.csv>] [--out gtm/private/dashboard/data/data.json] [--today YYYY-MM-DD]

Reads, when they exist: gtm/profile.md (company, channels and gates, holds), gtm/aeo/brand.json and the
weekly panel files gtm/aeo/panel/<monday>.jsonl, the monthly app re-checks gtm/aeo/runs/*-monthly/results.json,
gtm/aeo/brave-ranks.csv, the Search Console reports gtm/seo/search-console/<date>.md, an accounts export
with created_at and ft_source (default: the newest gtm/private/scoreboard/accounts-*.csv), and the run
records in gtm/private/runs/. Nothing is fetched and nothing is estimated: a section with no source says
so. Only counts leave the private folder, never a row of the export.
"""
import argparse
import collections
import csv
import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "start", "scripts"))
import gtm_profile  # noqa: E402

ENGINES = {"openai": "ChatGPT", "anthropic": "Claude", "perplexity": "Perplexity", "gemini": "Gemini"}
GATE_DAYS = 35
SC_METRICS = {
    "indexed": "indexed", "not indexed": "not_indexed", "discovered, not indexed": "discovered",
    "crawled, not indexed": "crawled", "clicks (7 days)": "clicks", "impressions (7 days)": "impressions",
    "average position (7 days)": "position",
}


def missing(why):
    return {"available": False, "why": why}


def number(text):
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?", text or "")
    if not m:
        return None
    value = float(m.group(0).replace(",", ""))
    return int(value) if value.is_integer() else value


def monday(day):
    return day - dt.timedelta(days=day.weekday())


def date_in(name):
    m = re.search(r"(\d{4}-\d\d-\d\d)", name)
    return m.group(1) if m else None


def tally(rows):
    judged = [r for r in rows if r.get("recommended") is not None]
    return {
        "answers": len(rows),
        "judged": len(judged),
        "named": sum(1 for r in rows if r.get("own_named")),
        "cited": sum(1 for r in rows if r.get("own_cited")),
        "pulled": sum(1 for r in rows if r.get("own_retrieved")),
        "recommended": sum(1 for r in judged if r.get("own_position")),
        "first": sum(1 for r in judged if r.get("own_position") == 1),
    }


def read_panel_week(path):
    latest = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if row.get("error"):
                continue
            latest[(row["engine"], row["key"])] = row
    return list(latest.values())


def ai_section(gtm):
    aeo = os.path.join(gtm, "aeo")
    files = sorted(glob.glob(os.path.join(aeo, "panel", "*.jsonl")))
    if not files:
        return missing("no weekly panel yet: the aeo-panel-weekly recipe writes gtm/aeo/panel/<monday>.jsonl")
    own = ""
    brand_path = os.path.join(aeo, "brand.json")
    if os.path.exists(brand_path):
        with open(brand_path, encoding="utf-8") as f:
            own = json.load(f).get("brand", "")
    weeks = []
    for path in files[-12:]:
        rows = read_panel_week(path)
        if not rows:
            continue
        engines = {}
        for engine in sorted({r["engine"] for r in rows}):
            engines[engine] = tally([r for r in rows if r["engine"] == engine])
        weeks.append({"week": date_in(os.path.basename(path)) or os.path.basename(path)[:-6],
                      "total": tally(rows), "engines": engines,
                      "cost_usd": round(sum(r.get("cost_usd") or 0 for r in rows), 2), "rows": rows})
    if not weeks:
        return missing("the panel files hold no answered rows yet")
    latest = weeks[-1]
    rows = latest.pop("rows")
    for w in weeks[:-1]:
        w.pop("rows")
    questions = collections.OrderedDict()
    instead = collections.Counter()
    voices = collections.Counter()
    for r in sorted(rows, key=lambda r: r["key"]):
        q = questions.setdefault(r["key"], {"key": r["key"], "question": r.get("question", ""), "engines": {}, "instead": collections.Counter()})
        q["engines"][r["engine"]] = {"named": bool(r.get("own_named")), "cited": bool(r.get("own_cited")),
                                     "recommended": bool(r.get("own_position")), "position": r.get("own_position"),
                                     "judged": r.get("recommended") is not None}
        names = r.get("recommended") or []
        voices.update(names)
        others = [n for n in names if n != own]
        if not r.get("own_position"):
            instead.update(others[:3])
        q["instead"].update(others[:3])
    question_list = []
    for q in questions.values():
        judged = [e for e in q["engines"].values() if e["judged"]]
        question_list.append({
            "key": q["key"], "question": q["question"], "engines": q["engines"],
            "recommended_by": sum(1 for e in judged if e["recommended"]), "judged_by": len(judged),
            "instead": [n for n, _ in q["instead"].most_common(3)],
        })
    total_voice = sum(voices.values())
    return {
        "available": True,
        "own": own,
        "source": "gtm/aeo/panel/%s.jsonl, asked through each engine's API with web search on" % latest["week"],
        "read": latest["week"],
        "engine_names": {e: ENGINES.get(e, e) for e in latest["engines"]},
        "weeks": weeks,
        "questions": question_list,
        "instead": [{"name": n, "count": c} for n, c in instead.most_common(6)],
        "share_of_voice": [{"name": n, "count": c, "share": round(c / total_voice, 3)} for n, c in voices.most_common(6)] if total_voice else [],
        "open_ground": sum(1 for r in rows if r.get("recommended") == []),
    }


def apps_section(gtm):
    runs = sorted(glob.glob(os.path.join(gtm, "aeo", "runs", "*-monthly*", "results.json")))
    if not runs:
        return missing("no monthly app re-check yet: the aeo-recheck-monthly recipe writes gtm/aeo/runs/<month>-monthly/")
    out = []
    for path in runs[-6:]:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        groups = (data.get("summary") or {}).get("groups", {})
        engines = {}
        for name, g in groups.items():
            if name.startswith("engine:") and g.get("recommended"):
                engines[name[7:]] = {"recommended": g["recommended"]["yes"], "of": g["recommended"]["of"]}
        out.append({"run": os.path.basename(os.path.dirname(path)), "scored": data.get("scored", ""), "engines": engines})
    return {"available": True, "source": "gtm/aeo/runs/%s/results.json" % out[-1]["run"], "read": out[-1]["scored"], "runs": out}


def brave_section(gtm):
    path = os.path.join(gtm, "aeo", "brave-ranks.csv")
    if not os.path.exists(path):
        return missing("no Brave rank log yet: brave_rank.py writes gtm/aeo/brave-ranks.csv")
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    dates = sorted({r["date"] for r in rows if r.get("date")})
    if not dates:
        return missing("the Brave rank log is empty")
    latest = {r["id"]: r for r in rows if r["date"] == dates[-1]}
    before = {r["id"]: r for r in rows if len(dates) > 1 and r["date"] == dates[-2]}
    out = []
    for qid, r in sorted(latest.items()):
        prev = before.get(qid)
        out.append({"id": qid, "question": r.get("question", ""), "rank": number(r.get("rank")),
                    "previous": number(prev.get("rank")) if prev else None})
    return {"available": True, "source": "gtm/aeo/brave-ranks.csv", "read": dates[-1], "questions": out}


def read_search_report(path):
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    metrics = {}
    for i, line in enumerate(lines):
        if not line.startswith("|") or "this week" not in line.lower():
            continue
        header = [c.strip().lower() for c in line.strip().strip("|").split("|")]
        this_col = header.index("this week")
        last_col = header.index("last week") if "last week" in header else None
        for row in lines[i + 2:]:
            if not row.startswith("|"):
                break
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            key = SC_METRICS.get(cells[0].lower())
            if key and this_col < len(cells):
                metrics[key] = {"now": number(cells[this_col]),
                                "before": number(cells[last_col]) if last_col is not None and last_col < len(cells) else None}
        break
    return metrics


def search_section(gtm):
    files = [p for p in sorted(glob.glob(os.path.join(gtm, "seo", "search-console", "*.md"))) if date_in(os.path.basename(p))]
    if not files:
        return missing("no Search Console report yet: the search-console-weekly recipe writes gtm/seo/search-console/<date>.md")
    history = []
    for path in files[-12:]:
        metrics = read_search_report(path)
        if metrics:
            history.append({"date": date_in(os.path.basename(path)), "metrics": metrics})
    if not history:
        return missing("the Search Console reports have no metrics table filled in")
    return {"available": True, "source": "gtm/seo/search-console/%s.md, read in Search Console" % history[-1]["date"],
            "read": history[-1]["date"], "latest": history[-1]["metrics"],
            "history": [{"date": h["date"], **{k: v["now"] for k, v in h["metrics"].items()}} for h in history]}


def signups_section(gtm, accounts, today):
    if not accounts:
        found = sorted(glob.glob(os.path.join(gtm, "private", "scoreboard", "accounts-*.csv")))
        accounts = found[-1] if found else None
    if not accounts or not os.path.exists(accounts):
        return missing("no accounts export: the scoreboard-weekly recipe saves one to gtm/private/scoreboard/")
    with open(accounts, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if rows and ("created_at" not in rows[0] or "ft_source" not in rows[0]):
        return missing("the accounts export needs created_at and ft_source columns")
    this_week = monday(today)
    starts = [this_week - dt.timedelta(weeks=k) for k in range(12, 0, -1)]
    weeks = collections.OrderedDict((s.isoformat(), {"week": s.isoformat(), "signups": 0, "activated": 0, "by_source": collections.Counter()}) for s in starts)
    for r in rows:
        if (r.get("is_test") or "").lower() in ("1", "true", "yes") or "test+" in (r.get("email") or "").lower():
            continue
        try:
            created = dt.date.fromisoformat((r.get("created_at") or "")[:10])
        except ValueError:
            continue
        w = weeks.get(monday(created).isoformat())
        if w is None:
            continue
        w["signups"] += 1
        if (r.get("activated_at") or "").strip():
            w["activated"] += 1
        w["by_source"][(r.get("ft_source") or "").strip().lower() or "(no source)"] += 1
    sources = collections.Counter()
    for w in weeks.values():
        sources.update(w["by_source"])
    top = [s for s, _ in sources.most_common(4)]
    out = []
    for w in weeks.values():
        other = sum(c for s, c in w["by_source"].items() if s not in top)
        by = {s: w["by_source"].get(s, 0) for s in top}
        if other:
            by["other"] = other
        out.append({"week": w["week"], "signups": w["signups"], "activated": w["activated"], "by_source": by})
    read = date_in(os.path.basename(accounts)) or dt.date.fromtimestamp(os.path.getmtime(accounts)).isoformat()
    return {"available": True, "source": "accounts export %s, first-touch source" % os.path.basename(accounts),
            "read": read, "sources": top + (["other"] if any("other" in w["by_source"] for w in out) else []), "weeks": out}


def runs_section(gtm, today):
    root = os.path.join(gtm, "private", "runs")
    if not os.path.isdir(root):
        return missing("no run records yet: every scheduled task writes gtm/private/runs/<task>/")
    days = collections.Counter()
    tasks = []
    for task in sorted(os.listdir(root)):
        folder = os.path.join(root, task)
        if not os.path.isdir(folder):
            continue
        records = sorted(f for f in os.listdir(folder) if f.endswith(".md") and date_in(f))
        for name in records:
            days[date_in(name)] += 1
        if not records:
            continue
        with open(os.path.join(folder, records[-1]), encoding="utf-8") as f:
            statuses = re.findall(r"(?m)^- Status: (.+)$", f.read())
        status = statuses[-1].strip() if statuses else "unknown"
        word = status.split(" ", 1)[0].strip(",.").lower()
        m = re.match(r"(\d{4}-\d\d-\d\d)-(\d\d)(\d\d)", records[-1])
        tasks.append({"task": task, "last": "%s %s:%s" % (m.group(1), m.group(2), m.group(3)) if m else date_in(records[-1]),
                      "status": word if word in ("done", "stopped", "failed", "running") else "unknown", "detail": status,
                      "runs": len(records)})
    start = today - dt.timedelta(days=181)
    series = [{"date": (start + dt.timedelta(days=k)).isoformat(), "count": days.get((start + dt.timedelta(days=k)).isoformat(), 0)}
              for k in range(182)]
    return {"available": True, "source": "gtm/private/runs/", "read": today.isoformat(), "tasks": tasks, "days": series}


def gates_section(profile, today):
    out = []
    for c in profile.channels():
        if not c["on"]:
            continue
        closes = None
        try:
            passed = dt.date.fromisoformat(c["passed_on"])
            closes = (passed + dt.timedelta(days=GATE_DAYS)).isoformat()
            open_now = c["tracking"] == "passed" and (today - passed).days <= GATE_DAYS
        except ValueError:
            open_now = False
        out.append({"channel": c["channel"], "tracking": c["tracking"], "passed_on": c["passed_on"] or None,
                    "closes_on": closes, "open": open_now})
    return out


def build(gtm, accounts=None, today=None, sample=False):
    today = today or dt.date.today()
    profile_path = os.path.join(gtm, "profile.md")
    if not os.path.exists(profile_path):
        raise SystemExit("no %s: run the start skill first" % profile_path)
    profile = gtm_profile.load(profile_path)
    holds = [{"hold": h.get("hold"), "owner": h.get("owner"), "expires": h.get("expires"), "expired": h["expired"]}
             for h in profile.holds(today)]
    return {
        "version": 1,
        "sample": sample,
        "generated": today.isoformat(),
        "company": {"name": profile.get("Name"), "website": profile.get("Website"), "timezone": profile.get("Timezone")},
        "ai": ai_section(gtm),
        "apps": apps_section(gtm),
        "brave": brave_section(gtm),
        "search": search_section(gtm),
        "signups": signups_section(gtm, accounts, today),
        "runs": runs_section(gtm, today),
        "gates": gates_section(profile, today),
        "holds": holds,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gtm", default="gtm")
    ap.add_argument("--accounts")
    ap.add_argument("--out", default=os.path.join("gtm", "private", "dashboard", "data", "data.json"))
    ap.add_argument("--today")
    ap.add_argument("--sample", action="store_true", help="mark the data as sample data for a made-up company")
    args = ap.parse_args()
    today = dt.date.fromisoformat(args.today) if args.today else None
    data = build(args.gtm, args.accounts, today, args.sample)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp = args.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, args.out)
    have = [k for k in ("ai", "apps", "brave", "search", "signups", "runs") if data[k].get("available")]
    print("wrote %s: %s" % (args.out, ", ".join(have) or "no sections yet"))
    for k in ("ai", "apps", "brave", "search", "signups", "runs"):
        if not data[k].get("available"):
            print("  %s: %s" % (k, data[k]["why"]))


if __name__ == "__main__":
    main()
