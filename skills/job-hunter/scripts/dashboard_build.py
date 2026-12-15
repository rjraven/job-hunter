"""Build dashboard.html from tracker.md, learn.md, profile.md and applications/.

  python dashboard_build.py [--dir .] [--out dashboard.html] [--open]

The result is one self-contained HTML file (no internet needed). Every piece of
text from the user's files is put into the page as plain text, never as HTML.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (TEMPLATES, inline_tokens, json_for_script, load_profile, load_tracker,  # noqa: E402
                    parse_learn, read_text, render, safe_url, skip_items, use_utf8_output, write_text)

QUOTE = re.compile(r'["“”]([^"“”]{2,400})["“”]')


def split_reason(reason: str) -> tuple[str, str, bool]:
    """'SCAM: upfront fee: "pay PHP 1,500"' -> ('upfront fee', 'pay PHP 1,500', True)."""
    scam = reason.upper().startswith("SCAM")
    text = re.sub(r"^\s*SCAM\s*:?\s*", "", reason, flags=re.I) if scam else reason
    m = QUOTE.search(text)
    flag = m.group(1).strip() if m else ""
    rest = QUOTE.sub("", text).strip().rstrip(":").strip() if m else text.strip()
    return rest, flag, scam


def read_answers(folder: Path, base: Path) -> tuple[list[dict], str, str]:
    """Answers, cover letter and interview prep sheet from applications/<company>-<role>/
    (only inside the working folder)."""
    try:
        target = (base / folder).resolve()
        target.relative_to(base.resolve())
    except (ValueError, OSError):
        return [], "", ""
    answers: list[dict] = []
    letter = ""
    if target.is_file():
        target = target.parent
    a = target / "answers.json"
    if a.is_file():
        try:
            raw = json.loads(read_text(a))
            if isinstance(raw, dict):
                answers = [{"q": str(k), "a": str(v)} for k, v in raw.items()]
            elif isinstance(raw, list):
                for item in raw:
                    if isinstance(item, dict):
                        q = item.get("question") or item.get("q") or ""
                        ans = item.get("answer") or item.get("a") or ""
                        answers.append({"q": str(q), "a": str(ans)})
        except (json.JSONDecodeError, UnicodeDecodeError):
            answers = [{"q": "answers.json", "a": "This file could not be read (it is not valid JSON)."}]
    c = target / "cover-letter.md"
    if c.is_file():
        letter = read_text(c).strip()
    prep_file = target / "interview-prep.md"
    prep = re.sub(r"<!--.*?-->", "", read_text(prep_file), flags=re.S).strip() if prep_file.is_file() else ""
    return answers, letter, prep


def build_data(folder: Path, demo: bool = False, demo_note: str = "") -> dict:
    tracker = load_tracker(folder / "tracker.md")
    learn = parse_learn(read_text(folder / "learn.md")) if (folder / "learn.md").exists() else {}
    name = ""
    if (folder / "profile.md").exists():
        try:
            name = load_profile(folder / "profile.md").name
        except (OSError, UnicodeDecodeError):
            name = ""
    name = re.sub(r"\s*\((?:fictional|demo)[^)]*\)\s*$", "", name, flags=re.I)
    rows, skipped = [], []
    for r in tracker.rows:
        if r.is_skip_batch:
            search = re.sub(r"^\s*search\s*:\s*", "", r.job, flags=re.I)
            for item in skip_items(r.notes):
                reason, flag, scam = split_reason(item["reason"])
                skipped.append({"date": r.date, "site": r.site, "search": search, "company": item["company"],
                                "role": item["role"], "reason": reason, "flagText": flag, "scam": scam})
            continue
        answers, letter, prep = read_answers(Path(r.answers), folder) if r.answers.strip() else ([], "", "")
        rows.append({
            "num": r.num, "date": r.date, "site": r.site, "jobId": r.job_id, "url": safe_url(r.url),
            "company": r.company_name or "(no company)", "aliases": r.aliases, "role": r.role, "pay": r.pay,
            "status": r.status, "notes": r.notes.replace("<br>", "\n"), "answers": answers, "coverLetter": letter, "prep": prep,
            "learn": learn.get(r.num.lstrip("#")),
        })
    sources = [n for n in ("tracker.md", "learn.md", "profile.md") if (folder / n).exists()]
    return {"name": name, "rows": rows, "skipped": skipped, "warnings": tracker.warnings, "demo": demo,
            "demoNote": demo_note,
            "sources": sources or ["tracker.md"], "built": dt.datetime.now().strftime("%d %b %Y, %H:%M")}


def build(folder: Path, out: Path, demo: bool = False, title: str = "Job search dashboard", demo_note: str = "") -> dict:
    data = build_data(folder, demo, demo_note)
    page = inline_tokens(read_text(TEMPLATES / "dashboard.html"))
    html_out = render(page, {"title": title, "data": json_for_script(data)})
    write_text(out, html_out)
    return data


def main(argv: list[str] | None = None) -> int:
    use_utf8_output()
    p = argparse.ArgumentParser(description="Build dashboard.html from the tracker")
    p.add_argument("--dir", default=".", help="the user's working folder")
    p.add_argument("--out", default="", help="output file (default: dashboard.html in --dir)")
    p.add_argument("--open", action="store_true", help="open it in the default browser")
    p.add_argument("--demo", action="store_true", help="mark the page as fictional demo data")
    p.add_argument("--title", default="Job search dashboard")
    p.add_argument("--demo-note", default="", help="the line that says what in the demo is fictional")
    args = p.parse_args(argv)
    folder = Path(args.dir)
    out = Path(args.out) if args.out else folder / "dashboard.html"
    data = build(folder, out, args.demo, args.title, args.demo_note)
    waiting = sum(1 for r in data["rows"] if r["status"] == "WAITING ON USER")
    print(f"Built {out} ({len(data['rows'])} applications, {len(data['skipped'])} skipped jobs, {waiting} need you)")
    for w in data["warnings"]:
        print(f"warning: tracker.md {w}", file=sys.stderr)
    if args.open:
        webbrowser.open(out.resolve().as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
