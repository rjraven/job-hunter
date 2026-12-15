"""Add, update and check rows in tracker.md.

  python tracker.py init
  python tracker.py check "<company>" "<role>" [--aliases "A, B"] [--job-id ID] [--url URL] [--site SITE]
  python tracker.py add --site S --company C --role R [--aliases "A, B"] [--job-id ID] [--url URL] [--pay P] [--status FOUND] [--notes N]
  python tracker.py update <#> [--status S] [--notes N] [--answers PATH] [--pay P]
  python tracker.py skip-batch --site S --search "what was searched" --item "Company / Role / reason" [--item ...]
  python tracker.py list [--status S]

`check` prints NO MATCH (exit code 0) or POSSIBLE DUPLICATE (exit code 1).
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (STATUSES, TEMPLATES, Row, Tracker, escape_cell, fold,  # noqa: E402
                    load_tracker, normalize_status, render_tracker, skip_items, use_utf8_output,
                    write_text)

# ---------------------------------------------------------------- matching

COMPANY_SUFFIXES = {
    "inc", "incorporated", "llc", "ltd", "limited", "corp", "corporation", "co", "company",
    "gmbh", "pty", "plc", "sa", "srl", "bv", "ag", "ab", "oy", "kk", "pte", "sdn", "bhd",
    "group", "holdings", "the", "opc", "ph", "philippines", "international", "intl",
}

ROLE_ABBREVIATIONS = {
    "qa": "quality assurance", "sr": "senior", "jr": "junior", "va": "virtual assistant",
    "csr": "customer service representative", "dev": "developer", "eng": "engineer",
    "mgr": "manager", "assoc": "associate", "asst": "assistant", "admin": "administrative",
    "ops": "operations", "hr": "human resources", "ui": "user interface", "ux": "user experience",
    "swe": "software engineer", "sde": "software developer", "pm": "project manager",
}

ROLE_NOISE = {
    "remote", "wfh", "work", "from", "home", "urgent", "hiring", "now", "full", "part", "time",
    "fulltime", "parttime", "contract", "contractor", "freelance", "temporary", "temp", "permanent",
    "junior", "senior", "entry", "level", "mid", "i", "ii", "iii", "1", "2", "3", "the", "a", "an",
    "for", "and", "of", "with", "in", "at", "to", "ph", "philippines", "worldwide", "global", "anywhere",
}


def norm_company(name: str) -> str:
    tokens = re.sub(r"[^a-z0-9& ]+", " ", fold(name)).split()
    tokens = [t for t in tokens if t not in COMPANY_SUFFIXES]
    return " ".join(tokens)


def company_match(a: str, b: str) -> bool:
    na, nb = norm_company(a), norm_company(b)
    if not na or not nb:
        return False
    if na == nb or na.replace(" ", "") == nb.replace(" ", ""):
        return True
    ta, tb = na.split(), nb.split()
    small, big = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    # "Lumen Ridge" vs "Lumen Ridge Software": the shorter name must be specific enough
    if set(small) <= set(big) and (len(small) >= 2 or len(small[0]) >= 5):
        return big[: len(small)] == small
    return False


def role_tokens(role: str) -> set[str]:
    words = re.sub(r"[^a-z0-9+#. ]+", " ", fold(role)).split()
    out: list[str] = []
    for w in words:
        w = w.strip(".")
        out.extend(ROLE_ABBREVIATIONS.get(w, w).split())
    return {w for w in out if w and w not in ROLE_NOISE}


def role_match(a: str, b: str) -> bool:
    ta, tb = role_tokens(a), role_tokens(b)
    if not ta or not tb:
        return False
    if ta <= tb or tb <= ta:
        return True
    return len(ta & tb) / len(ta | tb) >= 0.6


ID_PARAMS = ("jk", "gh_jid", "currentjobid", "jobid", "job_id", "id", "lever-via", "vjk")


def ids_from(job_id: str, url: str) -> set[str]:
    """Collect comparable job IDs from an ID string and a URL."""
    found: set[str] = set()
    if job_id:
        found.add(re.sub(r"[^a-z0-9]", "", job_id.lower()))
    if url:
        try:
            u = urlparse(url.strip())
        except ValueError:
            u = None
        if u and u.netloc:
            for key, vals in parse_qs(u.query).items():
                if key.lower() in ID_PARAMS:
                    found.update(re.sub(r"[^a-z0-9]", "", v.lower()) for v in vals)
            segments = [s for s in u.path.split("/") if s]
            for seg in segments[-2:]:
                if re.search(r"\d", seg) and len(seg) >= 5:
                    found.add(re.sub(r"[^a-z0-9]", "", seg.lower()))
    return {f for f in found if len(f) >= 4}


def norm_url(url: str) -> str:
    try:
        u = urlparse(url.strip())
    except ValueError:
        return ""
    if not u.netloc:
        return ""
    host = u.netloc.lower().removeprefix("www.")
    return host + u.path.rstrip("/").lower()


def check(tracker: Tracker, company: str, role: str, aliases: list[str] | None = None,
          job_id: str = "", url: str = "", site: str = "") -> dict:
    """Return {'duplicates': [...], 'notes': [...]} with a reason for each match."""
    names = [company] + [a for a in (aliases or []) if a.strip()]
    new_ids = ids_from(job_id, url)
    new_url = norm_url(url) if url else ""
    duplicates, notes = [], []

    for row in tracker.rows:
        if row.is_skip_batch:
            for item in skip_items(row.notes):
                if item["company"] and any(company_match(n, item["company"]) for n in names) \
                        and (not item["role"] or role_match(role, item["role"])):
                    notes.append({"row": row, "why": f"skipped before ({row.date}): {item['reason']}"})
            continue
        why = []
        row_names = [row.company_name] + row.aliases
        id_hit = new_ids & ids_from(row.job_id, row.url)
        if id_hit:
            why.append(f"same job ID ({sorted(id_hit)[0]})")
        elif new_url and row.url and norm_url(row.url) == new_url:
            why.append("same job URL")
        matched_name = next(((n, rn) for n in names for rn in row_names if company_match(n, rn)), None)
        same_role = role_match(role, row.role)
        if matched_name:
            n, rn = matched_name
            label = "company" if rn == row.company_name and n == company else "company alias"
            why_company = f'{label} "{rn}" matches "{n}"'
            if same_role:
                why.append(why_company)
                why.append(f'role "{row.role}" matches "{role}"')
                if site and row.site and fold(site) != fold(row.site):
                    why.append(f"same role on another site ({row.site})")
            elif not id_hit:
                notes.append({"row": row, "why": f"same company, different role ({row.role})"})
        if why and (id_hit or (matched_name and same_role) or "same job URL" in why):
            duplicates.append({"row": row, "why": "; ".join(why)})
    return {"duplicates": duplicates, "notes": notes}


def describe(row: Row) -> str:
    return f"#{row.num} · {row.date} · {row.site} · {row.company} · {row.role} · {row.status}"


# ---------------------------------------------------------------- writing

def today() -> str:
    return dt.date.today().isoformat()


def next_number(tracker: Tracker, skip: bool = False) -> str:
    if skip:
        nums = [int(r.num[1:]) for r in tracker.rows if r.is_skip_batch and r.num[1:].isdigit()]
        return f"S{max(nums, default=0) + 1}"
    nums = [int(r.num) for r in tracker.rows if r.num.isdigit()]
    return str(max(nums, default=0) + 1)


def job_cell(job_id: str, url: str) -> str:
    if job_id and url:
        return f"[{job_id}]({url})"
    return url or job_id


def company_cell(company: str, aliases: list[str]) -> str:
    aliases = [a for a in aliases if a.strip()]
    return f"{company} (aka {', '.join(aliases)})" if aliases else company


def ensure_files(folder: Path) -> list[str]:
    made = []
    for name in ("tracker.md", "learn.md"):
        target = folder / name
        if not target.exists():
            shutil.copyfile(TEMPLATES / f"{Path(name).stem}.template.md", target)
            made.append(name)
    return made


def save(tracker: Tracker, path: Path) -> None:
    write_text(path, render_tracker(tracker))


def split_aliases(value: str | None) -> list[str]:
    return [a.strip() for a in re.split(r"[,;]", value or "") if a.strip()]


def main(argv: list[str] | None = None) -> int:
    use_utf8_output()
    p = argparse.ArgumentParser(description="Add, update and check rows in tracker.md")
    p.add_argument("--dir", default=".", help="the user's working folder (default: here)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="create tracker.md and learn.md if missing")

    c = sub.add_parser("check", help="look for duplicates before applying")
    c.add_argument("company")
    c.add_argument("role")
    c.add_argument("aliases_pos", nargs="?", default="", help=argparse.SUPPRESS)
    c.add_argument("--aliases", default="")
    c.add_argument("--job-id", default="")
    c.add_argument("--url", default="")
    c.add_argument("--site", default="")

    a = sub.add_parser("add", help="add an application row")
    for name in ("site", "company", "role"):
        a.add_argument(f"--{name}", required=True)
    for name in ("aliases", "job-id", "url", "pay", "notes", "answers", "date"):
        a.add_argument(f"--{name}", default="")
    a.add_argument("--status", default="FOUND")
    a.add_argument("--force", action="store_true", help="add even if it looks like a duplicate")

    u = sub.add_parser("update", help="update a row")
    u.add_argument("num")
    for name in ("status", "notes", "answers", "pay"):
        u.add_argument(f"--{name}")

    s = sub.add_parser("skip-batch", help="add one skip row for a search batch")
    s.add_argument("--site", required=True)
    s.add_argument("--search", required=True)
    s.add_argument("--item", action="append", required=True, help='"Company / Role / reason"')
    s.add_argument("--date", default="")

    l = sub.add_parser("list", help="print rows")
    l.add_argument("--status", default="")

    args = p.parse_args(argv)
    folder = Path(args.dir)
    path = folder / "tracker.md"

    if args.cmd == "init":
        made = ensure_files(folder)
        print("Created: " + ", ".join(made) if made else "tracker.md and learn.md already exist.")
        return 0

    tracker = load_tracker(path)
    for w in tracker.warnings:
        print(f"warning: tracker.md {w}", file=sys.stderr)

    if args.cmd == "check":
        aliases = split_aliases(args.aliases) + split_aliases(args.aliases_pos)
        result = check(tracker, args.company, args.role, aliases, args.job_id, args.url, args.site)
        if result["duplicates"]:
            print(f"POSSIBLE DUPLICATE ({len(result['duplicates'])}). Do not apply again.")
            for d in result["duplicates"]:
                print(f"- {describe(d['row'])}\n  why: {d['why']}")
        else:
            print("NO MATCH. Safe to apply.")
        for n in result["notes"]:
            print(f"note: {describe(n['row'])}\n  {n['why']}")
        return 1 if result["duplicates"] else 0

    if args.cmd == "add":
        if not path.exists():
            ensure_files(folder)
            tracker = load_tracker(path)
        status = normalize_status(args.status)
        if status not in STATUSES:
            print(f"error: status must be one of: {', '.join(STATUSES)}", file=sys.stderr)
            return 2
        aliases = split_aliases(args.aliases)
        dup = check(tracker, args.company, args.role, aliases, args.job_id, args.url, args.site)
        if dup["duplicates"] and not args.force:
            print("POSSIBLE DUPLICATE. Row not added (use --force if you are sure).")
            for d in dup["duplicates"]:
                print(f"- {describe(d['row'])}\n  why: {d['why']}")
            return 1
        row = Row(next_number(tracker), args.date or today(), args.site, job_cell(args.job_id, args.url),
                  company_cell(args.company, aliases), args.role, args.pay, status, args.notes, args.answers)
        tracker.rows.append(row)
        save(tracker, path)
        print(f"Added #{row.num}: {args.company} · {args.role} · {status}")
        return 0

    if args.cmd == "update":
        num = args.num.lstrip("#")
        row = next((r for r in tracker.rows if r.num == num), None)
        if row is None:
            print(f"error: no row #{num} in tracker.md", file=sys.stderr)
            return 2
        if args.status is not None:
            status = normalize_status(args.status)
            if status not in STATUSES:
                print(f"error: status must be one of: {', '.join(STATUSES)}", file=sys.stderr)
                return 2
            row.status = status
        if args.notes is not None:
            row.notes = args.notes
        if args.answers is not None:
            row.answers = args.answers
        if args.pay is not None:
            row.pay = args.pay
        save(tracker, path)
        print(f"Updated #{row.num}: {row.company_name} · {row.role} · {row.status}")
        return 0

    if args.cmd == "skip-batch":
        if not path.exists():
            ensure_files(folder)
            tracker = load_tracker(path)
        items = []
        for item in args.item:
            parts = [x.strip() for x in item.split("/", 2)]
            if len(parts) < 3:
                print(f'error: --item must look like "Company / Role / reason": {item}', file=sys.stderr)
                return 2
            items.append(" / ".join(parts))
        row = Row(next_number(tracker, skip=True), args.date or today(), args.site,
                  f"search: {args.search}", "", "", "", "SKIPPED", "<br>".join(items), "")
        tracker.rows.append(row)
        save(tracker, path)
        print(f"Added skip row {row.num} with {len(items)} job(s).")
        return 0

    if args.cmd == "list":
        want = normalize_status(args.status) if args.status else ""
        rows = [r for r in tracker.rows if not want or r.status == want]
        for r in rows:
            print(describe(r))
        print(f"{len(rows)} row(s)")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
