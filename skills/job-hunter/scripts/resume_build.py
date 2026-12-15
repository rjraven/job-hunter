"""Build an ATS-friendly one-page resume (HTML and PDF) from profile.md.

  python resume_build.py [--profile profile.md] [--out resume.pdf] [--paper a4|letter]
                         [--photo photo.jpg] [--html-only]

ATS-safe: real text, one column, no layout tables, standard section names.
The PDF is printed with headless Chrome or Edge. If it runs over one page, the
script tries tighter spacing, then smaller text, and tells you if it still doesn't fit.
"""
from __future__ import annotations

import argparse
import base64
import mimetypes
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (TEMPLATES, Profile, inline_tokens, load_profile, read_text, render,  # noqa: E402
                    safe_url, use_utf8_output, write_text)
from find_browser import find_browser, pdf_page_count, print_to_pdf  # noqa: E402

PAPER = {"a4": ("A4", "210mm", "297mm"), "letter": ("letter", "8.5in", "11in")}
PLACEHOLDER = re.compile(r"\[[^\]]*(your|name|company|insert)[^\]]*\]|lorem ipsum|xxx", re.I)


def display_link(url: str) -> str:
    return re.sub(r"^(https?://)?(www\.)?", "", url).rstrip("/")


def contact_items(p: Profile) -> list[dict]:
    c = p.contact
    items = []
    if c.get("email"):
        items.append({"text": c["email"], "href": "mailto:" + c["email"]})
    if c.get("phone"):
        items.append({"text": c["phone"], "href": ""})
    if c.get("location"):
        items.append({"text": c["location"], "href": ""})
    for link in [x.strip() for x in re.split(r"[,\s]+", c.get("links", "")) if x.strip()]:
        url = link if link.startswith("http") else "https://" + link
        items.append({"text": display_link(link), "href": safe_url(url)})
    return items


def photo_data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    if mime not in ("image/jpeg", "image/png", "image/webp", "image/svg+xml"):
        raise ValueError(f"{path.name}: use a JPG, PNG, WebP or SVG photo")
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def context(p: Profile, paper: str, density: int = 1, photo: str = "") -> dict:
    name = re.sub(r"\s*\((?:fictional|demo)[^)]*\)\s*$", "", p.name, flags=re.I)
    skills = ", ".join(s.get("skill", "") for s in p.skills if s.get("skill"))
    languages = ", ".join(f"{l.get('language')} ({l.get('level')})" if l.get("level") else l.get("language", "")
                          for l in p.languages if l.get("language"))
    experience = [dict(e, has_bullets=bool(e["bullets"])) for e in p.experience]
    projects = []
    for pr in p.projects:
        link = safe_url(pr["link"]) if pr["link"] else ""
        projects.append({**pr, "link": link, "link_text": display_link(link) if link else ""})
    size, width, height = PAPER[paper]
    return {
        "name": name, "headline": p.contact.get("headline", ""), "contact": contact_items(p),
        "summary": p.summary, "experience": experience, "has_experience": bool(experience),
        "projects": projects, "has_projects": bool(projects), "skills": skills,
        "education": p.education, "has_education": bool(p.education),
        "certificates": p.certificates, "has_certificates": bool(p.certificates), "languages": languages,
        "density": f"d{density}", "paper_css": size, "paper_width": width, "paper_height": height, "photo_src": photo,
    }


def problems(p: Profile) -> list[str]:
    """Things to fix in profile.md before a resume is worth sending."""
    out = []
    if not p.name.strip():
        out.append("Name is empty")
    if not (p.experience or p.projects):
        out.append("Add at least one Experience or Projects entry")
    text = "\n".join([p.summary] + [b for e in p.experience for b in e["bullets"]] +
                     [pr["summary"] for pr in p.projects])
    m = PLACEHOLDER.search(text)
    if m:
        out.append(f'Placeholder text found: "{m.group(0)}"')
    return out


def build_html(p: Profile, out_html: Path, paper: str, density: int = 1, photo: str = "") -> None:
    template = "resume-photo.html" if photo else "resume.html"
    page = inline_tokens(read_text(TEMPLATES / template))
    write_text(out_html, render(page, context(p, paper, density, photo)))


def main(argv: list[str] | None = None) -> int:
    use_utf8_output()
    a = argparse.ArgumentParser(description="Build a one-page resume from profile.md")
    a.add_argument("--profile", default="profile.md")
    a.add_argument("--out", default="resume.pdf")
    a.add_argument("--paper", choices=list(PAPER), default="a4")
    a.add_argument("--photo", default="", help="photo file, for markets that expect one")
    a.add_argument("--html-only", action="store_true", help="write the HTML and skip the PDF")
    args = a.parse_args(argv)

    try:
        p = load_profile(args.profile)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if not p.contact.get("email"):
        print("note: profile.md has no email, so the resume has none. Add one before you send it.", file=sys.stderr)
    issues = problems(p)
    if issues:
        print("Fix profile.md first:\n- " + "\n- ".join(issues), file=sys.stderr)
        return 2
    photo = ""
    if args.photo:
        ph = Path(args.photo)
        if not ph.is_file():
            print(f"error: photo {ph} not found", file=sys.stderr)
            return 2
        photo = photo_data_uri(ph)

    out_pdf = Path(args.out)
    out_html = out_pdf.with_suffix(".html")
    build_html(p, out_html, args.paper, 1, photo)
    if args.html_only:
        print(f"Built {out_html}")
        return 0
    browser = find_browser()
    if not browser:
        print(f"Built {out_html}. No Chrome or Edge found for the PDF: open the HTML file and use Print > Save as PDF.")
        return 0
    # density 1 = normal, 2 = tighter spacing, 3 = smaller text: use only as much as needed
    for density in (1, 2, 3):
        if density > 1:
            build_html(p, out_html, args.paper, density, photo)
        print_to_pdf(out_html, out_pdf, browser)
        pages = pdf_page_count(out_pdf)
        if pages <= 1:
            break
    layout = {1: "normal layout", 2: "tighter spacing", 3: "compact layout"}[density]
    print(f"Built {out_pdf} and {out_html}: {pages} page{'s' if pages != 1 else ''}, {args.paper.upper()}, {layout}"
          f" (browser: {Path(browser).name})")
    if pages > 1:
        print("Still more than one page. Cut the weakest bullets in profile.md (ask the user which), then build again.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
