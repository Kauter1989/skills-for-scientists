#!/usr/bin/env python3
"""Export the report HTML to PDF via headless Chrome/Edge print-to-pdf.

Standard library only. Requires an installed Chrome or Edge browser; exits with
code 2 and a clear message when none is found (the HTML remains the artifact).
Verifies the result: non-empty file starting with %PDF-.

Usage:
    python make_pdf.py report.html -o report.pdf [--browser PATH] [--timeout 120]
"""
import argparse
import os
import pathlib
import shutil
import subprocess
import sys

CANDIDATES = [
    # Windows
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    # Linux
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/microsoft-edge",
    # macOS
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]
WHICH = ["msedge", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"]


def find_browser(explicit=None):
    if explicit:
        return explicit if os.path.exists(explicit) else None
    for name in WHICH:
        p = shutil.which(name)
        if p:
            return p
    for p in CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html_file")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--browser", default=None, help="explicit path to Chrome/Edge binary")
    ap.add_argument("--timeout", type=int, default=120)
    args = ap.parse_args()

    src = pathlib.Path(args.html_file).resolve()
    if not src.exists():
        print(f"ERROR: HTML not found: {src}")
        return 1
    browser = find_browser(args.browser)
    if not browser:
        print("ERROR: no Chrome/Edge browser found; PDF export unavailable. "
              "Install a browser or pass --browser PATH. The HTML report remains the artifact.")
        return 2

    out = pathlib.Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [browser, "--headless", "--disable-gpu", "--no-pdf-header-footer",
           "--virtual-time-budget=8000", f"--print-to-pdf={out}", src.as_uri()]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=args.timeout)
    except subprocess.TimeoutExpired:
        print(f"ERROR: browser timed out after {args.timeout}s")
        return 1
    if proc.returncode != 0:
        tail = (proc.stderr or b"").decode("utf-8", "replace")[-500:]
        print(f"ERROR: browser exit {proc.returncode}: {tail}")
        return 1
    if not out.exists() or out.stat().st_size == 0:
        print("ERROR: PDF was not created or is empty")
        return 1
    with open(out, "rb") as f:
        head = f.read(5)
    if head != b"%PDF-":
        print(f"ERROR: output is not a PDF (header {head!r})")
        return 1
    print(f"OK: {out} ({out.stat().st_size} bytes, header %PDF-)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
