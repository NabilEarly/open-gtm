#!/usr/bin/env python3
"""The sign-off and publish tool for company social posts on X and LinkedIn.

It is the only thing that changes a post's three status lines in gtm/social/days/<date>.md.
Post text is edited by hand; status lines only through these commands:

  check <date>                      lint every post in the day file
  status                            the publishing flag and every post in the window
  sign <date> <n> "<words>"         record the approver's exact words, bound to a hash of the text and image
  drop <date> <n> "<words>"         the approver turned it down
  text <date> <n> x|li              the exact text to paste, its sha, first line and word joiners
  next --run <id>                   the post to publish now (in-flight first, then due posts, oldest first)
  gate <date> <n> x|li <sha> <id>   the last check before the single Post click; marks the site posting
  set <date> <n> x|li <state> --expect a,b [--id <run>] [note]   compare-and-set a site's state
  recheck <date> <n>                re-read every Recheck page and confirm its text is still there
  expire                            expire old queued posts; print the carry-over and today's room
  stop "<reason>" / restart "<words>"   the publishing flag
  lock acquire|release <name> <id>  run locks; a lock older than lock_stale_minutes is taken over

Exit codes: 0 ok, 1 check failed, 2 usage, 3 nothing due, 4 refused, 5 recheck failed,
6 lock busy, 7 not the lock owner, 10 publishing stopped.
"""
import argparse
import contextlib
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.request
from datetime import date as Date, datetime, time as Time, timedelta

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None

STATES = ("queued", "posting", "live", "unconfirmed", "held", "dropped", "expired", "skipped")
SITES = {"x": "X", "li": "LinkedIn"}
WJ = chr(0x2060)
DEFAULTS = {
    "approver": "the founder",
    "timezone": "UTC",
    "slots": ["10:00", "13:00", "16:00"],
    "max_per_day": 3,
    "window_days": 3,
    "min_gap_minutes": 100,
    "due_early_minutes": 10,
    "lock_stale_minutes": 30,
    "x_max_weight": 270,
    "linkedin_min": 250,
    "linkedin_max": 1500,
    "banned_words": [],
    "domain_like_names": [],
    "tagged_link_domains": [],
}
HEAD = re.compile(r"^## (\d+)\. ([^:]+): (.+)$")
FIELD = re.compile(r"^(Slot|Kind|Image|Sources|Recheck|Reply-to): ?(.*)$")
STATUS = re.compile(r"^(Signed off|X|LinkedIn): (.+)$")
SIGNED = re.compile(r'^(\d{4}-\d\d-\d\d \d\d:\d\d), (.+?): "(.*)", text ([0-9a-f]{12})$')
URL = re.compile(r"https?://[^\s<>\"]+")
REPLY_TO = re.compile(r"^https://(x|twitter)\.com/[A-Za-z0-9_]{1,15}/status/\d+$")
RELATIVE = re.compile(r"\b(today|tonight|tomorrow|yesterday|this week|next week|last week|in \d+ days?)\b", re.I)


class Refused(Exception):
    def __init__(self, message, code=4):
        super().__init__(message)
        self.code = code


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def x_weight(text):
    urls = URL.findall(text)
    rest = URL.sub("", text)
    weight = 23 * len(urls)
    for ch in rest:
        cp = ord(ch)
        light = cp <= 4351 or 8192 <= cp <= 8205 or 8208 <= cp <= 8223 or 8242 <= cp <= 8247
        weight += 1 if light else 2
    return weight


def is_emoji(ch):
    cp = ord(ch)
    return 0x1F000 <= cp <= 0x1FAFF or 0x2600 <= cp <= 0x27BF or cp in (0xFE0F, 0x200D)


def atomic_write(path, text):
    tmp = "%s.tmp-%d" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


