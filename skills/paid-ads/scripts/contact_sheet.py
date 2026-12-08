#!/usr/bin/env python3
"""A contact sheet of rendered ads, small enough to judge them at the size people see them.

Usage: contact_sheet.py out/ads [--out out/ads/contact-sheet.png] [--tile 300] [--html-only]

Ads are shown at about a quarter of their size, grouped by file name, with each name under it: an ad
that does not read at this size will not read on a phone.
"""
import argparse
import html
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_ads import render  # noqa: E402


def build(folder, files, tile=300, cols=4):
    cells = []
    for name in files:
        cells.append(f'<figure><img src="file://{os.path.abspath(os.path.join(folder, name))}"><figcaption>{html.escape(name)}</figcaption></figure>')
    width = cols * (tile + 24) + 24
    rows = math.ceil(len(files) / cols) or 1
    height = rows * (tile + 70) + 24
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;padding:12px;width:{width}px;background:#fff;font:12px/1.3 ui-monospace,Menlo,monospace;color:#333;display:flex;flex-wrap:wrap}}
figure{{margin:12px;width:{tile}px}}img{{width:{tile}px;height:{tile}px;object-fit:contain;background:#f2f2f2;display:block}}
figcaption{{margin-top:6px;word-break:break-all}}</style></head><body>{''.join(cells)}</body></html>"""
    return doc, width, height


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--out")
    ap.add_argument("--tile", type=int, default=300)
    ap.add_argument("--html-only", action="store_true")
    args = ap.parse_args()
    files = sorted(f for f in os.listdir(args.folder) if f.endswith(".png") and not f.startswith("contact-sheet"))
    if not files:
        sys.exit(f"No PNG files in {args.folder}")
    doc, w, h = build(args.folder, files, args.tile)
    out = args.out or os.path.join(args.folder, "contact-sheet.png")
    html_path = out[:-4] + ".html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(doc)
    if not args.html_only:
        render(html_path, out, w, h)
        os.remove(html_path)
    print(out if not args.html_only else html_path)


if __name__ == "__main__":
    main()
