#!/usr/bin/env python3
"""Validate analysis.json against transcript.json (evidence rules).

Standard library only. Part of the meeting-report skill.
Contract: references/report-contract.md.

Usage:
    python validate_analysis.py transcript.json analysis.json [--strict]
"""
import argparse
import json
import re
import sys

TS_RE = re.compile(r"^(?:(\d+):)?([0-5]?\d):([0-5]\d)$")


def norm(s: str) -> str:
    """Normalize for quote matching: collapse whitespace, casefold, yo->ye."""
    return " ".join(str(s).split()).casefold().replace("ё", "е")


def parse_ts(tc: str):
    """'MM:SS' or 'H:MM:SS' -> seconds, or None if invalid."""
    m = TS_RE.match(str(tc).strip())
    if not m:
        return None
    h, mm, ss = m.groups()
    return int(h or 0) * 3600 + int(mm) * 60 + int(ss)


def collect_timecodes(analysis: dict):
    for t in analysis.get("topics", []):
        yield from t.get("timecodes", [])
    for a in analysis.get("agreements", []):
        yield from a.get("timecodes", [])
    for q in analysis.get("open_questions", []):
        yield from q.get("timecodes", [])
    for s in analysis.get("next_steps", []):
        yield from s.get("timecodes", [])


def check(transcript: dict, analysis: dict, strict: bool = False):
    """Return (failures, warnings) as lists of strings."""
    fails, warns = [], []

    def req(ok, msg):
        if not ok:
            (fails if strict else warns).append(msg)

    duration = float(transcript.get("duration", 0))
    segments = transcript.get("segments", [])
    req(duration > 0, "transcript.duration must be > 0")
    req(bool(segments), "transcript.segments must not be empty")
    for i, s in enumerate(segments):
        if not (0 <= s.get("start", -1) <= s.get("end", -1) <= duration + 1):
            req(False, f"segment {i}: invalid start/end vs duration")

    full_text = norm(" ".join(s.get("text", "") for s in segments))
    reliable_text = norm(" ".join(s.get("text", "") for s in segments
                                  if float(s.get("no_speech", 0)) <= 0.8))

    meeting = analysis.get("meeting", {})
    req(bool(str(meeting.get("title", "")).strip()), "meeting.title is empty")
    req(bool(str(analysis.get("summary", "")).strip()), "summary is empty")

    topics = analysis.get("topics", [])
    req(len(topics) >= 1, "at least one topic is required")
    for i, t in enumerate(topics):
        req(bool(str(t.get("title", "")).strip()), f"topic {i}: title is empty")
        req(len(t.get("points", [])) >= 1, f"topic {i}: no points")
        req(len(t.get("timecodes", [])) >= 1, f"topic {i}: no timecodes")

    for i, a in enumerate(analysis.get("agreements", [])):
        req(bool(str(a.get("text", "")).strip()), f"agreement {i}: text is empty")
        req(bool(str(a.get("who", "")).strip()), f"agreement {i}: who is empty")
        req(len(a.get("timecodes", [])) >= 1, f"agreement {i}: no timecodes")
        quote = str(a.get("quote", ""))
        req(len(quote.strip()) >= 8, f"agreement {i}: quote missing or < 8 chars")
        nq = norm(quote)
        if nq and nq not in reliable_text:
            if nq in full_text:
                req(False, f"agreement {i}: quote comes from an unreliable (no_speech>0.8) segment")
            else:
                req(False, f"agreement {i}: quote is not a transcript substring")

    for tc in collect_timecodes(analysis):
        sec = parse_ts(tc)
        req(sec is not None, f"invalid timecode format: {tc!r}")
        if sec is not None:
            req(sec <= duration + 1, f"timecode {tc} exceeds recording duration")

    req(isinstance(analysis.get("open_questions"), list), "open_questions must be a list")
    req(isinstance(analysis.get("next_steps"), list), "next_steps must be a list")
    req(len(analysis.get("warnings", [])) >= 1, "warnings must not be empty (attribution disclaimer)")

    for i, p in enumerate(meeting.get("participants", [])):
        name = p.get("name")
        if name:
            req(norm(name) in full_text,
                f"participant {i}: name {name!r} does not occur in the transcript")

    return fails, warns


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("transcript")
    ap.add_argument("analysis")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    with open(args.transcript, encoding="utf-8") as f:
        transcript = json.load(f)
    with open(args.analysis, encoding="utf-8") as f:
        analysis = json.load(f)

    fails, warns = check(transcript, analysis, strict=args.strict)
    for w in warns:
        print("WARN:", w)
    for e in fails:
        print("FAIL:", e)
    n_ag = len(analysis.get("agreements", []))
    print(f"segments={len(transcript.get('segments', []))} agreements={n_ag} "
          f"topics={len(analysis.get('topics', []))} "
          f"open_questions={len(analysis.get('open_questions', []))} "
          f"next_steps={len(analysis.get('next_steps', []))}")
    if fails:
        print(f"RESULT: FAIL ({len(fails)} violations, strict={args.strict})")
        return 1
    print(f"RESULT: PASS (strict={args.strict}, warnings={len(warns)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
