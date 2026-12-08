#!/usr/bin/env python3
"""Check the scheduled-task recipes, and fill one into a prompt that stands on its own.

Usage:
  recipe_check.py list
  recipe_check.py check [recipe.md ...]
  recipe_check.py fill <recipe name or file> [--profile gtm/profile.md] [--workdir .]
                  [--set KEY=VALUE ...] [--out gtm/pipelines/tasks/<name>.md] [--force]

`fill` takes the company's values from the profile, inlines the shared run rules, and refuses while any
placeholder is left. It prints the schedule to set in the app, and warns about channels whose tracking
test has not passed. A channel that is off in the profile refuses the fill unless --force.
"""
import argparse
import json
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(SKILL))
RECIPES = os.path.join(SKILL, "recipes")
sys.path.insert(0, os.path.join(REPO, "skills", "start", "scripts"))
import gtm_profile  # noqa: E402

REQUIRED = ("name", "description", "schedule", "when", "skill", "channels", "asks", "needs", "late_minutes")
GLOBAL = ("COMPANY", "WEBSITE", "DOMAIN", "APPROVER", "TIMEZONE", "HOW_TO_ASK", "EARLIEST_ASK",
          "WORKDIR", "OPEN_GTM", "TASK_ID", "RUN_RULES", "LATE_MINUTES")
