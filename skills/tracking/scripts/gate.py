#!/usr/bin/env python3
"""The tracking gate. A channel runs only when it is on and its tracking test passed recently.

Usage:
  gate.py check <channel> [--profile gtm/profile.md] [--max-age-days 35]
  gate.py pass <channel> [--profile ...] [--date YYYY-MM-DD] [--note "..."]
  gate.py fail <channel> [--profile ...] [--note "..."]
  gate.py status [--profile ...]

Exit codes for check: 0 may run, 1 blocked.
"""
import argparse
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "start", "scripts"))
import gtm_profile  # noqa: E402

DEFAULT = os.path.join("gtm", "profile.md")


def verdict(profile, channel, today=None, max_age_days=35):
    today = today or dt.date.today()
    row = profile.channel(channel)
    if row is None:
        return False, f"'{channel}' is not in the Channels table. Add it, then run its tracking test."
    if not row["on"]:
        return False, f"'{channel}' is off in the profile."
    if row["tracking"] != "passed":
        return False, f"'{channel}' tracking test is '{row['tracking']}'. Run the tracking skill's test for it first."
    try:
        passed = dt.date.fromisoformat(row["passed_on"])
    except ValueError:
        return False, f"'{channel}' is marked passed but has no valid date. Run the test again."
    age = (today - passed).days
    if age > max_age_days:
        return False, f"'{channel}' last passed on {passed.isoformat()}, {age} days ago. The monthly re-test is due."
    return True, f"'{channel}' passed on {passed.isoformat()}."


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["check", "pass", "fail", "status"])
    ap.add_argument("channel", nargs="?")
    ap.add_argument("--profile", default=DEFAULT)
    ap.add_argument("--max-age-days", type=int, default=35)
    ap.add_argument("--date")
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    if not os.path.exists(args.profile):
        print(f"No profile at {args.profile}. Run the start skill first.")
        sys.exit(1)
    if args.command != "status" and not args.channel:
        sys.exit(f"{args.command} needs a channel name")
    profile = gtm_profile.load(args.profile)

    if args.command == "check":
        ok, why = verdict(profile, args.channel, max_age_days=args.max_age_days)
        print(("may run: " if ok else "blocked: ") + why)
        sys.exit(0 if ok else 1)
    if args.command == "pass":
        date = args.date or dt.date.today().isoformat()
        dt.date.fromisoformat(date)
        updates = {"tracking": "passed", "passed_on": date}
        if args.note:
            updates["notes"] = args.note
        gtm_profile.update_channel(args.profile, args.channel, **updates)
        print(f"{args.channel}: tracking passed on {date}")
    elif args.command == "fail":
        updates = {"tracking": "failed", "passed_on": ""}
        if args.note:
            updates["notes"] = args.note
        gtm_profile.update_channel(args.profile, args.channel, **updates)
        print(f"{args.channel}: tracking failed")
    else:
        for row in profile.channels():
            if row["on"]:
                ok, why = verdict(profile, row["channel"], max_age_days=args.max_age_days)
                print(("ok       " if ok else "blocked  ") + why)


if __name__ == "__main__":
    main()
