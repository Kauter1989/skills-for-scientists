#!/usr/bin/env python3
"""Build the standalone HTML meeting report from transcript.json + analysis.json.

Standard library only. Part of the meeting-report skill.
Contract: references/report-contract.md. Template: templates/report.html.

Usage:
    python build_report.py --transcript transcript.json --analysis analysis.json \
        -o report.html [--strict]
    python build_report.py --example -o examples/example-report.html --strict
"""
import argparse
import datetime
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_analysis as va  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
STATUS_LABEL = {"agreed": "договорились", "requirement": "требование", "noted": "зафиксировано"}


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def fmt_dur(seconds: float) -> str:
    s = int(round(seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h:
        return f"{h} ч {m:02d} мин {sec:02d} с"
    return f"{m} мин {sec:02d} с"


def chips(timecodes) -> str:
    return "".join(f'<span class="tc">{esc(tc)}</span>' for tc in timecodes or [])


def build(transcript: dict, analysis: dict, transcript_href: str, transcript_label: str) -> str:
    with open(os.path.join(SKILL_DIR, "templates", "report.html"), encoding="utf-8") as f:
        tpl = f.read()

    meeting = analysis.get("meeting", {})
    title = str(meeting.get("title", "Итоги встречи"))
    date = meeting.get("date", "")
    time_ = meeting.get("time", "")
    when = " · ".join(x for x in (date, time_) if x)

    meta = []
    if when:
        meta.append(f"    <div><b>Дата и время</b>{esc(when)}</div>")
    meta.append(f"    <div><b>Длительность записи</b>{esc(fmt_dur(transcript.get('duration', 0)))}</div>")
    for p in meeting.get("participants", []):
        label = p.get("side") or "Участник"
        role = p.get("role") or ""
        name = p.get("name")
        value = " — ".join(x for x in (role, name) if x) or "участник"
        meta.append(f"    <div><b>{esc(label)}</b>{esc(value)}</div>")
    if meeting.get("source_file"):
        meta.append(f"    <div><b>Запись</b>{esc(meeting['source_file'])}</div>")
    meta.append(f'    <div><b>Транскрипт</b><a href="{esc(transcript_href)}">{esc(transcript_label)}</a></div>')

    topics = []
    for t in analysis.get("topics", []):
        pts = "".join(f"<li>{esc(p)}</li>" for p in t.get("points", []))
        topics.append(f'<div class="card"><h3 style="margin-top:0">{esc(t.get("title", ""))} '
                      f'{chips(t.get("timecodes"))}</h3><ul>{pts}</ul></div>')
    topics_html = "\n".join(topics) or '<p class="empty">Темы не выделены.</p>'

    agr = analysis.get("agreements", [])
    if agr:
        rows = []
        for i, a in enumerate(agr, 1):
            status = a.get("status", "agreed")
            tag = f'<span class="tag {esc(status)}">{esc(STATUS_LABEL.get(status, status))}</span>'
            quote = f'<span class="quote">{esc(a.get("quote", ""))}</span>' if a.get("quote") else ""
            rows.append(f"<tr><td>{i}</td><td>{tag} {esc(a.get('text', ''))}{quote}</td>"
                        f"<td>{esc(a.get('who', ''))}</td><td>{chips(a.get('timecodes'))}</td></tr>")
        agreements_html = ('<table><tr><th style="width:4%">№</th><th style="width:52%">Договорённость</th>'
                           '<th style="width:22%">Кто исполняет</th><th style="width:22%">Таймкоды</th></tr>'
                           + "".join(rows) + "</table>")
    else:
        agreements_html = '<p class="empty">Договорённости не зафиксированы.</p>'

    oq = analysis.get("open_questions", [])
    if oq:
        rows = []
        for q in oq:
            rows.append(f"<tr><td>{esc(q.get('question', ''))}</td>"
                        f"<td>{esc(q.get('status', ''))}</td><td>{chips(q.get('timecodes'))}</td></tr>")
        open_html = ('<table><tr><th style="width:40%">Вопрос</th><th>Статус / комментарий</th>'
                     '<th style="width:20%">Таймкоды</th></tr>' + "".join(rows) + "</table>")
    else:
        open_html = '<p class="empty">Открытые вопросы не зафиксированы.</p>'

    steps = analysis.get("next_steps", [])
    if steps:
        items = "".join(f"<li><b>{esc(s.get('who', ''))}:</b> {esc(s.get('action', ''))} "
                        f"{chips(s.get('timecodes'))}</li>" for s in steps)
        steps_html = f'<div class="card"><ol>{items}</ol></div>'
    else:
        steps_html = '<p class="empty">Следующие шаги не зафиксированы.</p>'

    asr = analysis.get("asr", {})
    methodology = (f"автоматическая транскрибация {asr.get('engine', 'faster-whisper')} "
                   f"(модель {asr.get('model', transcript.get('model', '—'))}, "
                   f"язык {asr.get('language', transcript.get('language', '—'))}); "
                   f"{len(transcript.get('segments', []))} сегментов; "
                   f"сборка отчёта {datetime.date.today().isoformat()}")

    warnings = " ".join(str(w) for w in analysis.get("warnings", [])) or \
        "Спикеры не разделены автоматически; атрибуция по содержанию."

    repl = {
        "{{title}}": esc(title + (f" · {date}" if date else "")),
        "{{meta_rows}}": "\n".join(meta),
        "{{summary}}": esc(analysis.get("summary", "")),
        "{{warnings}}": esc(warnings),
        "{{topics}}": topics_html,
        "{{agreements}}": agreements_html,
        "{{open}}": open_html,
        "{{steps}}": steps_html,
        "{{methodology}}": esc(methodology),
        "{{transcript_href}}": esc(transcript_href),
        "{{transcript_label}}": esc(transcript_label),
    }
    for k, v in repl.items():
        tpl = tpl.replace(k, v)
    return tpl


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--transcript")
    ap.add_argument("--analysis")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--example", action="store_true",
                    help="use examples/example-transcript.json and example-analysis.json")
    args = ap.parse_args()

    if args.example:
        args.transcript = os.path.join(SKILL_DIR, "examples", "example-transcript.json")
        args.analysis = os.path.join(SKILL_DIR, "examples", "example-analysis.json")
    if not args.transcript or not args.analysis:
        ap.error("--transcript and --analysis are required (or use --example)")

    with open(args.transcript, encoding="utf-8") as f:
        transcript = json.load(f)
    with open(args.analysis, encoding="utf-8") as f:
        analysis = json.load(f)

    fails, warns = va.check(transcript, analysis, strict=args.strict)
    for w in warns:
        print("WARN:", w)
    if fails:
        for e in fails:
            print("FAIL:", e)
        print(f"RESULT: FAIL ({len(fails)} violations) — report not written")
        return 1

    txt_sibling = os.path.splitext(args.transcript)[0] + ".txt"
    if os.path.exists(txt_sibling):
        href, label = os.path.basename(txt_sibling), os.path.basename(txt_sibling)
    else:
        href = label = os.path.basename(args.transcript)

    out_html = build(transcript, analysis, href, label)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(out_html)
    print(f"OK: {args.out} ({len(out_html)} bytes, agreements={len(analysis.get('agreements', []))}, "
          f"strict={args.strict}, warnings={len(warns)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
