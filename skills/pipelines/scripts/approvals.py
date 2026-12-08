#!/usr/bin/env python3
"""Read an approval reply to a numbered queue.

Usage: approvals.py "<the founder's reply>" --count 12

Prints JSON: {"send": [...], "hold": [...], "reject": [...], "posted": [...], "edits": {"6": "new text"}}.
Understands "send 1-4, 7", "1 to 4", an en dash range, "#3", "send all", "all except 3", "don't send 2",
"skip 2", "reject 5", "posted 8" (posts the founder already made themselves) and "edit 6: <new text>"
(the rest of that line is the new text, and the item is approved with it). A later clause overrides an
earlier one for the same item. Quoted lines, the queue itself (below a "-- open-gtm ... --" line) and text
below "On ... wrote:" are ignored. The same grammar as the cold-email sending script.
"""
import argparse
import json
import re
import sys

ACTIONS = [
    ("posted", r"\bposted\b"),
    ("reject", r"\b(reject|never|drop|remove|delete)\b"),
    ("hold", r"\b(don'?t|do not|not|skip|hold|wait|leave)\b"),
    ("send", r"\b(send|approve|ok|okay|go|yes|ship|post)\b"),
]
EXCEPT = re.compile(r"\b(?:except|but not|but|apart from|other than|besides)\b")
SPLIT = re.compile(r",|&|\band\b|\balso\b|\bthen\b|\bplus\b")


def own_words(text):
    out = []
    for line in str(text or "").replace("\r\n", "\n").split("\n"):
        t = line.strip()
        if (re.match(r"^-- open-gtm .*--$", t) or re.match(r"^On .+wrote:$", t)
                or re.match(r"^-{2,}\s*Original Message", t, re.I) or re.match(r"^(From|Sent|De|Von):\s", t)):
            break
        if t.startswith(">"):
            continue
        out.append(line)
    return "\n".join(out).strip()


def numbers_in(s, count):
    out = []
    for m in re.finditer(r"(\d+)\s*-\s*(\d+)|(\d+)", s):
        if m.group(1):
            out += range(int(m.group(1)), int(m.group(2)) + 1)
        else:
            out.append(int(m.group(3)))
    return [n for n in out if 1 <= n <= count]


def has_all(seg):
    return bool(re.match(r"^\s*(all|everything)\b", seg) or
                re.search(r"\b(send|approve|ok|okay|go|yes|ship|hold|skip|reject|post)\s+(them\s+|it\s+)?(all|everything)\b", seg))


def parse(text, count):
    words = own_words(text)
    edits = {}

    def take_edit(m):
        n = int(m.group(1))
        if not 1 <= n <= count:
            return "\n"
        edits[str(n)] = m.group(2).strip()
        return "\nsend %d\n" % n

    words = re.sub(r"(?im)\bedit\s+#?(\d+)\s*:[ \t]*(.*)$", take_edit, words)
    clean = words.lower().replace("#", "")
    for dash in (0x2012, 0x2013, 0x2014, 0x2212):
        clean = clean.replace(chr(dash), "-")
    clean = re.sub(r"(\d)\s*(?:to|through|thru)\s*(\d)", r"\1-\2", clean)
    state = {}
    every = list(range(1, count + 1))
    for clause in re.split(r"[.;!?\n]+", clean):
        parts = EXCEPT.split(clause)
        main, excluded = parts[0], set(numbers_in(" ".join(parts[1:]), count))
        action = None
        for seg in SPLIT.split(main):
            for name, pattern in ACTIONS:
                if re.search(pattern, seg):
                    action = name
                    break
            whole = has_all(seg)
            for n in (every if whole else numbers_in(seg, count)):
                if n not in excluded:
                    state[n] = action or "send"
            if whole and (action or "send") == "send":
                for n in excluded:
                    state[n] = "hold"
    result = {"send": [], "hold": [], "reject": [], "posted": [], "edits": edits}
    for n in sorted(state):
        result[state[n]].append(n)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reply")
    ap.add_argument("--count", type=int, required=True)
    args = ap.parse_args()
    print(json.dumps(parse(args.reply if args.reply != "-" else sys.stdin.read(), args.count), indent=2))


if __name__ == "__main__":
    main()