class Day:
    def __init__(self, path):
        self.path = path
        with open(path, encoding="utf-8", newline="") as f:
            self.lines = f.read().split("\n")
        self.posts = []
        self.problems = []
        self._parse()

    def _parse(self):
        cur = None
        i = 0
        lines = self.lines
        while i < len(lines):
            line = lines[i]
            m = HEAD.match(line)
            if m:
                cur = {"n": int(m.group(1)), "head_kind": m.group(2).strip(), "title": m.group(3).strip(),
                       "fields": {}, "sources": [], "rechecks": [], "blocks": {}, "status": {}, "problems": []}
                self.posts.append(cur)
                i += 1
                continue
            if line.startswith("## "):
                self.problems.append("line %d: a heading that is not '## N. Kind: Title'" % (i + 1))
                cur = None
            if cur is None:
                i += 1
                continue
            if line in ("X:", "LinkedIn:"):
                site = "x" if line == "X:" else "li"
                if i + 1 < len(lines) and lines[i + 1].strip() == "```text":
                    j = i + 2
                    body = []
                    while j < len(lines) and lines[j].strip() != "```":
                        body.append(lines[j])
                        j += 1
                    if j >= len(lines):
                        cur["problems"].append("the %s block is never closed" % line[:-1])
                    if site in cur["blocks"]:
                        cur["problems"].append("two %s blocks" % line[:-1])
                    cur["blocks"][site] = "\n".join(body).strip("\n")
                    i = j + 1
                    continue
                cur["problems"].append("'%s' must be followed by a ```text block" % line)
            m = STATUS.match(line)
            if m:
                key = {"Signed off": "signed", "X": "x", "LinkedIn": "li"}[m.group(1)]
                cur["status"][key] = (i, m.group(2).strip())
                i += 1
                continue
            m = FIELD.match(line)
            if m:
                key, value = m.group(1), m.group(2).strip()
                if key == "Recheck":
                    cur["rechecks"].append(value)
                elif key == "Sources":
                    cur["sources"].append(value)
                elif key in cur["fields"]:
                    cur["problems"].append("two %s lines" % key)
                else:
                    cur["fields"][key] = value
            i += 1
        seen = set()
        for post in self.posts:
            if post["n"] in seen:
                self.problems.append("post number %d is used twice" % post["n"])
            seen.add(post["n"])

    def post(self, n):
        for post in self.posts:
            if post["n"] == n:
                return post
        raise Refused("no post %d in %s" % (n, os.path.basename(self.path)), 2)

    def set_line(self, post, key, value):
        label = {"signed": "Signed off", "x": "X", "li": "LinkedIn"}[key]
        idx = post["status"][key][0]
        self.lines[idx] = "%s: %s" % (label, value)
        post["status"][key] = (idx, value)

    def save(self):
        atomic_write(self.path, "\n".join(self.lines))


def file_state(post, site):
    value = post["status"].get(site, (None, ""))[1]
    return value.split(" ", 1)[0] if value else ""


