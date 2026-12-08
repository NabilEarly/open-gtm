#!/usr/bin/env python3
"""Score AI answers: who each answer names, cites and recommends, by engine, question type and words.

Usage:
  score_answers.py new-run --kind audit|monthly|quarterly [--sample 2] [--aeo gtm/aeo]
  score_answers.py score <run folder> [--aeo gtm/aeo]
  score_answers.py samples <run folder> <sample folder> [<sample folder> ...] [--aeo gtm/aeo]
  score_answers.py compare <older run> <newer run>

A run folder holds answers/<engine>/<question id>.md: the answer's text, then a line "Sources:" and one URL
per line. Question ids: q01... discovery, b01... branded, a01... agent tasks.
After the first score, fill each answer's "recommended" list in results.json by hand and score again.
"""
import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import re
import sys
from urllib.parse import urlparse

URL = re.compile(r"https?://[^\s)\]>\"'<]+")
MD_LINK = re.compile(r"\[([^\]]*)\]\((https?://[^)]+)\)")
DOMAIN_LABEL = re.compile(r"[(\[]\s*(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}(?:/[^\s)\]]*)?\s*[)\]]", re.I)
SENTENCES = re.compile(r"(?<=[.!?])\s+|\n+")
LABELS = ["open-ground", "not-in-running", "cited-not-picked", "named-not-picked", "wrong-facts"]
KINDS = ["audit", "monthly", "quarterly"]


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def host(value):
    value = (value or "").strip().lower()
    if not re.match(r"^[a-z][a-z0-9+.-]*://", value):
        value = "https://" + value.lstrip("/")
    h = urlparse(value).netloc.split("@")[-1].split(":")[0]
    return h[4:] if h.startswith("www.") else h


def owns(h, domain):
    return bool(domain) and (h == domain or h.endswith("." + domain))


def load_brand(aeo):
    with open(os.path.join(aeo, "brand.json"), encoding="utf-8") as f:
        b = json.load(f)
    entities = [{"name": b["brand"], "aliases": b.get("aliases", []), "domain": host(b.get("domain", "")), "own": True}]
    for name, spec in (b.get("competitors") or {}).items():
        spec = {"domain": spec} if isinstance(spec, str) else spec
        entities.append({"name": name, "aliases": spec.get("aliases", []), "domain": host(spec.get("domain", "")), "own": False})
    for e in entities:
        e["patterns"] = [re.compile(r"(?<![\w.-])" + re.escape(n) + r"(?![\w-])", re.I) for n in [e["name"]] + e["aliases"]]
    confusion = [[t.lower() for t in c.get("terms", [])] + ([c["domain"]] if c.get("domain") else []) for c in b.get("not_confused_with", [])]
    return b, entities, confusion


def canonical(name, entities):
    plain = (name or "").strip().lower()
    for e in entities:
        if plain == e["name"].lower() or plain in (a.lower() for a in e["aliases"]) or (e["domain"] and plain == e["domain"]):
            return e["name"]
    return name.strip()


def load_questions(aeo):
    questions = {}
    with open(os.path.join(aeo, "questions.md"), encoding="utf-8") as f:
        for line in f:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and re.fullmatch(r"[qba]\d+", cells[0]):
                questions[cells[0]] = {"question": cells[1], "type": cells[2] if len(cells) > 2 else "",
                                       "words": cells[3] if len(cells) > 3 else ""}
    return questions


