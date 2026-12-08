#!/usr/bin/env python3
"""Draws every README and listing image from one palette. Usage: python3 tools/build_assets.py"""
import os
import textwrap
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")

SANS = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

SKILLS = [
    ("start", "30 minutes to a company profile, a check of what is in place and a first-week plan."),
    ("tracking", "Every signup traced to its channel, proven by a click test before any channel runs."),
    ("aeo-geo", "Get named, cited and recommended in ChatGPT, Claude, Gemini, Perplexity and Google AI."),
    ("seo", "Pages built from what only you know, answering buyer questions, kept indexed and honest."),
    ("cold-email", "Outbound that opens with one checkable fact about their business, not a template."),
    ("oss-outreach", "Proven, useful issues for maintainers whose public code a dated change affects."),
    ("launches", "Show HN, Product Hunt, directories and marketplaces, planned, sequenced and tracked."),
    ("paid-ads", "Readiness check, payback math, channel by deal size, designed creative, small tests."),
    ("pipelines", "Scheduled recipes that run all of it every day while you build the product."),
]
BAR = [70, 107, 144, 181, 218, 94, 131, 168, 205]
BLUE_ROWS = {2, 6}

THEMES = {
    "light": dict(paper="#f4f1ea", ink="#121212", muted="#5d5a54", accent="#2b46ff", on_accent="#ffffff", card="#fbf9f4"),
    "dark": dict(paper="#121212", ink="#f4f1ea", muted="#a8a39a", accent="#5d74ff", on_accent="#ffffff", card="#1b1b1b"),
}


def text(x, y, s, size, color, weight=400, family=SANS, anchor="start", spacing=None):
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}"{ls}>{escape(s)}</text>')


def frame(w, h, t, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
            f'<title>{escape(label)}</title><rect width="{w}" height="{h}" fill="{t["paper"]}"/>{body}</svg>')


def chevron(cx, cy, s, width, color):
    return (f'<path d="M{cx - s * 0.6:.1f} {cy - s:.1f}L{cx + s * 0.55:.1f} {cy:.1f}L{cx - s * 0.6:.1f} {cy + s:.1f}" '
            f'stroke="{color}" stroke-width="{width:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')


def mark(x, y, size, t):
    r = size / 2
    return f'<circle cx="{x + r}" cy="{y + r}" r="{r}" fill="{t["accent"]}"/>' + chevron(x + r, y + r, size * 0.2, size * 0.1, t["on_accent"])


def logo(x, y, size, t, font):
    return mark(x, y, size, t) + text(x + size + size * 0.35, y + size * 0.72, "open-gtm", font, t["ink"], 700)


def arrow(x1, y, x2, t):
    c = t["ink"]
    return (f'<path d="M{x1} {y}H{x2 - 6}" stroke="{c}" stroke-width="2.2"/>'
            f'<path d="M{x2 - 11} {y - 6}L{x2} {y}L{x2 - 11} {y + 6}" fill="none" stroke="{c}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')


def skill_bars(x0, y0, step, t, size=13):
    out = []
    for i, (name, _) in enumerate(SKILLS):
        y = y0 + i * step
        w = BAR[i]
        out.append(f'<rect x="{x0}" y="{y}" width="{w}" height="18" rx="9" fill="{t["accent"] if i in BLUE_ROWS else t["ink"]}"/>')
        out.append(text(x0 + w + 12, y + 14, name, size, t["ink"], 500, MONO))
    return "".join(out)


def banner(t):
    b = [logo(64, 52, 40, t, 24)]
    b.append(text(64, 180, "Your first and only", 58, t["ink"], 800))
    b.append(text(64, 246, "go-to-market hire.", 58, t["accent"], 800))
    b.append(text(64, 298, "Your agent ships the product. Nine open-source skills make it sell it too:", 18, t["muted"]))
    b.append(text(64, 324, "researched cold email, AI search, SEO, launches and paid ads.", 18, t["muted"]))
    b.append(skill_bars(840, 60, 27, t))
    return frame(1200, 360, t, "open-gtm: your first and only go-to-market hire. Nine open-source skills that make your agent sell.", "".join(b))


