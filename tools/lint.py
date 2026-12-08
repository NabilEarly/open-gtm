#!/usr/bin/env python3
"""House-style and safety checks for every text file in the repo.

Usage: python3 tools/lint.py [--staged] [paths...]
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT_EXT = {".md", ".py", ".js", ".mjs", ".gs", ".json", ".yml", ".yaml", ".sh", ".html", ".css", ".svg", ".txt", ".csv", ".sql", ".toml", ""}

EM_DASH = chr(0x2014)
EMOJI = re.compile("[" + chr(0x1F000) + "-" + chr(0x1FAFF) + chr(0x2600) + "-" + chr(0x27BF) + chr(0xFE0F) + "]")
HYPE = re.compile(r"\b(game[- ]changer|supercharge\w*|unleash\w*|seamless\w*|revolutioni[sz]e\w*|cutting[- ]edge|delve\w*|tapestry|excited to announce|in today's)\b", re.I)
PATHS = re.compile(r"(/Users/[A-Za-z]|/Volumes/[A-Za-z]|/home/[a-z][a-z0-9_-]+/|[A-Z]:\\Users\\)")
EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}\b")
EMAIL_OK = re.compile(r"@((\w[\w-]*\.)*example(\.(com|org|net))?|(\w[\w-]*\.)*test|users\.noreply\.github\.com)$", re.I)
KEYS = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|xox[abprs]-[A-Za-z0-9-]{10,}|\b1[A-Za-z0-9_-]{43}\b|(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f]))")
CODE_SPAN = re.compile(r"`[^`]*`")
PLACEHOLDER_OK = ("/templates/", "/recipes/", "/tests/", "tools/lint.py")


def files_to_check(args):
    if args.staged:
        out = subprocess.check_output(["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"], cwd=ROOT, text=True)
    elif args.paths:
        return args.paths
    else:
        out = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, text=True)
    return [f for f in out.splitlines() if f]


def check_file(rel):
    path = os.path.join(ROOT, rel)
    if not os.path.isfile(path) or os.path.splitext(rel)[1].lower() not in TEXT_EXT:
        return []
    try:
        text = open(path, encoding="utf-8").read()
    except UnicodeDecodeError:
        return [f"{rel}: not UTF-8"]
    problems = []
    is_md = rel.endswith(".md")
    in_tests = "/tests/" in rel or rel.startswith("tests/")
    for n, line in enumerate(text.splitlines(), 1):
        prose = CODE_SPAN.sub("", line) if is_md else line
        if EM_DASH in line:
            problems.append(f"{rel}:{n}: em dash")
        if EMOJI.search(line):
            problems.append(f"{rel}:{n}: emoji")
        if is_md and HYPE.search(prose):
            problems.append(f"{rel}:{n}: hype word '{HYPE.search(prose).group(0)}'")
        if PATHS.search(line) and rel != "tools/lint.py":
            problems.append(f"{rel}:{n}: absolute local path")
        for m in EMAIL.finditer(line):
            if not EMAIL_OK.search(m.group(0)):
                problems.append(f"{rel}:{n}: real-looking email address {m.group(0)}")
        if not in_tests and rel != "tools/lint.py" and KEYS.search(line):
            problems.append(f"{rel}:{n}: key-shaped or id-shaped string")
        if is_md and re.search(r"(?<!\$)\{\{", prose) and not any(s in "/" + rel for s in PLACEHOLDER_OK):
            problems.append(f"{rel}:{n}: unfilled placeholder")
    if rel.startswith("skills/") and rel.endswith("/SKILL.md"):
        problems += check_skill(rel, text)
    return problems


def check_skill(rel, text):
    folder = rel.split("/")[1]
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return [f"{rel}: missing front matter"]
    meta = dict(re.findall(r"^(\w+):\s*(.*)$", m.group(1), re.M))
    out = []
    if meta.get("name") != folder:
        out.append(f"{rel}: name '{meta.get('name')}' should be '{folder}'")
    desc = meta.get("description", "")
    if not desc:
        out.append(f"{rel}: missing description")
    elif len(desc) > 1024:
        out.append(f"{rel}: description over 1024 characters ({len(desc)})")
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("paths", nargs="*")
    args = ap.parse_args()
    problems = []
    for rel in files_to_check(args):
        problems += check_file(rel)
    if problems:
        print("lint: failed", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
        sys.exit(1)
    print("lint: clean")


if __name__ == "__main__":
    main()