def questions_hash(questions):
    raw = json.dumps({k: v["question"] for k, v in sorted(questions.items())}, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


def split_answer(raw):
    parts = re.split(r"(?im)^\s*sources?:\s*$", raw, maxsplit=1)
    body = parts[0]
    sources = URL.findall(parts[1]) if len(parts) > 1 else []
    return body, sources + URL.findall(body)


def prose(body):
    text = MD_LINK.sub(lambda m: m.group(1), body)
    text = URL.sub(" ", text)
    return DOMAIN_LABEL.sub(" ", text)


def read_answer(raw, entities, confusion):
    body, urls = split_answer(raw)
    text = prose(body)
    sentences = [s for s in SENTENCES.split(text) if s.strip()]
    found = []
    for e in entities:
        first = None
        offset = 0
        for s in sentences:
            low = s.lower()
            hit = min((m.start() for p in e["patterns"] for m in p.finditer(s)), default=None)
            if hit is not None and not (e["own"] and any(t in low for terms in confusion for t in terms)):
                first = offset + hit if first is None else first
            offset += len(s) + 1
        if first is not None:
            found.append((first, e["name"]))
    named = [n for _, n in sorted(found)]
    domains = sorted({host(u) for u in urls if host(u)})
    own = next(e for e in entities if e["own"])
    return {
        "named": named,
        "own_named": own["name"] in named,
        "own_cited": any(owns(d, own["domain"]) for d in domains),
        "cited_brands": sorted({e["name"] for e in entities for d in domains if owns(d, e["domain"])}),
        "domains": domains,
        "searched": bool(urls),
    }


def suggest_label(a):
    rec = a.get("recommended")
    if rec is None or a.get("own_recommended"):
        return None
    if rec == []:
        return "open-ground"
    if a["own_named"]:
        return "named-not-picked"
    if a["own_cited"]:
        return "cited-not-picked"
    return "not-in-running"


def score(run, aeo):
    brand, entities, confusion = load_brand(aeo)
    questions = load_questions(aeo)
    meta_path = os.path.join(run, "run.json")
    meta = read_json(meta_path) if os.path.exists(meta_path) else {}
    if meta.get("questions_hash") and meta["questions_hash"] != questions_hash(questions):
        print("warning: questions.md changed since this run started; scores will not compare with earlier runs", file=sys.stderr)
    results_path = os.path.join(run, "results.json")
    old = read_json(results_path)["answers"] if os.path.exists(results_path) else {}
    answers_dir = os.path.join(run, "answers")
    out = {}
    for engine in sorted(os.listdir(answers_dir)) if os.path.isdir(answers_dir) else []:
        folder = os.path.join(answers_dir, engine)
        if not os.path.isdir(folder):
            continue
        for fname in sorted(os.listdir(folder)):
            qid = fname[:-3]
            if not fname.endswith(".md") or qid not in questions:
                continue
            with open(os.path.join(folder, fname), encoding="utf-8") as f:
                a = read_answer(f.read(), entities, confusion)
            key = f"{engine}/{qid}"
            prior = old.get(key, {})
            rec = prior.get("recommended")
            a.update({"engine": engine, "id": qid, **{k: questions[qid][k] for k in ("type", "words")}})
            if rec is not None:
                rec = [canonical(n, entities) for n in rec]
                a["recommended"] = rec
                a["own_recommended"] = brand["brand"] in rec
                a["position"] = rec.index(brand["brand"]) + 1 if a["own_recommended"] else None
            else:
                a["recommended"] = None
            a["label"] = prior.get("label") or suggest_label(a)
            out[key] = a
    summary = summarize(out, brand["brand"], entities)
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump({"brand": brand["brand"], "scored": dt.date.today().isoformat(), "kind": meta.get("kind", ""),
                   "questions_hash": questions_hash(questions), "answers": out, "summary": summary}, f, indent=2)
    return out, summary


def rate(rows, key):
    rows = [r for r in rows if r.get(key) is not None]
    return {"yes": sum(1 for r in rows if r[key]), "of": len(rows)}


def summarize(answers, brand, entities):
    disc = [a for a in answers.values() if a["id"].startswith("q")]
    groups = {"all": disc}
    for a in disc:
        groups.setdefault(f"engine:{a['engine']}", []).append(a)
        groups.setdefault(f"type:{a['type'] or 'untyped'}", []).append(a)
        groups.setdefault(f"words:{a['words'] or 'unset'}", []).append(a)
    table = {}
    for name, rows in groups.items():
        filled = [r for r in rows if r["recommended"] is not None]
        table[name] = {
            "answers": len(rows),
            "named": rate(rows, "own_named"),
            "cited": rate(rows, "own_cited"),
            "recommended": rate(filled, "own_recommended") if filled else None,
            "first": sum(1 for r in filled if r.get("position") == 1),
        }
    filled = [a for a in disc if a["recommended"] is not None]
    voices = collections.Counter(n for a in filled for n in a["recommended"])
    total = sum(voices.values())
    known = {e["name"] for e in entities}
    untracked = {n: c for n, c in voices.items() if n not in known and c >= 2}
    labels = collections.Counter(a["label"] for a in disc if a.get("label"))
    return {
        "groups": table,
        "share_of_voice": {n: round(c / total, 3) for n, c in voices.most_common()} if total else {},
        "untracked_competitors": dict(sorted(untracked.items(), key=lambda kv: -kv[1])),
        "open_ground": sorted(f"{a['engine']}/{a['id']}" for a in filled if a["recommended"] == []),
        "labels": {k: labels.get(k, 0) for k in LABELS},
        "unfilled": sum(1 for a in disc if a["recommended"] is None),
    }


def render(summary, brand):
    def fmt(r):
        return "-" if r is None else f"{r['yes']} of {r['of']}"
    lines = [f"| {brand} | Answers | Named | Own site cited | Recommended | First |", "|---|---|---|---|---|---|"]
    for name, g in sorted(summary["groups"].items(), key=lambda kv: (kv[0] != "all", kv[0])):
        lines.append(f"| {name} | {g['answers']} | {fmt(g['named'])} | {fmt(g['cited'])} | {fmt(g['recommended'])} | {g['first']} |")
    if summary["unfilled"]:
        lines.append(f"\n{summary['unfilled']} answers have no recommended list yet: fill them in results.json and score again.")
    if summary["share_of_voice"]:
        lines.append("\nShare of voice: " + ", ".join(f"{n} {v:.0%}" for n, v in list(summary["share_of_voice"].items())[:10]))
    if summary["untracked_competitors"]:
        lines.append("Recommended but not tracked (add to brand.json): " + ", ".join(f"{n} ({c})" for n, c in summary["untracked_competitors"].items()))
    if any(summary["labels"].values()):
        lines.append("Why you lost: " + ", ".join(f"{k} {v}" for k, v in summary["labels"].items() if v))
    if summary["open_ground"]:
        lines.append(f"Open ground (no vendor recommended): {len(summary['open_ground'])} answers")
    return "\n".join(lines)


def samples(folders, aeo):
    """How often the brand is named and recommended across repeated samples of the same questions."""
    per = collections.defaultdict(lambda: {"named": 0, "recommended": 0, "filled": 0, "of": 0})
    brand = None
    for folder in folders:
        answers, _ = score(folder, aeo)
        brand = brand or load_brand(aeo)[0]["brand"]
        for key, a in answers.items():
            p = per[key]
            p["of"] += 1
            p["named"] += a["own_named"]
            if a["recommended"] is not None:
                p["filled"] += 1
                p["recommended"] += a["own_recommended"]
    lines = ["| Question | Named | Recommended | Agreement |", "|---|---|---|---|"]
    for key, p in sorted(per.items()):
        agree = "steady" if p["named"] in (0, p["of"]) else "flips between samples"
        rec = f"{p['recommended']} of {p['filled']}" if p["filled"] else "-"
        lines.append(f"| {key} | {p['named']} of {p['of']} | {rec} | {agree} |")
    return "\n".join(lines)


def new_run(aeo, kind, today=None, sample=1):
    today = today or dt.date.today()
    if kind == "monthly":
        name = f"{today:%Y-%m}-monthly"
    elif kind == "quarterly":
        name = f"{today.year}-q{(today.month - 1) // 3 + 1}-quarterly"
    else:
        name = f"{today.isoformat()}-audit"
    if sample > 1:
        name += f"-s{sample}"
    path = os.path.join(aeo, "runs", name)
    if os.path.exists(path):
        raise SystemExit(f"{path} already exists. Answers are never overwritten; finish that run or choose another kind.")
    os.makedirs(os.path.join(path, "answers"))
    meta = {"kind": kind, "created": today.isoformat(), "questions_hash": questions_hash(load_questions(aeo))}
    with open(os.path.join(path, "run.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    return path


def compare(older, newer):
    a = read_json(os.path.join(older, "results.json"))
    b = read_json(os.path.join(newer, "results.json"))
    problems = []
    if a.get("questions_hash") != b.get("questions_hash"):
        problems.append("the question sets differ")
    ea = {k.split("/")[0] for k in a["answers"]}
    eb = {k.split("/")[0] for k in b["answers"]}
    if ea != eb:
        problems.append(f"the engines differ ({', '.join(sorted(ea ^ eb))})")
    if problems:
        raise SystemExit("Not comparable: " + "; ".join(problems) + ". Compare only runs asked the same way.")
    lines = ["| Group | Before | After |", "|---|---|---|"]
    for name in sorted(b["summary"]["groups"]):
        ga, gb = a["summary"]["groups"].get(name), b["summary"]["groups"][name]
        r = lambda g: "-" if not g or g["recommended"] is None else f"{g['recommended']['yes']} of {g['recommended']['of']}"
        lines.append(f"| {name} | {r(ga)} | {r(gb)} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["new-run", "score", "samples", "compare"])
    ap.add_argument("folders", nargs="*")
    ap.add_argument("--aeo", default=os.path.join("gtm", "aeo"))
    ap.add_argument("--kind", choices=KINDS, default="audit")
    ap.add_argument("--sample", type=int, default=1)
    args = ap.parse_args()
    if args.command == "new-run":
        print(new_run(args.aeo, args.kind, sample=args.sample))
    elif args.command == "score":
        if len(args.folders) != 1:
            sys.exit("score takes one run folder")
        _, summary = score(args.folders[0], args.aeo)
        print(render(summary, load_brand(args.aeo)[0]["brand"]))
    elif args.command == "samples":
        if len(args.folders) < 2:
            sys.exit("samples takes two or more folders asked the same way")
        print(samples(args.folders, args.aeo))
    else:
        if len(args.folders) != 2:
            sys.exit("compare takes two run folders")
        print(compare(*args.folders))


if __name__ == "__main__":
    main()