def how_it_works(t):
    w, h = 1200, 300
    steps = [
        ("profile", "what you sell, to whom,", "and what proves fit"),
        ("research", "a real, dated fact", "for every prospect"),
        ("draft", "emails, pages, posts", "and listings"),
        ("ship", "inside sending windows", "and daily caps"),
        ("track", "every link tagged,", "source saved at signup"),
        ("learn", "weekly scoreboard,", "change one thing"),
    ]
    bw, gap, x0, y0, bh = 164, 28, 40, 64, 132
    b = [text(40, 40, "HOW IT WORKS", 12, t["muted"], 600, MONO, spacing="1.6")]
    for i, (title, l1, l2) in enumerate(steps):
        x = x0 + i * (bw + gap)
        hot = i == 1
        fill = t["accent"] if hot else t["card"]
        stroke = t["accent"] if hot else t["ink"]
        tc = t["on_accent"] if hot else t["ink"]
        mc = t["on_accent"] if hot else t["muted"]
        b.append(f'<rect x="{x}" y="{y0}" width="{bw}" height="{bh}" rx="14" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        b.append(text(x + 18, y0 + 32, f"0{i + 1}", 12, mc, 600, MONO))
        b.append(text(x + 18, y0 + 64, title, 21, tc, 800))
        b.append(text(x + 18, y0 + 92, l1, 13, mc))
        b.append(text(x + 18, y0 + 110, l2, 13, mc))
        if i < len(steps) - 1:
            b.append(arrow(x + bw + 4, y0 + bh / 2, x + bw + gap - 3, t))
    lx1 = x0 + bw + gap + bw / 2
    lx2 = x0 + 5 * (bw + gap) + bw / 2
    ly = y0 + bh + 46
    b.append(f'<path d="M{lx2} {y0 + bh + 4}V{ly}H{lx1}V{y0 + bh + 12}" fill="none" stroke="{t["ink"]}" stroke-width="2"/>')
    b.append(f'<path d="M{lx1 - 6} {y0 + bh + 15}L{lx1} {y0 + bh + 4}L{lx1 + 6} {y0 + bh + 15}" fill="none" stroke="{t["ink"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    b.append(f'<rect x="{w / 2 - 170}" y="{ly - 14}" width="340" height="28" rx="14" fill="{t["paper"]}"/>')
    b.append(text(w / 2, ly + 5, "every day, on a schedule", 14, t["ink"], 600, anchor="middle"))
    return frame(w, h, t, "How it works: profile, research, draft, ship, track, learn, every day on a schedule", "".join(b))


def first_week(t):
    w, h = 1200, 340
    stages = [
        ("1", "Tracking", "tag links, capture the", "source, prove it works"),
        ("2", "AI answers + SEO", "audit, then fix pages", "in the order that pays"),
        ("3", "Outbound", "researched emails and", "useful public issues"),
        ("4", "Launches", "Show HN, Product Hunt,", "directories, in sequence"),
        ("5", "Paid ads", "small tests, judged on", "tracked signups"),
    ]
    bw, gap, x0, y0, bh = 196, 34, 42, 70, 136
    b = [text(42, 44, "THE FIRST WEEK, IN ORDER", 12, t["muted"], 600, MONO, spacing="1.6")]
    for i, (n, title, l1, l2) in enumerate(stages):
        x = x0 + i * (bw + gap)
        b.append(f'<rect x="{x}" y="{y0}" width="{bw}" height="{bh}" rx="14" fill="{t["card"]}" stroke="{t["ink"]}" stroke-width="2"/>')
        b.append(f'<circle cx="{x + 32}" cy="{y0 + 34}" r="14" fill="{t["ink"]}"/>')
        b.append(text(x + 32, y0 + 39, n, 14, t["paper"], 700, anchor="middle"))
        b.append(text(x + 18, y0 + 82, title, 18, t["ink"], 800))
        b.append(text(x + 18, y0 + 106, l1, 13, t["muted"]))
        b.append(text(x + 18, y0 + 124, l2, 13, t["muted"]))
    for idx, label in [(0, "GATE: TRACKING TEST PASSED"), (3, "GATE: READINESS CHECK")]:
        gx = x0 + idx * (bw + gap) + bw + gap / 2
        b.append(f'<rect x="{gx - 3}" y="{y0 - 12}" width="6" height="{bh + 56}" rx="3" fill="{t["accent"]}"/>')
        b.append(text(gx, y0 + bh + 72, label, 11, t["accent"], 700, MONO, "middle", "1.2"))
    for i in (1, 2):
        x = x0 + i * (bw + gap) + bw
        b.append(arrow(x + 4, y0 + bh / 2, x + gap - 3, t))
    b.append(text(w / 2, h - 18, "SKIP WHAT DOES NOT FIT: OSS OUTREACH ONLY IF YOU TOUCH PUBLIC CODE, SHOW HN ONLY IF PEOPLE CAN TRY IT", 11, t["muted"], 600, MONO, "middle", "0.8"))
    return frame(w, h, t, "The first week in order: tracking, AI answers and SEO, outbound, launches, then paid ads, with gates after tracking and before paid ads", "".join(b))


def skills_map(t):
    w, h = 1200, 580
    cw, ch, gap, x0, y0 = 360, 150, 20, 40, 60
    b = [text(40, 38, "NINE SKILLS", 12, t["muted"], 600, MONO, spacing="1.6")]
    for i, (name, desc) in enumerate(SKILLS):
        x = x0 + (i % 3) * (cw + gap)
        y = y0 + (i // 3) * (ch + gap)
        hot = i in BLUE_ROWS
        b.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="14" fill="{t["card"]}" stroke="{t["ink"]}" stroke-width="2"/>')
        b.append(f'<rect x="{x + 22}" y="{y + 24}" width="{len(name) * 9.1 + 28:.0f}" height="28" rx="14" fill="{t["accent"] if hot else t["ink"]}"/>')
        b.append(text(x + 36, y + 43, name, 15, t["on_accent"] if hot else t["paper"], 600, MONO))
        for j, line in enumerate(textwrap.wrap(desc, 42)):
            b.append(text(x + 24, y + 82 + j * 22, line, 14.5, t["muted"]))
    return frame(w, h, t, "The nine skills: " + ", ".join(n for n, _ in SKILLS), "".join(b))


def icon(t, size=512):
    body = f'<rect width="{size}" height="{size}" fill="{t["accent"]}"/>' + chevron(size / 2, size / 2, size * 0.17, size * 0.075, t["on_accent"])
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}" role="img" aria-label="open-gtm"><title>open-gtm</title>{body}</svg>'


def social_preview(t):
    b = [logo(80, 72, 56, t, 34)]
    b.append(text(80, 300, "Your first and only", 76, t["ink"], 800))
    b.append(text(80, 386, "go-to-market hire.", 76, t["accent"], 800))
    b.append(text(80, 460, "Nine open-source skills that make your AI agent sell:", 26, t["muted"]))
    b.append(text(80, 496, "researched cold email, AI search, SEO, launches and paid ads.", 26, t["muted"]))
    b.append(skill_bars(940, 92, 30, t, 14))
    return frame(1280, 640, t, "open-gtm: your first and only go-to-market hire", "".join(b))


def main():
    os.makedirs(OUT, exist_ok=True)
    for theme, t in THEMES.items():
        for name, fn in [("banner", banner), ("how-it-works", how_it_works), ("first-week", first_week), ("skills-map", skills_map)]:
            with open(os.path.join(OUT, f"{name}-{theme}.svg"), "w", encoding="utf-8") as f:
                f.write(fn(t) + "\n")
    with open(os.path.join(OUT, "icon.svg"), "w", encoding="utf-8") as f:
        f.write(icon(THEMES["light"]) + "\n")
    with open(os.path.join(OUT, "social-preview.svg"), "w", encoding="utf-8") as f:
        f.write(social_preview(THEMES["light"]) + "\n")
    print("assets written to", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
