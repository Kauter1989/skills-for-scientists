#!/usr/bin/env python3
"""Check the meeting report HTML: standalone (no external resources), required
sections, timecode chips, attribution disclaimer.

Standard library only. Part of the meeting-report skill.

Usage:
    python check_report.py report.html
"""
import argparse
import re
import sys
from html.parser import HTMLParser

REQUIRED_IDS = {"summary", "topics", "agreements", "open", "steps"}
EXTERNAL_RE = re.compile(r"^(https?:)?//", re.IGNORECASE)


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.external = []
        self.tc_count = 0
        self.text_parts = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if "id" in d:
            self.ids.add(d["id"])
        for key in ("src", "href", "action", "data", "poster"):
            val = d.get(key)
            if val and EXTERNAL_RE.match(val.strip()):
                self.external.append(f"{tag}[{key}]={val}")
        classes = (d.get("class") or "").split()
        if "tc" in classes:
            self.tc_count += 1
        if tag == "style":
            self._in_style = True

    def handle_data(self, data):
        self.text_parts.append(data)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html_file")
    args = ap.parse_args()

    with open(args.html_file, encoding="utf-8") as f:
        content = f.read()

    c = Collector()
    c.feed(content)
    text = " ".join(c.text_parts).casefold()

    problems = []
    missing = REQUIRED_IDS - c.ids
    if missing:
        problems.append(f"missing sections: {sorted(missing)}")
    if c.external:
        problems.append(f"external resources: {c.external}")
    if c.tc_count == 0:
        problems.append("no timecode chips (class=tc) found")
    if "спикеры" not in text and "атрибуц" not in text:
        problems.append("attribution disclaimer not found")
    if "<script" in content.casefold():
        problems.append("script tags are not allowed in the standalone report")

    print(f"sections: {sorted(REQUIRED_IDS & c.ids)}")
    print(f"timecode chips: {c.tc_count}")
    print(f"external resources: {'none' if not c.external else c.external}")
    if problems:
        for p in problems:
            print("FAIL:", p)
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
