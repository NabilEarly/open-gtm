#!/usr/bin/env python3
"""Build tagged links from one closed scheme and keep a register of every link made.

Usage:
  utm.py init --site https://example.com [--dir gtm]
  utm.py build --channel linkedin --campaign 202612-launch-v2 --url https://example.com/pricing
               [--content post-1] [--term kw-x] [--source <slug>] [--slug <go-slug>] [--owner name] [--note "..."]
  utm.py lint [--dir gtm]
  utm.py export-go [--dir gtm]      prints {slug: full url} for your /go/ redirect handler

Values are lowercase letters, digits and hyphens. Campaigns are <yyyymm>-<motion>-<topic>.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import shutil
import sys
from urllib.parse import urlencode, urlparse, parse_qsl

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "templates", "scheme.json")
FIELDS = ["id", "created", "channel", "url", "go_link", "utm_source", "utm_medium", "utm_campaign",
          "utm_content", "utm_term", "owner", "live_date", "notes"]
VALUE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
CAMPAIGN = re.compile(r"^\d{6}-[a-z0-9]+(-[a-z0-9]+)*$")
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class SchemeError(ValueError):
    pass


def paths(base):
    return os.path.join(base, "tracking", "scheme.json"), os.path.join(base, "links.csv")


def load_scheme(base):
    scheme_path, _ = paths(base)
    if not os.path.exists(scheme_path):
        raise SchemeError(f"No scheme at {scheme_path}. Run: utm.py init --site <your site>")
    with open(scheme_path, encoding="utf-8") as f:
        return json.load(f)


def check_value(name, value, max_len=60):
    if not value:
        return
    if len(value) > max_len:
        raise SchemeError(f"{name} '{value}' is longer than {max_len} characters")
    if not VALUE.match(value):
        raise SchemeError(f"{name} '{value}' must be lowercase letters, digits and single hyphens")


def build(scheme, channel, campaign, url, content=None, term=None, source=None):
    spec = scheme["channels"].get(channel)
    if spec is None:
        raise SchemeError(f"Unknown channel '{channel}'. Known: {', '.join(sorted(scheme['channels']))}")
    if not CAMPAIGN.match(campaign or ""):
        raise SchemeError(f"Campaign '{campaign}' must look like 202612-launch-v2 (<yyyymm>-<motion>-<topic>)")
    src = spec["source"]
    if src.startswith("<"):
        if not source:
            raise SchemeError(f"Channel '{channel}' needs --source (the {src.strip('<>')} slug)")
        src = source
    elif source and source != src:
        raise SchemeError(f"Channel '{channel}' always uses source '{src}'")
    medium = spec["medium"]
    if medium not in scheme["mediums"]:
        raise SchemeError(f"Medium '{medium}' is not in the scheme's mediums")
    for name, value in (("source", src), ("campaign", campaign), ("content", content), ("term", term)):
        check_value(name, value)
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise SchemeError(f"'{url}' is not a full http(s) URL")
    if parts.fragment:
        raise SchemeError("Link to a URL without a #fragment: some platforms append tags after it and they are lost")
    if spec.get("clean_url"):
        return url, {"utm_source": src, "utm_medium": medium, "utm_campaign": campaign}, True
    tags = {"utm_source": src, "utm_medium": medium, "utm_campaign": campaign}
    if content:
        tags["utm_content"] = content
    if term:
        tags["utm_term"] = term
    query = [(k, v) for k, v in parse_qsl(parts.query) if not k.startswith("utm_")] + list(tags.items())
    return parts._replace(query=urlencode(query)).geturl(), tags, False


def read_register(base):
    _, reg = paths(base)
    if not os.path.exists(reg):
        return []
    with open(reg, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def append_register(base, row):
    _, reg = paths(base)
    new = not os.path.exists(reg)
    with open(reg, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in FIELDS})


def lint(scheme, rows):
    problems = []
    own = urlparse(scheme.get("site", "")).netloc
    slugs = {}
    for r in rows:
        rid = r.get("id", "?")
        try:
            check_value("source", r["utm_source"])
            check_value("campaign", r["utm_campaign"])
            check_value("content", r.get("utm_content"))
            check_value("term", r.get("utm_term"))
        except SchemeError as e:
            problems.append(f"{rid}: {e}")
        if r["utm_medium"] not in scheme["mediums"]:
            problems.append(f"{rid}: medium '{r['utm_medium']}' is not in the scheme")
        if r["channel"] not in scheme["channels"]:
            problems.append(f"{rid}: channel '{r['channel']}' is not in the scheme")
        if "#" in r["url"] and "utm_" in r["url"].split("#", 1)[1]:
            problems.append(f"{rid}: tags sit after a # and will be lost")
        slug = r.get("go_link", "").rstrip("/").rsplit("/", 1)[-1]
        if slug:
            if slug in slugs and slugs[slug] != r["url"]:
                problems.append(f"{rid}: /go/{slug} already points somewhere else")
            slugs[slug] = r["url"]
    return problems


def internal_tagged_links(html, own_host):
    found = []
    for href in re.findall(r"href=[\"']([^\"']+)[\"']", html):
        p = urlparse(href)
        if (not p.netloc or p.netloc == own_host) and "utm_" in p.query:
            found.append(href)
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["init", "build", "lint", "export-go"])
    ap.add_argument("--dir", default="gtm")
    ap.add_argument("--site")
    ap.add_argument("--channel")
    ap.add_argument("--campaign")
    ap.add_argument("--url")
    ap.add_argument("--content")
    ap.add_argument("--term")
    ap.add_argument("--source")
    ap.add_argument("--slug")
    ap.add_argument("--owner", default="")
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    scheme_path, reg = paths(args.dir)

    try:
        if args.command == "init":
            if not args.site:
                raise SchemeError("init needs --site")
            os.makedirs(os.path.dirname(scheme_path), exist_ok=True)
            if not os.path.exists(scheme_path):
                shutil.copy(TEMPLATE, scheme_path)
                with open(scheme_path, encoding="utf-8") as f:
                    data = json.load(f)
                data["site"] = args.site.rstrip("/")
                with open(scheme_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
            if not os.path.exists(reg):
                with open(reg, "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerow(FIELDS)
            print(f"scheme: {scheme_path}\nregister: {reg}")
            return
        scheme = load_scheme(args.dir)
        if args.command == "build":
            for need in ("channel", "campaign", "url"):
                if not getattr(args, need):
                    raise SchemeError(f"build needs --{need}")
            link, tags, clean = build(scheme, args.channel, args.campaign, args.url, args.content, args.term, args.source)
            go = ""
            if args.slug and not clean:
                if not SLUG.match(args.slug):
                    raise SchemeError("slug must be lowercase letters, digits and hyphens")
                go = scheme["site"].rstrip("/") + scheme.get("go_path", "/go/") + args.slug
                if any(r.get("go_link") == go and r["url"] != link for r in read_register(args.dir)):
                    raise SchemeError(f"{go} already points to a different link")
            rows = read_register(args.dir)
            row = dict(tags, id=f"l{len(rows) + 1:04d}", created=dt.date.today().isoformat(), channel=args.channel,
                       url=link, go_link=go, owner=args.owner,
                       notes=args.note or ("clean URL; tracked by referrer" if clean else ""))
            append_register(args.dir, row)
            print(go or link)
            if go:
                print(f"  -> {link}")
            if clean:
                print("  (post the clean URL; this channel is tracked by its referrer)")
        elif args.command == "lint":
            problems = lint(scheme, read_register(args.dir))
            if problems:
                print("\n".join(problems))
                sys.exit(1)
            print(f"{len(read_register(args.dir))} links, all clean")
        else:
            out = {r["go_link"].rsplit("/", 1)[-1]: r["url"] for r in read_register(args.dir) if r.get("go_link")}
            print(json.dumps(out, indent=2, sort_keys=True))
    except SchemeError as e:
        print(f"refused: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
