#!/usr/bin/env python3
"""The most you can pay per customer, per signup or lead, and per click, before you spend anything.

Self-serve (recurring):
  payback.py --price 39 --margin 0.8 --churn 0.04 --payback-months 12 --signup-to-paid 0.08 --click-to-signup 0.04
Sales-led or one-off:
  payback.py --deal 18000 --margin 0.5 --one-off --lead-to-customer 0.10 --click-to-lead 0.03

max CAC = the lower of (gross profit per month x payback months) and a third of lifetime gross profit.
For a one-off deal, max CAC = a third of the deal's gross profit. Then:
  allowed cost per signup = max CAC x signup-to-paid      allowed CPC = that x click-to-signup
  allowed cost per lead   = max CAC x lead-to-customer    allowed CPC = that x click-to-lead
With --compare, each channel's published median cost per click and per lead is set against what you can
afford, and the worse of the two decides the verdict.
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BENCHMARKS = os.path.join(HERE, "..", "templates", "benchmarks.json")


def compute(price=None, deal=None, margin=0.8, churn=None, payback_months=12, one_off=False,
            signup_to_paid=None, click_to_signup=None, lead_to_customer=None, click_to_lead=None):
    out = {}
    if one_off:
        gp_total = deal * margin
        out["gross_profit_per_customer"] = gp_total
        out["max_cac"] = gp_total / 3
    else:
        monthly = price if price is not None else deal / 12
        gp = monthly * margin
        out["gross_profit_per_month"] = gp
        by_payback = gp * payback_months
        if churn:
            ltv = gp / churn
            out["lifetime_gross_profit"] = ltv
            out["max_cac"] = min(by_payback, ltv / 3)
            out["max_cac_limited_by"] = "payback months" if by_payback <= ltv / 3 else "a third of lifetime value"
        else:
            out["max_cac"] = by_payback
            out["max_cac_limited_by"] = "payback months"
    if signup_to_paid:
        out["allowed_cost_per_signup"] = out["max_cac"] * signup_to_paid
        if click_to_signup:
            out["allowed_cpc"] = out["allowed_cost_per_signup"] * click_to_signup
    if lead_to_customer:
        out["allowed_cost_per_lead"] = out["max_cac"] * lead_to_customer
        if click_to_lead:
            out["allowed_cpc"] = out["allowed_cost_per_lead"] * click_to_lead
    return {k: round(v, 2) if isinstance(v, float) else v for k, v in out.items()}


def compare(result, benchmarks):
    allowed_unit = result.get("allowed_cost_per_signup", result.get("allowed_cost_per_lead"))
    rows = []
    for name, b in benchmarks["channels"].items():
        ratios = []
        if "cpc" in b and "allowed_cpc" in result:
            ratios.append(result["allowed_cpc"] / b["cpc"])
        if "cpl" in b and allowed_unit:
            ratios.append(allowed_unit / b["cpl"])
        if not ratios:
            continue
        worst = min(ratios)
        verdict = "can work" if worst >= 1 else "only with better than median conversion" if worst >= 0.5 else "will not pay back at median costs"
        rows.append((name, b.get("cpc"), b.get("cpl"), worst, verdict, f"{b['source']}, {b['date']}"))
    return sorted(rows, key=lambda r: -r[3])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--price", type=float, help="price per account per month")
    ap.add_argument("--deal", type=float, help="first-year contract value, or the one-off deal")
    ap.add_argument("--margin", type=float, default=0.8)
    ap.add_argument("--churn", type=float, help="monthly churn, for example 0.04")
    ap.add_argument("--payback-months", type=int, default=12)
    ap.add_argument("--one-off", action="store_true")
    ap.add_argument("--signup-to-paid", type=float)
    ap.add_argument("--click-to-signup", type=float)
    ap.add_argument("--lead-to-customer", type=float)
    ap.add_argument("--click-to-lead", type=float)
    ap.add_argument("--compare", action="store_true")
    args = ap.parse_args()
    if args.price is None and args.deal is None:
        ap.error("give --price (monthly) or --deal")
    r = compute(args.price, args.deal, args.margin, args.churn, args.payback_months, args.one_off,
                args.signup_to_paid, args.click_to_signup, args.lead_to_customer, args.click_to_lead)
    for k, v in r.items():
        print(f"{k.replace('_', ' ')}: {('$' + format(v, ',.2f')) if isinstance(v, float) else v}")
    if args.compare:
        with open(BENCHMARKS, encoding="utf-8") as f:
            bench = json.load(f)
        money = lambda v: f"${v:,.2f}" if v is not None else "-"
        print("\n| Channel | Median CPC | Median cost per lead | Allowed / median (worse of the two) | Verdict | Source |\n|---|---|---|---|---|---|")
        for name, cpc, cpl, ratio, verdict, src in compare(r, bench):
            print(f"| {name} | {money(cpc)} | {money(cpl)} | {ratio:.2f} | {verdict} | {src} |")


if __name__ == "__main__":
    main()
