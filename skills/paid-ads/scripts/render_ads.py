#!/usr/bin/env python3
"""Render ads at every platform size from one HTML template: the image model makes only the background
plate, and every word, the logo and the product proof are set on top in code.

Usage: render_ads.py ads.json [--out out/ads] [--platforms linkedin,meta] [--html-only] [--date 20261207]

Writes {date}_{platform}_{ad id}_{w}x{h}.png and, where asked, a _clean version with no text or logo
(some placements ban text on images). Needs a local Chrome or Chromium (set CHROME if it is not found).
"""
import argparse
import datetime as dt
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "templates", "ad.html")
SIZES = {
    "linkedin": [(1200, 627), (1200, 1200), (1080, 1350)],
    "meta": [(1080, 1350), (1440, 1440), (1080, 1920)],
    "x": [(1200, 1200), (1200, 628)],
    "reddit": [(1080, 1350), (1080, 1080), (1920, 1080)],
    "google": [(1200, 628), (1200, 1200), (960, 1200)],
}
CHROME = [os.environ.get("CHROME", ""), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
          "/Applications/Chromium.app/Contents/MacOS/Chromium", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]


def shape(w, h):
    r = w / h
    return "story" if r < 0.7 else "portrait" if r < 0.95 else "square" if r < 1.3 else "landscape"


def layout(w, h):
    s = shape(w, h)
    base = min(w, h)
    pad = round(base * 0.06)
    top, bottom = (round(h * 0.14), round(h * 0.35)) if s == "story" else (pad, pad)
    head = {"landscape": 0.085, "square": 0.082, "portrait": 0.08, "story": 0.085}[s] * base
    return {
        "SAFE_TOP": top, "SAFE_BOTTOM": bottom, "SAFE_X": pad,
        "DIRECTION": "row" if s == "landscape" else "column",
        "COPY_FLEX": "1.15" if s == "landscape" else "0 0 auto",
        "PROOF_FLEX": "1" if s == "landscape" else "1 1 auto",
        "COPY_JUSTIFY": "center" if s == "landscape" else "flex-start",
        "GAP": round(base * 0.045), "GAP_SMALL": round(base * 0.025),
        "HEAD_SIZE": round(head), "SUB_SIZE": round(max(36 * base / 1080, base * 0.034)),
        "LOGO_SIZE": round(base * 0.036), "CTA_SIZE": round(base * 0.03),
        "CTA_PAD_Y": round(base * 0.016), "CTA_PAD_X": round(base * 0.03),
        "CARD_PAD": round(base * 0.035), "POINT_SIZE": round(max(36 * base / 1080, base * 0.032)),
        "POINT_GAP": round(base * 0.012), "DOT": round(base * 0.014),
    }


def plate_background(plate, base_dir):
    if not plate:
        return "#f4f1ea"
    if plate.get("image"):
        path = os.path.abspath(os.path.join(base_dir, plate["image"]))
        return f"{plate.get('color', '#000')} url('file://{path}')"
    return plate.get("css", plate.get("color", "#f4f1ea"))


def build(ad, brand, plate, w, h, base_dir, clean=False):
    with open(TEMPLATE, encoding="utf-8") as f:
        doc = f.read()
    values = dict(layout(w, h))
    esc = html.escape
    logo = brand.get("logo")
    logo_html = f'<img src="file://{os.path.abspath(os.path.join(base_dir, logo))}" alt="">' if logo else ""
    lines = ad.get("headline", [])
    head = "".join(f'<span class="accent">{esc(l)}</span>' if i == len(lines) - 1 and len(lines) > 1 else f"{esc(l)} "
                   for i, l in enumerate(lines))
    copy = "" if clean else (
        f'<div class="copy"><div class="logo">{logo_html}{esc(brand.get("name", ""))}</div><h1>{head}</h1>'
        + (f'<p class="sub">{esc(ad["sub"])}</p>' if ad.get("sub") else "")
        + (f'<div class="cta">{esc(ad["cta"])}</div>' if ad.get("cta") else "") + "</div>")
    proof = ad.get("proof", {})
    if proof.get("screenshot"):
        proof_html = f'<div class="proof"><img src="file://{os.path.abspath(os.path.join(base_dir, proof["screenshot"]))}" alt=""></div>'
    elif proof.get("points") and not clean:
        proof_html = '<div class="proof"><div class="card">' + "".join(f"<div>{esc(p)}</div>" for p in proof["points"]) + "</div></div>"
    else:
        proof_html = ""
    values.update({
        "W": w, "H": h, "FONT": brand.get("font", "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"),
        "INK": brand.get("ink", "#121212"), "MUTED": brand.get("muted", "#4a4a4a"), "ACCENT": brand.get("accent", "#2b46ff"),
        "ON_ACCENT": brand.get("on_accent", "#ffffff"), "CARD": brand.get("card", "#ffffff"),
        "PLATE_BG": plate_background(plate, base_dir), "SCRIM": "transparent" if clean else brand.get("scrim", "transparent"),
        "COPY": copy, "PROOF": proof_html,
    })
    for k, v in values.items():
        doc = doc.replace("{{" + k + "}}", str(v))
    return doc


def find_chrome():
    for c in CHROME:
        if c and (os.path.isfile(c) or shutil.which(c)):
            return c if os.path.isfile(c) else shutil.which(c)
    return None


def render(html_path, png_path, w, h, chrome=None):
    chrome = chrome or find_chrome()
    if not chrome:
        raise SystemExit("Chrome not found: set CHROME, or use --html-only")
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}",
                        "--force-device-scale-factor=1", f"--window-size={w},{h}", "--allow-file-access-from-files",
                        f"--screenshot={os.path.abspath(png_path)}", "file://" + os.path.abspath(html_path)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)


def run(spec_path, out_dir, platforms=None, html_only=False, date=None):
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    base_dir = os.path.dirname(os.path.abspath(spec_path))
    date = date or dt.date.today().strftime("%Y%m%d")
    os.makedirs(out_dir, exist_ok=True)
    written = []
    for platform in platforms or spec.get("platforms", list(SIZES)):
        for w, h in SIZES[platform]:
            for ad in spec["ads"]:
                has_shot = bool(ad.get("proof", {}).get("screenshot"))
                variants = [False] + ([True] if has_shot and (ad.get("clean") or platform in spec.get("clean_for", [])) else [])
                for clean in variants:
                    name = f"{date}_{platform}_{ad['id']}_{w}x{h}{'_clean' if clean else ''}"
                    html_path = os.path.join(out_dir, name + ".html")
                    with open(html_path, "w", encoding="utf-8") as f:
                        f.write(build(ad, spec.get("brand", {}), spec.get("plate"), w, h, base_dir, clean))
                    if not html_only:
                        render(html_path, os.path.join(out_dir, name + ".png"), w, h)
                        os.remove(html_path)
                    written.append(name)
    return written


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--out", default=os.path.join("out", "ads"))
    ap.add_argument("--platforms")
    ap.add_argument("--html-only", action="store_true")
    ap.add_argument("--date")
    args = ap.parse_args()
    names = run(args.spec, args.out, args.platforms.split(",") if args.platforms else None, args.html_only, args.date)
    print(f"{len(names)} images in {args.out}")


if __name__ == "__main__":
    main()