class Social:
    def __init__(self, root="gtm", now=None):
        self.root = root
        self.dir = os.path.join(root, "social")
        self.private = os.path.join(root, "private", "social")
        self.cfg = dict(DEFAULTS)
        path = os.path.join(self.dir, "config.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.cfg.update(json.load(f))
        self.tz = ZoneInfo(self.cfg["timezone"]) if ZoneInfo else None
        if now is None:
            self.now = datetime.now(self.tz)
        else:
            parsed = datetime.fromisoformat(now)
            self.now = parsed.replace(tzinfo=self.tz) if parsed.tzinfo is None else parsed.astimezone(self.tz)
        self.today = self.now.date()

    # files

    def day_path(self, day):
        return os.path.join(self.dir, "days", "%s.md" % day)

    def load(self, day):
        path = self.day_path(day)
        if not os.path.exists(path):
            raise Refused("no day file %s" % path, 2)
        return Day(path)

    def window(self):
        start = self.today - timedelta(days=int(self.cfg["window_days"]) - 1)
        return [start + timedelta(days=k) for k in range((self.today - start).days + 1)]

    def days_on_disk(self):
        folder = os.path.join(self.dir, "days")
        if not os.path.isdir(folder):
            return []
        out = []
        for name in sorted(os.listdir(folder)):
            m = re.match(r"^(\d{4}-\d\d-\d\d)\.md$", name)
            if m:
                out.append(Date.fromisoformat(m.group(1)))
        return out

    @contextlib.contextmanager
    def mutex(self):
        os.makedirs(self.private, exist_ok=True)
        path = os.path.join(self.private, ".mutex")
        for _ in range(200):
            try:
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                break
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(path) > 60:
                        os.remove(path)
                        continue
                except FileNotFoundError:
                    continue
                time.sleep(0.05)
        else:
            raise Refused("another command is writing; try again", 6)
        try:
            yield
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.remove(path)

    # ledger

    def ledger_path(self):
        return os.path.join(self.private, "ledger.jsonl")

    def events(self):
        path = self.ledger_path()
        if not os.path.exists(path):
            return []
        out = []
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def log(self, **event):
        os.makedirs(self.private, exist_ok=True)
        event = dict({"t": self.now.isoformat(timespec="seconds")}, **event)
        with open(self.ledger_path(), "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def open_gate(self, events, day, n, site):
        last = None
        for e in events:
            if e.get("date") == str(day) and e.get("n") == n and e.get("site") == site and e["event"] in ("gate", "release"):
                last = e
        return last if last and last["event"] == "gate" else None

    def state(self, events, day, post, site):
        current = file_state(post, site)
        if current == "queued" and self.open_gate(events, day, post["n"], site):
            return "posting"
        return current

    # the post itself

    def image(self, post):
        value = post["fields"].get("Image", "none").split(" ", 1)[0]
        return value

    def sign_hash(self, post):
        image = self.image(post)
        image_sha = ""
        if image != "none":
            path = os.path.join(self.dir, image)
            if os.path.exists(path):
                with open(path, "rb") as f:
                    image_sha = hashlib.sha256(f.read()).hexdigest()
        parts = [post["blocks"].get("x", ""), post["blocks"].get("li", ""), image, image_sha]
        if post["fields"].get("Reply-to"):
            parts.append("reply-to " + post["fields"]["Reply-to"])
        return sha("\n\0\n".join(parts))

    def content_problems(self, text, label):
        out = []
        if chr(0x2014) in text:
            out.append("%s: an em dash" % label)
        if re.search(r"(^|\s)#[A-Za-z]\w*", text):
            out.append("%s: a hashtag" % label)
        if any(is_emoji(ch) for ch in text):
            out.append("%s: an emoji" % label)
        if "!" in URL.sub("", text):
            out.append("%s: an exclamation mark" % label)
        m = RELATIVE.search(text)
        if m:
            out.append("%s: '%s' (write the date; a post can go out a slot or a day late)" % (label, m.group(0)))
        lowered = text.lower()
        for word in self.cfg["banned_words"]:
            if re.search(r"\b%s\b" % re.escape(word.lower()), lowered):
                out.append("%s: the banned word '%s'" % (label, word))
        without_urls = URL.sub("", text)
        for name in self.cfg["domain_like_names"]:
            m = re.search(re.escape(name), without_urls, re.I)
            if m:
                out.append("%s: '%s' will be turned into a link; put a word joiner before the dot" % (label, m.group(0)))
        for domain in self.cfg["tagged_link_domains"]:
            if re.search(r"(?<![\w./-])(www\.)?%s\b" % re.escape(domain), without_urls, re.I):
                out.append("%s: a bare '%s'; use the full tagged link" % (label, domain))
            for url in URL.findall(text):
                host = re.sub(r"^https?://", "", url).split("/", 1)[0].split("?", 1)[0].lower()
                if host == domain or host.endswith("." + domain):
                    path = "/" + (url.split("/", 3)[3] if url.count("/") >= 3 else "")
                    if "utm_source=" not in url and not path.startswith("/go/"):
                        out.append("%s: an untagged link %s; use one from the tracking skill" % (label, url))
        return out

    def check_post(self, post):
        out = list(post["problems"])
        f = post["fields"]
        if not re.match(r"^\d{1,2}:\d\d$", f.get("Slot", "")):
            out.append("Slot: missing or not HH:MM")
        if not f.get("Kind"):
            out.append("Kind: missing")
        image = self.image(post)
        if "Image" not in f:
            out.append("Image: missing (write 'none' for no image)")
        elif image != "none":
            if not image.startswith("img/"):
                out.append("Image: must be under img/")
            elif not os.path.exists(os.path.join(self.dir, image)):
                out.append("Image: %s does not exist" % image)
        if not post["rechecks"]:
            out.append("Recheck: missing (write 'Recheck: none' when nothing in the post can change)")
        for line in post["rechecks"]:
            if line == "none":
                if len(post["rechecks"]) > 1:
                    out.append("Recheck: 'none' next to other Recheck lines")
            elif not re.match(r"^https://\S+ \| \S.*$", line):
                out.append("Recheck: '%s' is not '<https url> | <exact text>'" % line)
        reply = f.get("Reply-to")
        if reply is not None:
            if not REPLY_TO.match(reply):
                out.append("Reply-to: not an x.com status link")
            if "li" in post["blocks"]:
                out.append("Reply-to: a reply is X only and has no LinkedIn block")
        for key, label in (("signed", "Signed off"), ("x", "X"), ("li", "LinkedIn")):
            if key not in post["status"]:
                out.append("the '%s:' status line is missing" % label)
        for site in SITES:
            state = file_state(post, site)
            if state and state not in STATES:
                out.append("%s: unknown state '%s'" % (SITES[site], state))
        x = post["blocks"].get("x", "")
        if not x.strip():
            out.append("X: the text block is missing or empty")
        else:
            weight = x_weight(x)
            if weight > int(self.cfg["x_max_weight"]):
                out.append("X: %d characters by X's count, over %d" % (weight, self.cfg["x_max_weight"]))
            out += self.content_problems(x, "X")
        li = post["blocks"].get("li")
        li_state = file_state(post, "li")
        if li is None:
            if li_state and li_state != "skipped":
                out.append("LinkedIn: no LinkedIn block, so its line must say 'skipped (X only)'")
        else:
            if li_state == "skipped":
                out.append("LinkedIn: a LinkedIn block but the line says skipped")
            if not int(self.cfg["linkedin_min"]) <= len(li) <= int(self.cfg["linkedin_max"]):
                out.append("LinkedIn: %d characters, outside %s to %s" % (len(li), self.cfg["linkedin_min"], self.cfg["linkedin_max"]))
            out += self.content_problems(li, "LinkedIn")
        return out

    def signed_ok(self, post):
        value = post["status"].get("signed", (None, ""))[1]
        m = SIGNED.match(value)
        return bool(m) and m.group(4) == self.sign_hash(post) and not self.check_post(post)

    def sign_label(self, post):
        value = post["status"].get("signed", (None, ""))[1]
        if value.startswith("dropped"):
            return "dropped"
        m = SIGNED.match(value)
        if not m:
            return "waiting"
        return "signed off" if self.signed_ok(post) else "stale sign-off (the text, image or reply changed)"

    def slot_time(self, day, post):
        h, m = (post["fields"].get("Slot", "0:00").split(":") + ["0"])[:2]
        return datetime.combine(day, Time(int(h), int(m)), tzinfo=self.tz)

    # flag and locks

    def notes_path(self):
        return os.path.join(self.dir, "notes.md")

    def publishing(self):
        path = self.notes_path()
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    m = re.match(r"^Publishing: (on|stopped)\b ?(.*)$", line.rstrip("\n"))
                    if m:
                        return m.group(1) == "on", m.group(2).strip(" ()")
        return False, "no 'Publishing:' line in notes.md"

    def set_flag(self, value):
        path = self.notes_path()
        text = ""
        if os.path.exists(path):
            with open(path, encoding="utf-8", newline="") as f:
                text = f.read()
        line = "Publishing: %s" % value
        if re.search(r"(?m)^Publishing: .*$", text):
            text = re.sub(r"(?m)^Publishing: .*$", lambda _: line, text, count=1)
        else:
            text = line + "\n\n" + text
        os.makedirs(self.dir, exist_ok=True)
        atomic_write(path, text)

    def lock_dir(self, name):
        return os.path.join(self.private, "locks", name)

    def lock_owner(self, name):
        path = os.path.join(self.lock_dir(name), "owner")
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, ValueError):
            return None

    def stamp(self):
        return self.now.strftime("%Y-%m-%d %H:%M")

    # commands

    def cmd_check(self, day):
        d = self.load(day)
        failed = bool(d.problems)
        for problem in d.problems:
            print("FAIL %s" % problem)
        for post in d.posts:
            problems = self.check_post(post)
            if problems:
                failed = True
                for p in problems:
                    print("FAIL %d. %s: %s" % (post["n"], post["title"], p))
            else:
                print("PASS %d. %s (X %d/%s)" % (post["n"], post["title"], x_weight(post["blocks"]["x"]), self.cfg["x_max_weight"]))
        if len(d.posts) > int(self.cfg["max_per_day"]):
            print("WARN %d posts; the most a day is %s" % (len(d.posts), self.cfg["max_per_day"]))
        return 1 if failed else 0

    def cmd_status(self):
        on, why = self.publishing()
        print("Publishing: %s%s" % ("on" if on else "stopped", " (%s)" % why if why else ""))
        events = self.events()
        start = self.window()[0]
        for day in self.days_on_disk():
            if day < start:
                continue
            d = self.load(day)
            for post in sorted(d.posts, key=lambda p: (p["fields"].get("Slot", ""), p["n"])):
                states = "; ".join("%s %s" % (SITES[s], self.state(events, day, post, s) or "missing") for s in SITES)
                print("%s #%d %s %s: %s; %s" % (day, post["n"], post["fields"].get("Slot", "?"), post["title"], self.sign_label(post), states))
        return 0

    def cmd_sign(self, day, n, words):
        if not words.strip():
            raise Refused("the approver's words are empty", 2)
        with self.mutex():
            d = self.load(day)
            post = d.post(n)
            problems = self.check_post(post)
            if problems:
                for p in problems:
                    print("FAIL %s" % p)
                raise Refused("not signed: fix the post first", 1)
            events = self.events()
            for site in SITES:
                st = self.state(events, day, post, site)
                if st in ("posting", "unconfirmed", "live"):
                    raise Refused("not signed: %s is %s" % (SITES[site], st))
                if st in ("dropped", "expired"):
                    raise Refused("not signed: %s is %s; write it as a new post" % (SITES[site], st))
            h = self.sign_hash(post)
            d.set_line(post, "signed", '%s, %s: "%s", text %s' % (self.stamp(), self.cfg["approver"], words.replace('"', "'"), h))
            d.save()
        print("signed %s #%d, text %s" % (day, n, h))
        return 0

    def cmd_drop(self, day, n, words):
        with self.mutex():
            d = self.load(day)
            post = d.post(n)
            events = self.events()
            for site in SITES:
                st = self.state(events, day, post, site)
                if st in ("posting", "unconfirmed"):
                    raise Refused("not dropped: %s is %s; settle it first" % (SITES[site], st))
            for site in SITES:
                if self.state(events, day, post, site) in ("queued", "held"):
                    d.set_line(post, site, "dropped")
            d.set_line(post, "signed", 'dropped %s, %s: "%s"' % (self.stamp(), self.cfg["approver"], words.replace('"', "'")))
            d.save()
        print("dropped %s #%d" % (day, n))
        return 0

    def cmd_text(self, day, n, site):
        post = self.load(day).post(n)
        if site not in post["blocks"]:
            raise Refused("%s #%d has no %s block" % (day, n, SITES[site]), 2)
        text = post["blocks"][site]
        print("literal: %s" % json.dumps(text))
        print("sha: %s" % sha(text))
        print("first: %s" % text.split("\n", 1)[0].replace(WJ, ""))
        print("joiners: %d" % text.count(WJ))
        return 0

    def describe(self, day, post):
        image = self.image(post)
        out = {"date": str(day), "n": post["n"], "title": post["title"], "slot": post["fields"].get("Slot"),
               "signedOff": self.signed_ok(post),
               "image": os.path.abspath(os.path.join(self.dir, image)) if image != "none" else None,
               "recheckFirst": any(r != "none" for r in post["rechecks"]),
               "replyTo": post["fields"].get("Reply-to")}
        events = self.events()
        for site in SITES:
            block = post["blocks"].get(site)
            out[site] = {"state": self.state(events, day, post, site),
                         "line": post["status"].get(site, (None, ""))[1],
                         "first": block.split("\n", 1)[0].replace(WJ, "") if block else None}
        return out

    def cmd_next(self, run):
        on, why = self.publishing()
        if not on:
            print("Publishing is stopped: %s" % why)
            return 10
        events = self.events()
        for day in self.days_on_disk():
            if day > self.today:
                continue
            for post in self.load(day).posts:
                if any(self.state(events, day, post, s) in ("posting", "unconfirmed") for s in SITES):
                    print(json.dumps(self.describe(day, post), indent=2))
                    return 0
        loaded = [(day, self.load(day)) for day in self.window() if os.path.exists(self.day_path(day))]
        gates = [e for e in events if e["event"] == "gate"]
        if gates and gates[-1].get("run") != run:
            last = datetime.fromisoformat(gates[-1]["t"])
            wait_until = last + timedelta(minutes=int(self.cfg["min_gap_minutes"]))
            if self.now < wait_until:
                print("Nothing now: another run clicked at %s; the next click waits until %s" % (
                    last.astimezone(self.tz).strftime("%H:%M"), wait_until.astimezone(self.tz).strftime("%H:%M")))
                return 3
        due, waiting = [], 0
        early = timedelta(minutes=int(self.cfg["due_early_minutes"]))
        for day, d in loaded:
            for post in d.posts:
                if not any(self.state(events, day, post, s) == "queued" for s in SITES):
                    continue
                if not self.signed_ok(post):
                    waiting += 1
                    continue
                if day < self.today or self.slot_time(day, post) <= self.now + early:
                    due.append((day, self.slot_time(day, post), post["n"], post))
        if not due:
            print("Nothing due%s." % (" (%d waiting for sign-off or with a stale sign-off)" % waiting if waiting else ""))
            return 3
        day, _, _, post = sorted(due, key=lambda t: t[:3])[0]
        print(json.dumps(self.describe(day, post), indent=2))
        return 0

    def cmd_gate(self, day, n, site, text_sha, run):
        with self.mutex():
            on, why = self.publishing()
            if not on:
                raise Refused("NO CLICK: publishing is stopped (%s)" % why)
            owner = self.lock_owner("publish")
            if not owner or owner.get("id") != run:
                raise Refused("NO CLICK: run %s does not hold the publish lock" % run)
            d = self.load(day)
            post = d.post(n)
            if not self.signed_ok(post):
                raise Refused("NO CLICK: %s #%d is not signed off for its current text (%s)" % (day, n, self.sign_label(post)))
            events = self.events()
            opened = self.open_gate(events, day, n, site)
            if opened:
                raise Refused("NO CLICK: %s may already have been clicked by run %s at %s" % (SITES[site], opened.get("run"), opened["t"]))
            st = self.state(events, day, post, site)
            if st != "queued":
                raise Refused("NO CLICK: %s is %s, not queued" % (SITES[site], st))
            block = post["blocks"].get(site)
            if block is None:
                raise Refused("NO CLICK: %s #%d has no %s text" % (day, n, SITES[site]))
            if sha(block) != text_sha:
                raise Refused("NO CLICK: the text in the composer (%s) is not the signed-off text (%s)" % (text_sha, sha(block)))
            self.log(event="gate", date=str(day), n=n, site=site, run=run, sha=text_sha)
            d.set_line(post, site, "posting (run %s, %s)" % (run, self.stamp()))
            d.save()
        print("GATE OK: click Post once now, then confirm it is live")
        return 0

    def cmd_set(self, day, n, site, new, expect, run, note):
        if new not in STATES:
            raise Refused("unknown state %s" % new, 2)
        if new == "posting":
            raise Refused("only gate sets posting")
        with self.mutex():
            d = self.load(day)
            post = d.post(n)
            events = self.events()
            current = self.state(events, day, post, site)
            if current not in expect:
                raise Refused("refused: %s is %s, expected %s" % (SITES[site], current or "missing", ",".join(expect)))
            opened = self.open_gate(events, day, n, site)
            if current == "posting" and new == "queued":
                if not opened or not run or opened.get("run") != run:
                    raise Refused("refused: only the run that opened the gate may put it back to queued (pass --id)")
                self.log(event="release", date=str(day), n=n, site=site, run=run)
            if current == "skipped" and new == "queued" and any(
                    e["event"] == "gate" and e.get("date") == str(day) and e.get("n") == n and e.get("site") == site for e in events):
                raise Refused("refused: %s was clicked before; it cannot go back to queued" % SITES[site])
            if new == "queued" and current in ("live", "unconfirmed"):
                raise Refused("refused: a post that may be live never goes back to queued")
            if current in ("posting", "unconfirmed") and new in ("held", "dropped", "expired"):
                raise Refused("refused: %s may have been clicked; settle it as live, unconfirmed or skipped" % SITES[site])
            if new == "live" and current not in ("posting", "unconfirmed", "queued"):
                raise Refused("refused: only a queued or in-flight post becomes live")
            self.log(event="set", date=str(day), n=n, site=site, state=new, run=run or "", note=note)
            d.set_line(post, site, new + (" " + note if note else ""))
            d.save()
        print("%s #%d %s: %s -> %s" % (day, n, SITES[site], current, new))
        return 0

    def cmd_recheck(self, day, n, fetch=None):
        post = self.load(day).post(n)
        fetch = fetch or read_page
        bad = 0
        for line in post["rechecks"]:
            if line == "none":
                continue
            if " | " not in line:
                print("malformed Recheck line: %s" % line)
                bad += 1
                continue
            url, needle = [part.strip() for part in line.split(" | ", 1)]
            try:
                page = normalise(fetch(url))
            except Exception as err:
                print("unreadable %s (%s)" % (url, err.__class__.__name__))
                bad += 1
                continue
            if normalise(needle) in page:
                print("ok %s" % url)
            else:
                print("changed %s: '%s' is no longer on the page" % (url, needle))
                bad += 1
        return 5 if bad else 0

    def cmd_expire(self):
        start = self.window()[0]
        expired, carry = [], []
        with self.mutex():
            events = self.events()
            for day in self.days_on_disk():
                if day > self.today:
                    continue
                d = self.load(day)
                changed = False
                for post in d.posts:
                    for site in SITES:
                        if day < start and self.state(events, day, post, site) == "queued":
                            d.set_line(post, site, "expired")
                            expired.append("%s #%d %s" % (day, post["n"], SITES[site]))
                            changed = True
                    if start <= day < self.today and self.signed_ok(post) and any(
                            self.state(events, day, post, s) == "queued" for s in SITES):
                        carry.append({"date": str(day), "n": post["n"], "title": post["title"]})
                if changed:
                    d.save()
        print(json.dumps({"expired": expired, "carryOver": carry,
                          "newPostsToday": max(0, int(self.cfg["max_per_day"]) - len(carry))}, indent=2))
        return 0

    def cmd_stop(self, reason):
        self.set_flag("stopped (%s: %s)" % (self.stamp(), reason))
        print("Publishing stopped: %s" % reason)
        return 0

    def cmd_restart(self, words):
        if not words.strip():
            raise Refused("the approver's words are empty", 2)
        events = self.events()
        unsettled = []
        for day in self.days_on_disk():
            d = self.load(day)
            for post in d.posts:
                for site in SITES:
                    st = self.state(events, day, post, site)
                    if st in ("posting", "unconfirmed"):
                        unsettled.append("%s #%d %s is %s" % (day, post["n"], SITES[site], st))
        if unsettled:
            raise Refused("not restarted: settle these first (live with its link, or skipped): " + "; ".join(unsettled))
        self.set_flag('on (restarted %s, %s: "%s")' % (self.stamp(), self.cfg["approver"], words.replace('"', "'")))
        print("Publishing is on")
        return 0

    def cmd_lock(self, action, name, run):
        folder = self.lock_dir(name)
        owner_path = os.path.join(folder, "owner")
        mine = json.dumps({"id": run, "t": self.now.isoformat(timespec="seconds")})
        if action == "acquire":
            os.makedirs(os.path.dirname(folder), exist_ok=True)
            try:
                os.mkdir(folder)
                atomic_write(owner_path, mine)
                print("acquired %s" % name)
                return 0
            except FileExistsError:
                owner = self.lock_owner(name)
                if owner and owner.get("id") == run:
                    print("already held by this run")
                    return 0
                since = datetime.fromisoformat(owner["t"]) if owner else None
                stale = since is None or self.now - since > timedelta(minutes=int(self.cfg["lock_stale_minutes"]))
                if not stale:
                    print("busy: %s is held by run %s since %s" % (name, owner.get("id"), owner.get("t")))
                    return 6
                atomic_write(owner_path, mine)
                print("took over a stale %s lock from run %s (since %s)" % (name, owner.get("id") if owner else "?", owner.get("t") if owner else "?"))
                return 0
        owner = self.lock_owner(name)
        if not owner or owner.get("id") != run:
            print("not the owner of %s" % name)
            return 7
        os.remove(owner_path)
        with contextlib.suppress(OSError):
            os.rmdir(folder)
        print("released %s" % name)
        return 0


def normalise(text):
    return re.sub(r"\s+", " ", text.replace(WJ, "").replace(chr(0xA0), " ")).strip()


def read_page(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; open-gtm recheck)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode(resp.headers.get_content_charset() or "utf-8", "replace")
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    return html.unescape(re.sub(r"<[^>]+>", " ", raw))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=os.environ.get("GTM_DIR", "gtm"))
    ap.add_argument("--now", default=os.environ.get("OPEN_GTM_NOW"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").add_argument("date")
    sub.add_parser("status")
    for name in ("sign", "drop"):
        p = sub.add_parser(name)
        p.add_argument("date")
        p.add_argument("n", type=int)
        p.add_argument("words")
    p = sub.add_parser("text")
    p.add_argument("date")
    p.add_argument("n", type=int)
    p.add_argument("site", choices=SITES)
    sub.add_parser("next").add_argument("--run", required=True)
    p = sub.add_parser("gate")
    p.add_argument("date")
    p.add_argument("n", type=int)
    p.add_argument("site", choices=SITES)
    p.add_argument("sha")
    p.add_argument("run")
    p = sub.add_parser("set")
    p.add_argument("date")
    p.add_argument("n", type=int)
    p.add_argument("site", choices=SITES)
    p.add_argument("state")
    p.add_argument("note", nargs="?", default="")
    p.add_argument("--expect", required=True)
    p.add_argument("--id", default="")
    p = sub.add_parser("recheck")
    p.add_argument("date")
    p.add_argument("n", type=int)
    sub.add_parser("expire")
    sub.add_parser("stop").add_argument("reason")
    sub.add_parser("restart").add_argument("words")
    p = sub.add_parser("lock")
    p.add_argument("action", choices=("acquire", "release"))
    p.add_argument("name")
    p.add_argument("id")
    args, extra = ap.parse_known_args(argv)
    if extra and args.cmd == "set" and not args.note and not any(e.startswith("-") for e in extra):
        args.note = " ".join(extra)
    elif extra:
        ap.error("unrecognized arguments: %s" % " ".join(extra))
    s = Social(args.root, args.now)
    day = Date.fromisoformat(args.date) if getattr(args, "date", None) else None
    try:
        if args.cmd == "check":
            return s.cmd_check(day)
        if args.cmd == "status":
            return s.cmd_status()
        if args.cmd == "sign":
            return s.cmd_sign(day, args.n, args.words)
        if args.cmd == "drop":
            return s.cmd_drop(day, args.n, args.words)
        if args.cmd == "text":
            return s.cmd_text(day, args.n, args.site)
        if args.cmd == "next":
            return s.cmd_next(args.run)
        if args.cmd == "gate":
            return s.cmd_gate(day, args.n, args.site, args.sha, args.run)
        if args.cmd == "set":
            expect = [e.strip() for e in args.expect.split(",") if e.strip()]
            return s.cmd_set(day, args.n, args.site, args.state, expect, args.id, args.note)
        if args.cmd == "recheck":
            return s.cmd_recheck(day, args.n)
        if args.cmd == "expire":
            return s.cmd_expire()
        if args.cmd == "stop":
            return s.cmd_stop(args.reason)
        if args.cmd == "restart":
            return s.cmd_restart(args.words)
        return s.cmd_lock(args.action, args.name, args.id)
    except Refused as err:
        print(str(err))
        return err.code


if __name__ == "__main__":
    sys.exit(main())
