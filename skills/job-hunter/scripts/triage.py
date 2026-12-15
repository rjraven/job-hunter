"""Run the scam check and the fit score together and give one verdict.

  python triage.py post.txt [--profile profile.md] [--json]
  python triage.py --batch posts.json [--profile profile.md] [--json]

Verdicts:
  SCAM  red flags (one HIGH, or two or more MEDIUM): skip and tell the user
  SKIP  a hard filter failed, or the fit score is below the profile's minimum
  APPLY passed everything

A batch is ranked: APPLY first, then newest, then highest score, then the most
legitimate-looking company.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Profile, fold, load_profile, use_utf8_output  # noqa: E402
from fit_score import score  # noqa: E402
from jobpost import JobPost, load_batch, load_post, parse_post_text, posted_date  # noqa: E402
from scam_check import scan  # noqa: E402

FREE_HOSTS = ("facebook.", "fb.", "t.me", "wa.me", "telegram.", "forms.gle", "docs.google.", "bit.ly", "tinyurl.")


def legitimacy(post: JobPost) -> int:
    """0-3: a company name, a real URL, and a URL that isn't a chat or form host."""
    pts = 0
    if post.company.strip() and fold(post.company) not in ("confidential", "private", "n/a"):
        pts += 1
    url = post.url.lower()
    if url.startswith("http"):
        pts += 1
        if not any(h in url for h in FREE_HOSTS):
            pts += 1
    return pts


def triage(post: JobPost, profile: Profile) -> dict:
    scam = scan(post, profile)
    fit = score(post, profile)
    fails = [c for c in fit["checks"] if not c["passed"]]
    if scam["verdict"] == "SCAM":
        verdict = "SCAM"
        reasons = [f"{f['label']}: \"{f['text']}\"" for f in scam["flags"] if f["severity"] in ("high", "medium")]
        codes = [f["code"] for f in scam["flags"] if f["severity"] in ("high", "medium")]
    elif fails:
        verdict = "SKIP"
        reasons = [c["message"] + (f': "{c["text"]}"' if c["text"] else "") for c in fails]
        codes = [c["code"] for c in fails]
    elif fit["score"] < profile.min_fit():
        verdict = "SKIP"
        reasons = [f"low fit ({fit['score']} < {profile.min_fit():g})"]
        codes = ["low-fit"]
    else:
        verdict = "APPLY"
        reasons = fit["reasons"][:3]
        codes = []
    warnings = [f"{f['label']}: \"{f['text']}\"" for f in scam["flags"] if f["severity"] == "info"
                or (verdict != "SCAM" and f["severity"] == "medium")]
    return {"verdict": verdict, "codes": codes, "reasons": reasons, "warnings": warnings,
            "score": fit["score"], "tools_to_learn": fit["tools_to_learn"], "legitimacy": legitimacy(post),
            "posted": post.posted, "scam": scam, "fit": fit}


ORDER = {"APPLY": 0, "SKIP": 1, "SCAM": 2}


def rank(items: list[tuple[JobPost, dict]], today: dt.date | None = None) -> list[tuple[JobPost, dict]]:
    def key(item):
        post, r = item
        d = posted_date(post.posted, today)
        age = (today or dt.date.today()) - d if d else dt.timedelta(days=9999)
        return (ORDER[r["verdict"]], age.days if r["verdict"] == "APPLY" else 0, -r["score"], -r["legitimacy"])
    return sorted(items, key=key)


def one_line(post: JobPost, r: dict) -> str:
    name = " at ".join(x for x in (post.title, post.company) if x) or post.id or "post"
    why = "; ".join(r["reasons"][:2])
    return f"{r['verdict']:<5} {r['score']:>3}  {name}" + (f"  ({why})" if why else "")


def main(argv: list[str] | None = None) -> int:
    use_utf8_output()
    p = argparse.ArgumentParser(description="Scam check + fit score in one verdict")
    p.add_argument("post", nargs="?", help="post text file (use - for stdin)")
    p.add_argument("--batch", help="JSON list of posts")
    p.add_argument("--profile", default="profile.md")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    try:
        profile = load_profile(args.profile)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.batch:
        posts = load_batch(args.batch)
        ranked = rank([(post, triage(post, profile)) for post in posts])
        if args.json:
            print(json.dumps([{"id": p.id, "title": p.title, "company": p.company, "url": p.url,
                               **{k: v for k, v in r.items() if k not in ("scam", "fit")}} for p, r in ranked],
                             ensure_ascii=False, indent=2))
        else:
            for post, r in ranked:
                print(one_line(post, r))
            counts = {v: sum(1 for _, r in ranked if r["verdict"] == v) for v in ORDER}
            print(f"{len(ranked)} posts: {counts['APPLY']} apply, {counts['SKIP']} skip, {counts['SCAM']} scam")
        return 0
    if not args.post:
        p.error("give a post file or --batch")
    post = parse_post_text(sys.stdin.read()) if args.post == "-" else load_post(args.post)
    r = triage(post, profile)
    if args.json:
        print(json.dumps({k: v for k, v in r.items()}, ensure_ascii=False, indent=2))
    else:
        print(one_line(post, r))
        for reason in r["reasons"]:
            print(f"- {reason}")
        for w in r["warnings"]:
            print(f"! {w}")
        if r["tools_to_learn"]:
            print("Tools to learn: " + ", ".join(r["tools_to_learn"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
