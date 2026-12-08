#!/usr/bin/env python3
"""Read and update gtm/profile.md.

Usage:
  gtm_profile.py check [--profile gtm/profile.md]
  gtm_profile.py get <field> [--profile ...]
  gtm_profile.py channels [--profile ...]
  gtm_profile.py holds [--profile ...]
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

DEFAULT = os.path.join("gtm", "profile.md")
REQUIRED = ["Name", "Website", "What you sell", "How people buy", "Fit evidence",
            "Buyer titles, in order", "Regions", "Approver", "Timezone"]
EMPTY = re.compile(r"^\s*(\{\{.*\}\}|not set|tbd|todo|-)?\s*$", re.I)
FIELD = re.compile(r"^- ([^:]+):\s*(.*)$")


class Profile:
    def __init__(self, text):
        self.text = text
        self.fields = {}
        self.tables = {}
        section = ""
        lines = text.splitlines()
        i = 0
        while i < len(lines):
            line = lines[i]
            if line.startswith("## "):
                section = line[3:].strip().lower()
            m = FIELD.match(line)
            if m:
                self.fields[m.group(1).strip().lower()] = m.group(2).strip()
            if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
                header = [c.strip().lower() for c in line.strip().strip("|").split("|")]
                rows = []
                i += 2
                while i < len(lines) and lines[i].startswith("|"):
                    cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                    rows.append(dict(zip(header, cells + [""] * (len(header) - len(cells)))))
                    i += 1
                self.tables[section] = rows
                continue
            i += 1

    def get(self, field):
        value = self.fields.get(field.lower(), "")
        return "" if EMPTY.match(value) else value

    def missing(self):
        return [f for f in REQUIRED if not self.get(f)]

    def channels(self):
        out = []
        for row in self.tables.get("channels", []):
            out.append({
                "channel": row.get("channel", ""),
                "on": row.get("on", "").lower() == "on",
                "tracking": row.get("tracking", "").lower() or "not run",
                "passed_on": row.get("passed on", ""),
                "notes": row.get("notes", ""),
            })
        return out

    def channel(self, name):
        for c in self.channels():
            if c["channel"] == name:
                return c
        return None

    def holds(self, today=None):
        today = today or dt.date.today()
        active = []
        for row in self.tables.get("holds", []):
            if not row.get("hold"):
                continue
            expires = row.get("expires", "")
            try:
                expired = bool(expires) and dt.date.fromisoformat(expires) < today
            except ValueError:
                expired = False
            active.append(dict(row, expired=expired))
        return active


def load(path=DEFAULT):
    with open(path, encoding="utf-8") as f:
        return Profile(f.read())


def update_channel(path, name, **values):
    """Rewrite one row of the Channels table in place. Keys: on, tracking, passed_on, notes."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    section, header, done = "", None, False
    for i, line in enumerate(lines):
        if line.startswith("## "):
            section = line[3:].strip().lower()
            header = None
            continue
        if section != "channels" or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set(line.replace("|", "").strip()) <= set(":- "):
            continue
        row = dict(zip(header, cells + [""] * (len(header) - len(cells))))
        if row.get("channel") != name:
            continue
        for key, value in values.items():
            row[key.replace("_", " ")] = value
        lines[i] = "| " + " | ".join(row.get(h, "") for h in header) + " |"
        done = True
        break
    if not done:
        raise KeyError(f"channel '{name}' is not in the Channels table of {path}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["check", "get", "channels", "holds"])
    ap.add_argument("field", nargs="?")
    ap.add_argument("--profile", default=DEFAULT)
    args = ap.parse_args()
    if not os.path.exists(args.profile):
        sys.exit(f"No profile at {args.profile}. Run the start skill first.")
    p = load(args.profile)
    if args.command == "check":
        missing = p.missing()
        if missing:
            print("Missing: " + ", ".join(missing))
            sys.exit(1)
        print("Profile has every required field.")
    elif args.command == "get":
        if not args.field:
            sys.exit("get needs a field name")
        print(p.get(args.field))
    elif args.command == "channels":
        print(json.dumps(p.channels(), indent=2))
    else:
        print(json.dumps(p.holds(), indent=2))


if __name__ == "__main__":
    main()
