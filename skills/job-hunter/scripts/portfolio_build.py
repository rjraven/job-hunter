"""Build a one-page portfolio site (portfolio.html) from the projects in profile.md.

  python portfolio_build.py [--profile profile.md] [--out portfolio.html]

Shows 1 to 6 projects: title, one sentence, real numbers, tools and link.
Only projects that are in profile.md are shown. Nothing is invented.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import TEMPLATES, inline_tokens, load_profile, read_text, render, safe_url, use_utf8_output, write_text  # noqa: E402
from resume_build import display_link  # noqa: E402

MAX_PROJECTS = 6


def context(p, note: str = "") -> dict:
    name = re.sub(r"\s*\((?:fictional|demo)[^)]*\)\s*$", "", p.name, flags=re.I)
    projects = [{"title": pr["title"], "link": safe_url(pr["link"]) if pr["link"] else "", "summary": pr["summary"],
                 "numbers": pr["numbers"], "tools": pr["tools"]} for pr in p.projects[:MAX_PROJECTS]]
    contact = []
    if p.contact.get("email"):
        contact.append({"text": p.contact["email"], "href": "mailto:" + p.contact["email"]})
    for link in [x.strip() for x in re.split(r"[,\s]+", p.contact.get("links", "")) if x.strip()]:
        url = safe_url(link if link.startswith("http") else "https://" + link)
        if url:
            contact.append({"text": display_link(link), "href": url})
    return {"name": name, "headline": p.contact.get("headline", ""), "summary": p.summary, "projects": projects,
            "single": len(projects) == 1, "projects_label": "Project" if len(projects) == 1 else "Projects",
            "contact": contact, "note": note}


def main(argv: list[str] | None = None) -> int:
    use_utf8_output()
    a = argparse.ArgumentParser(description="Build portfolio.html from profile.md")
    a.add_argument("--profile", default="profile.md")
    a.add_argument("--out", default="portfolio.html")
    a.add_argument("--note", default="", help="a small line under the contact links")
    args = a.parse_args(argv)
    try:
        p = load_profile(args.profile)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if not p.projects:
        print("profile.md has no projects yet. Add them under '## Projects' (see the template), then build again.",
              file=sys.stderr)
        return 2
    page = inline_tokens(read_text(TEMPLATES / "portfolio.html"))
    write_text(args.out, render(page, context(p, args.note)))
    extra = f" (showing the first {MAX_PROJECTS} of {len(p.projects)})" if len(p.projects) > MAX_PROJECTS else ""
    print(f"Built {args.out} with {min(len(p.projects), MAX_PROJECTS)} project(s){extra}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
