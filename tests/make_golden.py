"""Write the golden files: checked, known-good outputs that tests compare exactly.

  python tests/make_golden.py

Only run this after you have looked at the new output and it is right.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "skills" / "job-hunter" / "scripts"))

from common import inline_tokens, load_profile, read_text, render, TEMPLATES  # noqa: E402
from dashboard_build import build_data  # noqa: E402
from jobpost import post_from_dict  # noqa: E402
from triage import triage  # noqa: E402
import portfolio_build  # noqa: E402
import resume_build  # noqa: E402

GOLDEN = HERE / "golden"
EVALS = ROOT / "skills" / "job-hunter" / "evals"


def triage_results():
    data = json.loads(read_text(EVALS / "job-posts.json"))
    profile = load_profile(EVALS / data["profile"])
    out = []
    for d in data["posts"]:
        r = triage(post_from_dict(d), profile)
        out.append({"id": d["id"], "verdict": r["verdict"], "codes": r["codes"], "score": r["score"],
                    "tools_to_learn": r["tools_to_learn"], "reasons": r["reasons"]})
    return out


def dashboard_data():
    data = build_data(ROOT / "demo", demo=True)
    data.pop("built")
    return data


def resume_html():
    p = load_profile(ROOT / "demo" / "profile.md")
    return render(inline_tokens(read_text(TEMPLATES / "resume.html")), resume_build.context(p, "a4", 1))


def portfolio_html():
    p = load_profile(ROOT / "demo" / "profile.md")
    return render(inline_tokens(read_text(TEMPLATES / "portfolio.html")), portfolio_build.context(p))


OUTPUTS = {
    "eval-triage.json": lambda: json.dumps(triage_results(), indent=1, ensure_ascii=False) + "\n",
    "demo-dashboard-data.json": lambda: json.dumps(dashboard_data(), indent=1, ensure_ascii=False) + "\n",
    "demo-resume.html": resume_html,
    "demo-portfolio.html": portfolio_html,
}

if __name__ == "__main__":
    GOLDEN.mkdir(exist_ok=True)
    for name, make in OUTPUTS.items():
        (GOLDEN / name).write_text(make(), encoding="utf-8", newline="\n")
        print(f"wrote tests/golden/{name}")
