"""Build the public demo site into _site/ (published to GitHub Pages by CI).

  python site/build_site.py [--out _site] [--eval-score 30/30] [--tests 103]

Everything on the site comes from the fictional demo data in demo/.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "job-hunter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import inline_tokens, read_text, render, write_text  # noqa: E402

REPO = "https://github.com/rjraven/job-hunter"


def run(script: str, *args: str, cwd: Path | None = None) -> None:
    subprocess.run([sys.executable, str(SCRIPTS / script), *args], check=True, cwd=cwd)


def main(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--out", default=str(ROOT / "_site"))
    a.add_argument("--eval-score", default="30/30", help="from evals/run_evals.py")
    a.add_argument("--tests", default="", help="number of automated tests that passed")
    a.add_argument("--skill-file", default=str(ROOT / "dist" / "job-hunter.skill"))
    a.add_argument("--no-pdf", action="store_true")
    args = a.parse_args(argv)

    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    (out / "downloads").mkdir(parents=True)
    demo = ROOT / "demo"
    run("dashboard_build.py", "--dir", str(demo), "--out", str(out / "demo.html"), "--demo",
        "--title", "job-hunter demo dashboard (fictional data)")
    run("resume_build.py", "--profile", str(demo / "profile.md"), "--out", str(out / "resume.pdf"),
        *(["--html-only"] if args.no_pdf else []))
    run("portfolio_build.py", "--profile", str(demo / "profile.md"), "--out", str(out / "portfolio.html"),
        "--note", "Kai Navarro is a fictional person. This page shows what job-hunter builds.")
    page = inline_tokens(read_text(ROOT / "site" / "index.html"))
    write_text(out / "index.html", render(page, {"repo_url": REPO, "eval_score": args.eval_score,
                                                 "test_count": args.tests or "100+"}))
    skill = Path(args.skill_file)
    if skill.exists():
        shutil.copyfile(skill, out / "downloads" / "job-hunter.skill")
    else:
        print(f"warning: {skill} not found. Run package-skill first, or the download link will not work.",
              file=sys.stderr)
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Built the demo site in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
