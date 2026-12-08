#!/usr/bin/env python3
"""Render an SVG or HTML file to PNG with headless Chrome.

Usage: python3 tools/render_png.py <in.svg|in.html> <out.png> <width> <height>
"""
import os
import shutil
import subprocess
import sys
import tempfile

CANDIDATES = [
    os.environ.get("CHROME", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
]


def find_chrome():
    for c in CANDIDATES:
        if c and (os.path.isfile(c) or shutil.which(c)):
            return c if os.path.isfile(c) else shutil.which(c)
    sys.exit("Chrome not found. Set CHROME to its path.")


def render(src, out, width, height, scale=1):
    src = os.path.abspath(src)
    with tempfile.TemporaryDirectory() as tmp:
        page = src
        if src.endswith(".svg"):
            page = os.path.join(tmp, "page.html")
            with open(page, "w", encoding="utf-8") as f:
                f.write(f'<html><body style="margin:0"><img src="file://{src}" width="{width}" height="{height}"></body></html>')
        subprocess.run([find_chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/profile",
                        f"--force-device-scale-factor={scale}", f"--window-size={width},{height}",
                        f"--screenshot={os.path.abspath(out)}", "file://" + page],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    render(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    print("wrote", sys.argv[2])
