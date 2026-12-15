"""Run the job-hunter evals and print the score.

  python evals/run_evals.py            (from the skill folder)
  python evals/run_evals.py --json results.json

Three parts:
  1. 20 fictional job posts -> APPLY / SKIP (reason) / SCAM (flags)
  2. 5 tracker duplicate cases
  3. 5 form-filling scenario checklists (structure check)

A post counts as correct only when the verdict matches AND, for SKIP, the
expected reason is among the reasons found, AND, for SCAM, every expected flag
was raised and no flag listed under "not_flags" was raised. Exit code 1 if anything is missed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from common import load_profile, load_tracker, read_text, use_utf8_output  # noqa: E402
from jobpost import post_from_dict  # noqa: E402
from tracker import check  # noqa: E402
from triage import triage  # noqa: E402


def run_posts() -> tuple[list[dict], int]:
    data = json.loads(read_text(HERE / "job-posts.json"))
    profile = load_profile(HERE / data["profile"])
    results = []
    for d in data["posts"]:
        post = post_from_dict(d)
        r = triage(post, profile)
        exp = d["expected"]
        ok = r["verdict"] == exp["verdict"]
        why = ""
        if ok and exp["verdict"] == "SKIP" and exp.get("reason") not in r["codes"]:
            ok, why = False, f"expected reason {exp['reason']}, got {', '.join(r['codes']) or 'none'}"
        if ok and exp["verdict"] == "SCAM":
            missing = [f for f in exp.get("flags", []) if f not in r["codes"]]
            wrong = [f for f in exp.get("not_flags", []) if f in r["codes"]]
            if missing:
                ok, why = False, f"missing flag(s) {', '.join(missing)}; got {', '.join(r['codes'])}"
            elif wrong:
                ok, why = False, f"flag(s) that should not be raised: {', '.join(wrong)}"
        if not ok and not why:
            got = r["verdict"] + (f" ({', '.join(r['codes'])})" if r["codes"] else "")
            detail = "; ".join(r["reasons"][:2])
            why = f"expected {exp['verdict']}, got {got}" + (f": {detail}" if detail else "")
        results.append({"id": d["id"], "title": d["title"], "why_case": d["why"], "expected": exp,
                        "verdict": r["verdict"], "codes": r["codes"], "score": r["score"],
                        "correct": ok, "miss": why})
    return results, len(data["posts"])


def run_duplicates() -> tuple[list[dict], int]:
    data = json.loads(read_text(HERE / "duplicates.json"))
    tracker = load_tracker(HERE / data["tracker"])
    results = []
    for c in data["cases"]:
        q = c["query"]
        r = check(tracker, q["company"], q["role"], q.get("aliases", []), q.get("job_id", ""),
                  q.get("url", ""), q.get("site", ""))
        got = "duplicate" if r["duplicates"] else "new"
        why = "; ".join(d["why"] for d in r["duplicates"]) or "; ".join(n["why"] for n in r["notes"])
        results.append({"id": c["id"], "why_case": c["why"], "expected": c["expected"], "got": got,
                        "correct": got == c["expected"], "detail": why})
    return results, len(data["cases"])


def run_forms() -> tuple[list[dict], int]:
    text = read_text(HERE / "form-scenarios.md")
    scenarios = re.split(r"^## ", text, flags=re.M)[1:]
    results = []
    for s in scenarios:
        title = s.splitlines()[0].strip()
        has = {k: bool(re.search(rf"^### {k}", s, re.M)) for k in ("Fill", "Stop for the user", "Never")}
        items = len(re.findall(r"^- \[ \]", s, re.M))
        ok = all(has.values()) and items >= 6
        results.append({"id": title.split(".")[0].strip(), "title": title, "correct": ok,
                        "checklist_items": items, "sections": has})
    return results, len(results)


def main(argv: list[str] | None = None) -> int:
    use_utf8_output()
    p = argparse.ArgumentParser(description="Run the job-hunter evals")
    p.add_argument("--json", help="also write the results to this JSON file")
    args = p.parse_args(argv)

    t0 = time.perf_counter()
    posts, n_posts = run_posts()
    dups, n_dups = run_duplicates()
    forms, n_forms = run_forms()
    elapsed = time.perf_counter() - t0

    ok_posts = sum(r["correct"] for r in posts)
    ok_dups = sum(r["correct"] for r in dups)
    ok_forms = sum(r["correct"] for r in forms)

    print(f"Job posts:        {ok_posts}/{n_posts} correct")
    for r in posts:
        if not r["correct"]:
            print(f"  MISS {r['id']} {r['title']} ({r['why_case']}): {r['miss']}")
    print(f"Duplicate checks: {ok_dups}/{n_dups} correct")
    for r in dups:
        if not r["correct"]:
            print(f"  MISS {r['id']} ({r['why_case']}): expected {r['expected']}, got {r['got']} {r['detail']}")
    print(f"Form scenarios:   {ok_forms}/{n_forms} complete checklists")
    for r in forms:
        if not r["correct"]:
            print(f"  MISS {r['title']}: sections {r['sections']}, {r['checklist_items']} items")
    total_ok, total = ok_posts + ok_dups + ok_forms, n_posts + n_dups + n_forms
    print(f"TOTAL:            {total_ok}/{total}  ({elapsed:.2f} s)")

    if args.json:
        Path(args.json).write_text(json.dumps({
            "date": dt.date.today().isoformat(), "posts": posts, "duplicates": dups, "forms": forms,
            "score": {"posts": [ok_posts, n_posts], "duplicates": [ok_dups, n_dups], "forms": [ok_forms, n_forms],
                      "total": [total_ok, total]}}, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0 if total_ok == total else 1


if __name__ == "__main__":
    sys.exit(main())
