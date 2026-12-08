#!/usr/bin/env python3
"""Open-source outreach pipeline: dated changes, code search, proof on a real line, a shortlist, a ledger
with caps, reply tracking and an approval page. Nothing here posts anything.

Usage (all take --db, default gtm/private/oss/outreach.db):
  oss_pipeline.py targets --changes gtm/oss/changes.json
  oss_pipeline.py search --budget 20 [--pages 2]
  oss_pipeline.py enrich [--limit 200]
  oss_pipeline.py verify [--confirm "<command with {repo} {path} {line} {change}>"] [--limit 200]
  oss_pipeline.py shortlist --size 30 --queue gtm/private/oss/queue.md
  oss_pipeline.py record --repo owner/name --status drafted|sent|skipped|held|declined [--channel issue|pr|comment] [--url U] [--notes N]
  oss_pipeline.py replies
  oss_pipeline.py page --queue gtm/private/oss/queue.md --out gtm/private/oss/approve.html
  oss_pipeline.py status

Daily caps default to 10 issues, 3 pull requests and 10 comments; the founder can change them in gtm/oss/caps.json.

GitHub access comes from GITHUB_TOKEN, or `gh auth token`. While gtm/private/oss/HALT exists, nothing new is
searched, shortlisted or recorded as sent.
"""
import argparse
import datetime as dt
import html
import json
import math
import os
import re
import shlex
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import quote, urlparse

API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
DEFAULT_DB = os.path.join("gtm", "private", "oss", "outreach.db")
CAPS = {"issue": 10, "pr": 3, "comment": 10}
SCHEMA = """
create table if not exists target(id text primary key, literal text, kind text, date text, title text, source text,
  replacement text, query_extra text, before_days int, after_days int, active int);
create table if not exists hit(repo text, path text, target text, url text, primary key(repo, path, target));
create table if not exists repo(name text primary key, stars int, archived int, fork int, has_issues int, owner text,
  owner_type text, default_branch text, head_sha text, last_commit text, size_kb int, checked text);
create table if not exists finding(repo text, path text, line int, target text, text text, path_class text, use text,
  strength int, confirmed int, permalink text, primary key(repo, path, line, target));
create table if not exists contact(id integer primary key, repo text, owner text, status text, channel text, url text,
  notes text, at text);
create table if not exists seen(url text primary key, last_comment text, state text, checked text);
create table if not exists budget(day text primary key, searches int);
"""
PATH_CLASSES = [
    ("never", r"(^|/)(tests?|__tests__|spec|fixtures?|testdata|mocks?|vendor|node_modules|third_party|dist|build)/|(_test|\.test|\.spec)\.|(^|/)(changelog|changes|history)(\.|$)"),
    ("docs", r"(^|/)(docs?|documentation)/|\.(md|mdx|rst|txt)$"),
    ("example", r"(^|/)(examples?|samples?|demos?|playground|cookbook)/"),
    ("ci", r"(^|/)\.github/workflows/|\.gitlab-ci\.yml$|(^|/)\.circleci/|azure-pipelines\.yml$"),
]