PLACEHOLDER = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
CRON_RANGES = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 6)]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def split_front(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        return None, text
    meta = {}
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        meta[key.strip()] = value
    return meta, m.group(2)


def cron_problems(expr):
    fields = expr.split()
    if len(fields) != 5:
        return ["schedule: '%s' needs 5 fields (minute hour day month weekday)" % expr]
    out = []
    for field, (lo, hi), label in zip(fields, CRON_RANGES, ("minute", "hour", "day", "month", "weekday")):
        for item in field.split(","):
            m = re.match(r"^(\*|(\d+)(?:-(\d+))?)(?:/(\d+))?$", item)
            if not m:
                out.append("schedule: %s '%s' is not a number, range, list or step (names are not accepted)" % (label, item))
                continue
            for n in (m.group(2), m.group(3)):
                if n is not None and not lo <= int(n) <= hi:
                    out.append("schedule: %s %s is outside %d to %d" % (label, n, lo, hi))
            if m.group(4) is not None and int(m.group(4)) == 0:
                out.append("schedule: a step of 0")
    return out


def recipe_paths(names=None):
    if names:
        out = []
        for name in names:
            if os.path.exists(name):
                out.append(name)
            else:
                path = os.path.join(RECIPES, name if name.endswith(".md") else name + ".md")
                if not os.path.exists(path):
                    raise SystemExit("no recipe '%s' (run: recipe_check.py list)" % name)
                out.append(path)
        return out
    return sorted(os.path.join(RECIPES, f) for f in os.listdir(RECIPES) if f.endswith(".md"))


def values_of(meta):
    return [v.strip() for v in meta.get("values", "").split(",") if v.strip()]


def fill_text(text, values):
    return PLACEHOLDER.sub(lambda m: values.get(m.group(1), m.group(0)), text)


def check_recipe(path):
    text = read(path)
    meta, body = split_front(text)
    if meta is None:
        return ["no front matter"]
    out = ["front matter: '%s' is missing" % k for k in REQUIRED if not meta.get(k)]
    if meta.get("name") and meta["name"] != os.path.basename(path)[:-3]:
        out.append("name '%s' does not match the file name" % meta["name"])
    if meta.get("name") and not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", meta["name"]):
        out.append("name must be lowercase kebab-case")
    if meta.get("schedule") and meta["schedule"] != "manual":
        out += cron_problems(PLACEHOLDER.sub("1", meta["schedule"]))
    if meta.get("asks") and meta["asks"] not in ("yes", "no"):
        out.append("asks must be yes or no")
    if meta.get("late_minutes") and not meta["late_minutes"].isdigit():
        out.append("late_minutes must be a number")
    for section in ("{{RUN_RULES}}", "## Steps", "## Report"):
        if section not in body:
            out.append("the body has no %s" % section)
    declared = set(values_of(meta))
    used = set(PLACEHOLDER.findall(body)) | set(PLACEHOLDER.findall(meta.get("schedule", "") + meta.get("when", "")))
    for name in sorted(used - set(GLOBAL) - declared):
        out.append("{{%s}} is used but not declared in values" % name)
    for name in sorted(declared - used):
        out.append("values declares %s but the body never uses it" % name)
    for ref in re.findall(r"\{\{OPEN_GTM\}\}/([\w./-]+)", body):
        ref = ref.rstrip(".")
        if not os.path.exists(os.path.join(REPO, ref)):
            out.append("names %s, which does not exist" % ref)
    skill = meta.get("skill", "")
    for name in [s.strip() for s in skill.split(",") if s.strip() and s.strip() != "none"]:
        if not os.path.isdir(os.path.join(REPO, "skills", name)):
            out.append("skill '%s' does not exist" % name)
    sample = {k: "SAMPLE" for k in list(GLOBAL) + list(declared)}
    sample["RUN_RULES"] = read(os.path.join(SKILL, "templates", "run-rules.md"))
    filled = fill_text(fill_text(body, sample), sample)
    if "{{" in filled or "}}" in filled:
        out.append("placeholders left after filling: %s" % ", ".join(sorted(set(re.findall(r"\{\{[^}]*\}\}", filled)))))
    return out


def profile_values(profile, workdir):
    website = profile.get("Website")
    host = urlparse(website if "://" in website else "https://" + website).hostname or ""
    return {
        "COMPANY": profile.get("Name"),
        "WEBSITE": website,
        "DOMAIN": host[4:] if host.startswith("www.") else host,
        "APPROVER": profile.get("Approver"),
        "TIMEZONE": profile.get("Timezone"),
        "HOW_TO_ASK": profile.get("How the approver wants to be asked"),
        "EARLIEST_ASK": profile.get("Earliest time to ask"),
        "WORKDIR": os.path.abspath(workdir),
        "OPEN_GTM": REPO,
    }


def fill(name, profile_path, workdir, sets, out, force):
    path = recipe_paths([name])[0]
    meta, body = split_front(read(path))
    profile = gtm_profile.load(profile_path)
    values = profile_values(profile, workdir)
    values.update({"TASK_ID": meta["name"], "LATE_MINUTES": meta["late_minutes"]})
    for item in sets:
        key, sep, value = item.partition("=")
        if not sep or not re.match(r"^[A-Z0-9_]+$", key):
            raise SystemExit("--set wants KEY=VALUE with an upper-case key, got '%s'" % item)
        values[key] = value
    rules = read(os.path.join(SKILL, "templates", "run-rules.md"))
    schedule_text = meta["schedule"] + " " + meta["when"]
    used = (set(PLACEHOLDER.findall(body)) | set(PLACEHOLDER.findall(rules)) | set(PLACEHOLDER.findall(schedule_text))) - {"RUN_RULES"}
    missing = [k for k in used if not str(values.get(k, "")).strip()]
    if missing:
        raise SystemExit("not filled, values missing: %s (set them in the profile or with --set KEY=VALUE)" % ", ".join(sorted(set(missing))))
    blocked, untested = [], []
    for channel in [c.strip() for c in meta["channels"].split(",") if c.strip() and c.strip() != "none"]:
        row = profile.channel(channel)
        if row is None or not row["on"]:
            blocked.append(channel)
        elif row["tracking"] != "passed":
            untested.append(channel)
    if blocked and not force:
        raise SystemExit("not filled: %s is off in the profile's Channels table" % ", ".join(blocked))
    values["RUN_RULES"] = fill_text(rules.strip(), values)
    text = "---\nname: %s\ndescription: %s\n---\n\n%s" % (meta["name"], meta["description"], fill_text(body, values).strip() + "\n")
    left = sorted(set(re.findall(r"\{\{[^}]*\}\}", text)))
    if left:
        raise SystemExit("not filled, placeholders left: %s" % ", ".join(left))
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    schedule = fill_text(meta["schedule"], values)
    if schedule != "manual":
        bad = cron_problems(schedule)
        if bad:
            raise SystemExit("not filled: " + "; ".join(bad))
    summary = {"task": meta["name"], "schedule": schedule, "when": fill_text(meta["when"], values) + " (" + values["TIMEZONE"] + ")",
               "needs": meta["needs"], "waits_for_approver": meta["asks"], "written_to": out or "stdout"}
    if untested:
        summary["tracking_not_passed"] = untested
    if blocked:
        summary["channels_off"] = blocked
    sys.stderr.write(json.dumps(summary, indent=2) + "\n")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    p = sub.add_parser("check")
    p.add_argument("recipes", nargs="*")
    p = sub.add_parser("fill")
    p.add_argument("recipe")
    p.add_argument("--profile", default=os.path.join("gtm", "profile.md"))
    p.add_argument("--workdir", default=".")
    p.add_argument("--set", action="append", default=[])
    p.add_argument("--out")
    p.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "list":
        for path in recipe_paths():
            meta, _ = split_front(read(path))
            print("%-28s %-22s %s" % (meta["name"], meta["schedule"], meta["when"]))
        return 0
    if args.cmd == "check":
        failed = False
        for path in recipe_paths(args.recipes):
            problems = check_recipe(path)
            name = os.path.basename(path)
            if problems:
                failed = True
                for p in problems:
                    print("FAIL %s: %s" % (name, p))
            else:
                print("PASS %s" % name)
        return 1 if failed else 0
    return fill(args.recipe, args.profile, args.workdir, args.set, args.out, args.force)


if __name__ == "__main__":
    sys.exit(main())