def now_iso():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect(path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def token():
    t = os.environ.get("GITHUB_TOKEN", "").strip()
    if t:
        return t
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


class GitHub:
    def __init__(self, tok=None, pace=6.5, max_waits=6):
        self.tok, self.pace, self.max_waits, self.last = tok, pace, max_waits, 0.0

    def get(self, url, accept="application/vnd.github+json", search=False):
        if search and self.pace:
            wait = self.last + self.pace - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self.last = time.monotonic()
        headers = {"Accept": accept, "User-Agent": "open-gtm-oss/0.1", "X-GitHub-Api-Version": "2022-11-28"}
        if self.tok and url.startswith(API):
            headers["Authorization"] = f"Bearer {self.tok}"
        for attempt in range(self.max_waits + 1):
            req = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    body = r.read()
                    return json.loads(body) if "json" in accept else body.decode("utf-8", "replace")
            except urllib.error.HTTPError as e:
                if e.code in (403, 429) and attempt < self.max_waits:
                    reset = e.headers.get("retry-after") or (max(1, int(e.headers.get("x-ratelimit-reset", "0")) - int(time.time())) if e.headers.get("x-ratelimit-reset") else None)
                    e.close()
                    time.sleep(min(600, int(reset) if reset else 2 ** attempt * 5))
                    continue
                e.close()
                if e.code == 404:
                    return None
                raise
        return None


def halted(db_path):
    return os.path.exists(os.path.join(os.path.dirname(db_path), "HALT"))


def load_targets(db, path, today=None):
    today = today or dt.date.today()
    with open(path, encoding="utf-8") as f:
        changes = json.load(f)["changes"]
    db.execute("update target set active = 0")
    active = 0
    for c in changes:
        date = dt.date.fromisoformat(c["date"])
        before, after = c.get("before_days", 60), c.get("after_days", 30)
        is_active = -after <= (date - today).days <= before
        active += is_active
        db.execute("insert or replace into target values (?,?,?,?,?,?,?,?,?,?,?)",
                   (c["id"], c["literal"], c.get("kind", ""), c["date"], c["title"], c["source"], c.get("replacement", ""),
                    c.get("query_extra", ""), before, after, int(is_active)))
    db.commit()
    return active, len(changes)


def search(db, gh, budget, pages=1, today=None):
    day = (today or utc_today()).isoformat()
    used = (db.execute("select searches from budget where day=?", (day,)).fetchone() or {"searches": 0})["searches"]
    found = 0
    for t in db.execute("select * from target where active = 1 order by date").fetchall():
        for page in range(1, pages + 1):
            if used >= budget:
                return found, used
            q = quote(f"\"{t['literal']}\" {t['query_extra']}".strip())
            data = gh.get(f"{API}/search/code?q={q}&per_page=100&page={page}", search=True) or {}
            used += 1
            db.execute("insert or replace into budget values (?, ?)", (day, used))
            items = data.get("items", [])
            for item in items:
                repo = item["repository"]["full_name"]
                cur = db.execute("insert or ignore into hit values (?,?,?,?)", (repo, item["path"], t["id"], item.get("html_url", "")))
                found += cur.rowcount
            db.commit()
            if len(items) < 100:
                break
    return found, used


def enrich(db, gh, limit=200):
    names = [r["repo"] for r in db.execute("select distinct repo from hit where repo not in (select name from repo) limit ?", (limit,))]
    for name in names:
        r = gh.get(f"{API}/repos/{name}")
        if not r:
            continue
        commits = gh.get(f"{API}/repos/{name}/commits?sha={quote(r['default_branch'])}&per_page=1") or []
        head = commits[0] if commits else {}
        db.execute("insert or replace into repo values (?,?,?,?,?,?,?,?,?,?,?,?)", (
            name, r.get("stargazers_count", 0), int(r.get("archived", False)), int(r.get("fork", False)), int(r.get("has_issues", True)),
            r["owner"]["login"], r["owner"].get("type", ""), r["default_branch"], head.get("sha", ""),
            ((head.get("commit") or {}).get("committer") or {}).get("date", ""), r.get("size", 0), now_iso()))
    db.commit()
    return len(names)


def path_class(path):
    for name, pattern in PATH_CLASSES:
        if re.search(pattern, path, re.I):
            return name
    return "code"


def use_of(line, literal):
    s = line.strip()
    if re.match(r"^(#|//|/\*|\*|<!--|--)", s):
        return "comment"
    if len(re.findall(r"[\"'][\w.:/@-]{3,}[\"']", s)) >= 3:
        return "list"
    if s.startswith(literal) or re.search(r"\bdefault", s, re.I) or \
            re.search(r"[:=]\s*[\"'`]?[^\"'`\s]*" + re.escape(literal), s):
        return "default"
    return "mention"


STRENGTH = {("code", "default"): 3, ("ci", "default"): 3, ("code", "mention"): 2, ("ci", "mention"): 2,
            ("code", "list"): 2, ("ci", "list"): 2, ("docs", "default"): 1, ("docs", "mention"): 1,
            ("example", "default"): 1, ("example", "mention"): 1}


def verify(db, gh, confirm=None, limit=200):
    rows = db.execute("""select h.repo, h.path, h.target, t.literal, r.head_sha, r.last_commit from hit h
        join target t on t.id = h.target join repo r on r.name = h.repo
        where r.head_sha != '' and not exists (select 1 from finding f where f.repo=h.repo and f.path=h.path and f.target=h.target)
        limit ?""", (limit,)).fetchall()
    kept = 0
    for h in rows:
        cls = path_class(h["path"])
        if cls == "never":
            continue
        text = gh.get(f"{RAW}/{h['repo']}/{h['head_sha']}/{quote(h['path'])}", accept="text/plain")
        if not text:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if h["literal"] not in line:
                continue
            use = use_of(line, h["literal"])
            strength = 0 if use == "comment" else STRENGTH.get((cls, use), 0)
            if not strength:
                continue
            confirmed = 1
            if confirm:
                cmd = confirm.format(repo=h["repo"], path=h["path"], line=n, change=h["target"])
                try:
                    out = subprocess.run(shlex.split(cmd), capture_output=True, text=True, timeout=300).stdout
                    confirmed = int(bool(json.loads(out or "{}").get("affected")))
                except (ValueError, OSError, subprocess.SubprocessError):
                    confirmed = 0
            permalink = f"https://github.com/{h['repo']}/blob/{h['head_sha']}/{h['path']}#L{n}"
            db.execute("insert or replace into finding values (?,?,?,?,?,?,?,?,?,?)",
                       (h["repo"], h["path"], n, h["target"], line.strip()[:300], cls, use, strength, confirmed, permalink))
            kept += confirmed
    db.commit()
    return kept


def contacted(db):
    repos = {r["repo"] for r in db.execute("select repo from contact where status in ('sent', 'drafted', 'declined')")}
    recent = {r["owner"] for r in db.execute("select owner from contact where status = 'sent' and at >= ?",
                                             ((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ"),))}
    return repos, recent


def shortlist(db, size=30, today=None, active_days=30):
    today = today or dt.date.today()
    repos_done, owners_recent = contacted(db)
    rows = db.execute("""select f.*, r.stars, r.owner, r.has_issues, r.archived, r.fork, r.last_commit, r.size_kb,
        t.title, t.date, t.source, t.replacement from finding f join repo r on r.name = f.repo join target t on t.id = f.target
        where f.confirmed = 1""").fetchall()
    best = {}
    for f in rows:
        if f["archived"] or f["fork"] or f["repo"] in repos_done or f["owner"] in owners_recent:
            continue
        try:
            last = dt.datetime.strptime(f["last_commit"][:10], "%Y-%m-%d").date()
        except ValueError:
            continue
        if (today - last).days > active_days:
            continue
        days_left = (dt.date.fromisoformat(f["date"]) - today).days
        urgency = 25 if days_left < 0 else 20 if days_left <= 60 else 5
        score = min(40, math.log10(f["stars"] + 1) * 10) + urgency + f["strength"] * 10
        entry = best.setdefault(f["repo"], {"repo": f["repo"], "owner": f["owner"], "stars": f["stars"], "findings": [], "score": 0})
        entry["findings"].append(dict(f))
        entry["score"] = max(entry["score"], score)
    for e in best.values():
        e["findings"].sort(key=lambda f: (-f["strength"], f["date"]))
        e["findings"] = e["findings"][:3]
        top = e["findings"][0]
        e["channel"] = "pr?" if e["stars"] >= 1000 and top["strength"] == 3 else ("issue" if top["has_issues"] else "none")
    picked, owners = [], set()
    big = sorted([e for e in best.values() if e["stars"] >= 5000], key=lambda e: -e["stars"])
    small = sorted([e for e in best.values() if e["stars"] < 5000], key=lambda e: -e["score"])
    while len(picked) < size and (big or small):
        for lane in (big, small):
            while lane and lane[0]["owner"] in owners:
                lane.pop(0)
            if lane and len(picked) < size:
                e = lane.pop(0)
                if e["channel"] != "none":
                    picked.append(e)
                    owners.add(e["owner"])
    return picked


def write_queue(picked, path, day=None):
    day = day or dt.date.today().isoformat()
    lines = [f"# Outreach queue, {day}", "",
             "Reply with what to send: `send 1-4, 7`, `skip 5`, `edit 6: <new text>`. Or use the approval page.", ""]
    for i, e in enumerate(picked, 1):
        top = e["findings"][0]
        label = {"pr?": "PR or issue", "issue": "Issue"}.get(e["channel"], e["channel"])
        lines += [f"## {i}. {label} on {e['repo']} ({e['stars']} stars): {top['title']}", "",
                  "Findings:"]
        for f in e["findings"]:
            lines.append(f"- {f['title']} ({f['source']}): [{f['path']}:{f['line']}]({f['permalink']}), {f['use']} in {f['path_class']}, replacement: {f['replacement'] or 'see source'}")
        lines += ["", "Vetted: <active, not already reported, contributing rules read, no CLA, no ban on AI-assisted contributions>", "",
                  "Title:", "", "Body:", "", "> <draft from templates/issue.md>", ""]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def utc_today():
    return dt.datetime.now(dt.timezone.utc).date()


def caps_today(db, today=None):
    day = (today or utc_today()).isoformat()
    counts = {k: 0 for k in CAPS}
    for r in db.execute("select channel, count(*) n from contact where status = 'sent' and substr(at, 1, 10) = ? group by channel", (day,)):
        counts[r["channel"]] = r["n"]
    return counts


def record(db, db_path, repo, status, channel="", url="", notes="", caps=None, now=None):
    caps = caps or CAPS
    if status == "sent":
        if halted(db_path):
            raise SystemExit("HALT is in place: nothing is recorded as sent. Read the HALT file for why.")
        if channel not in caps:
            raise SystemExit(f"sent needs --channel ({', '.join(caps)})")
        if caps_today(db).get(channel, 0) >= caps[channel]:
            raise SystemExit(f"Today's {channel} cap of {caps[channel]} is reached. Only the founder changes caps.")
        prior = db.execute("select 1 from contact where repo = ? and status = 'sent'", (repo,)).fetchone()
        if prior and channel != "comment":
            raise SystemExit(f"{repo} was already contacted: one contact per project, unless they reply.")
    owner = repo.split("/")[0]
    db.execute("insert into contact(repo, owner, status, channel, url, notes, at) values (?,?,?,?,?,?,?)",
               (repo, owner, status, channel, url, notes, now or now_iso()))
    db.commit()


def thread_of(url):
    p = urlparse(url)
    m = re.match(r"^/([^/]+)/([^/]+)/(issues|pull|discussions)/(\d+)", p.path)
    if not m:
        return None
    return {"repo": f"{m.group(1)}/{m.group(2)}", "kind": m.group(3), "number": int(m.group(4)),
            "comment": int(p.fragment.split("-")[-1]) if p.fragment.startswith("issuecomment-") else None}


def replies(db, gh, me=""):
    out = []
    urls = [r["url"] for r in db.execute("select distinct url from contact where status in ('sent', 'declined') and url != ''")]
    for url in urls:
        t = thread_of(url)
        if not t:
            continue
        issue = gh.get(f"{API}/repos/{t['repo']}/issues/{t['number']}")
        if not issue:
            continue
        seen = db.execute("select * from seen where url = ?", (url,)).fetchone()
        since = seen["last_comment"] if seen else ""
        comments = gh.get(f"{API}/repos/{t['repo']}/issues/{t['number']}/comments?per_page=100") or []
        new = [c for c in comments if c["created_at"] > since and (c.get("user") or {}).get("login", "") != me
               and not (c.get("user") or {}).get("type") == "Bot"]
        merged = None
        if t["kind"] == "pull" or issue.get("pull_request"):
            pr = gh.get(f"{API}/repos/{t['repo']}/pulls/{t['number']}") or {}
            merged = bool(pr.get("merged_at"))
        state = f"{issue['state']}{' merged' if merged else ''}{' locked' if issue.get('locked') else ''}"
        labels = [l["name"] for l in issue.get("labels", [])]
        changed = not seen or seen["state"] != state
        if new or changed:
            out.append({"url": url, "state": state, "labels": labels, "state_changed": changed,
                        "new_comments": [{"by": c["user"]["login"], "at": c["created_at"], "text": c["body"][:500]} for c in new]})
        last = max([c["created_at"] for c in comments] + [since]) if comments else since
        db.execute("insert or replace into seen values (?,?,?,?)", (url, last, state, now_iso()))
    db.commit()
    return out


def page(queue_path, out_path):
    with open(queue_path, encoding="utf-8") as f:
        text = f.read()
    items = re.split(r"(?m)^## (\d+)\. ", text)
    cards = []
    for i in range(1, len(items), 2):
        n, body = items[i], items[i + 1]
        title, _, rest = body.partition("\n")
        cards.append(f'<section class="card" data-n="{n}"><h2>{n}. {html.escape(title)}</h2>'
                     f'<pre>{html.escape(rest.strip())}</pre><div class="choice">'
                     + "".join(f'<label><input type="radio" name="c{n}" value="{v}"{" checked" if v == "undecided" else ""}> {v}</label>'
                               for v in ("send", "skip", "undecided")) + "</div></section>")
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><title>Approve outreach</title>
<style>body{{font:15px/1.5 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#121212}}
.card{{border:2px solid #121212;border-radius:12px;padding:12px 16px;margin:14px 0}}pre{{white-space:pre-wrap;font:13px/1.45 ui-monospace,Menlo,monospace}}
#reply{{position:sticky;bottom:0;background:#2b46ff;color:#fff;padding:12px 16px;border-radius:12px;font:14px ui-monospace,Menlo,monospace}}</style></head>
<body><h1>Approve outreach</h1><p>Pick for each item, then copy the line at the bottom into the chat. Nothing is sent from this page.</p>
{''.join(cards)}<div id="reply">reply: </div>
<script>
function ranges(ns){{const out=[];let s=null,p=null;for(const n of ns){{if(s===null){{s=p=n}}else if(n===p+1){{p=n}}else{{out.push(s===p?""+s:s+"-"+p);s=p=n}}}}if(s!==null)out.push(s===p?""+s:s+"-"+p);return out.join(", ")}}
function update(){{const pick={{send:[],skip:[]}};document.querySelectorAll(".card").forEach(c=>{{const v=c.querySelector("input:checked").value;if(pick[v])pick[v].push(+c.dataset.n)}});
const parts=[];if(pick.send.length)parts.push("send "+ranges(pick.send));if(pick.skip.length)parts.push("skip "+ranges(pick.skip));document.getElementById("reply").textContent="reply: "+(parts.join(". ")||"(nothing picked)")}}
document.addEventListener("change",update);update();
</script></body></html>"""
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(doc)
    return out_path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["targets", "search", "enrich", "verify", "shortlist", "record", "replies", "page", "status"])
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--changes", default=os.path.join("gtm", "oss", "changes.json"))
    ap.add_argument("--budget", type=int, default=20)
    ap.add_argument("--pages", type=int, default=1)
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--confirm")
    ap.add_argument("--size", type=int, default=30)
    ap.add_argument("--queue", default=os.path.join("gtm", "private", "oss", "queue.md"))
    ap.add_argument("--out", default=os.path.join("gtm", "private", "oss", "approve.html"))
    ap.add_argument("--repo")
    ap.add_argument("--status", choices=["drafted", "sent", "skipped", "held", "declined"])
    ap.add_argument("--channel", default="")
    ap.add_argument("--url", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--me", default="", help="your GitHub login, so your own comments are not reported as replies")
    ap.add_argument("--caps", default=os.path.join("gtm", "oss", "caps.json"), help="daily caps the founder sets")
    args = ap.parse_args()
    caps = dict(CAPS)
    if os.path.exists(args.caps):
        with open(args.caps, encoding="utf-8") as f:
            caps.update(json.load(f))
    db = connect(args.db)
    is_halted = halted(args.db)
    if is_halted and args.command in ("search", "shortlist"):
        sys.exit("HALT is in place: nothing new is searched or shortlisted. Run replies and status only.")
    needs_api = args.command in ("search", "enrich", "verify", "replies")
    gh = GitHub(token()) if needs_api else None
    if needs_api and not gh.tok:
        sys.exit("No GitHub token: set GITHUB_TOKEN or sign in with `gh auth login`.")
    if args.command == "targets":
        active, total = load_targets(db, args.changes)
        print(f"{active} of {total} changes are inside their window")
    elif args.command == "search":
        found, used = search(db, gh, args.budget, args.pages)
        print(f"{found} new matches, {used} of {args.budget} searches used today")
    elif args.command == "enrich":
        print(f"{enrich(db, gh, args.limit)} repositories read")
    elif args.command == "verify":
        print(f"{verify(db, gh, args.confirm, args.limit)} confirmed uses on real lines")
    elif args.command == "shortlist":
        picked = shortlist(db, args.size)
        write_queue(picked, args.queue)
        print(f"{len(picked)} projects shortlisted; queue skeleton at {args.queue}")
    elif args.command == "record":
        if not args.repo or not args.status:
            sys.exit("record needs --repo and --status")
        record(db, args.db, args.repo, args.status, args.channel, args.url, args.notes, caps=caps)
        print(f"recorded {args.repo}: {args.status}")
    elif args.command == "replies":
        print(json.dumps(replies(db, gh, args.me), indent=2))
    elif args.command == "page":
        print(page(args.queue, args.out))
    else:
        print(json.dumps({"halted": is_halted, "sent_today": caps_today(db), "caps": caps}, indent=2))


if __name__ == "__main__":
    main()
