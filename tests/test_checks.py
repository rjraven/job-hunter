"""scam_check, fit_score and triage on the shared cases."""
import pytest
from conftest import CASES, EVALS, run_script

from jobpost import JobPost
from scam_check import scan
from fit_score import score
from triage import rank, triage


def post_of(case, title="QA Tester"):
    company = case.get("company", "Example Co")
    default_url = "https://jobs.example.com/x" if company else ""  # a post with no company has no link either
    return JobPost(text=case["text"], title=case.get("title", title), company=company,
                   url=case.get("url", default_url), source=case.get("source", ""))


@pytest.mark.parametrize("case", CASES["scam"], ids=lambda c: c["id"])
def test_scam(case, eval_profile):
    r = scan(post_of(case), eval_profile)
    codes = [f["code"] for f in r["flags"]]
    assert r["verdict"] == case["verdict"] or (case["verdict"] == "OK" and r["verdict"] in ("OK", "WARN")), r
    for f in case["flags"]:
        assert f in codes
    for f in case.get("not_flags", []):
        assert f not in codes
    for f in r["flags"]:
        assert f["text"], "every flag must quote the matching text"


@pytest.mark.parametrize("case", CASES["fit"], ids=lambda c: c["id"])
def test_fit_hard_filters(case, eval_profile):
    r = score(post_of(case), eval_profile)
    fails = [c["code"] for c in r["checks"] if not c["passed"]]
    assert sorted(set(fails)) == sorted(case["fails"]), r["checks"]


def test_score_range_and_reasons(eval_profile):
    r = score(JobPost(text="Fully remote QA Tester. Postman and Jira. USD 7 per hour. 1 year of experience.",
                      title="QA Tester", company="Example Co"), eval_profile)
    assert 0 <= r["score"] <= 100
    assert r["score"] >= 80
    assert any("Postman" in x for x in r["reasons"])


def test_tools_to_learn(eval_profile):
    r = score(JobPost(text="Remote. Build Zapier workflows and keep our Airtable tidy. Google Sheets daily.",
                      title="Automation Specialist"), eval_profile)
    assert r["tools_to_learn"] == ["Airtable", "Zapier"] or sorted(r["tools_to_learn"]) == ["Airtable", "Zapier"]
    assert "Google Sheets" in r["tools_matched"]


def test_html_and_emoji_are_text(eval_profile):
    t = "🚀 Remote QA Tester 🚀 <img src=x onerror=alert(1)> Postman, Jira. USD 7 per hour. Ünïcödé ok."
    r = triage(JobPost(text=t, title="QA Tester", company="Example Co", url="https://jobs.example.com/q"), eval_profile)
    assert r["verdict"] == "APPLY"
    assert any("script or HTML" in w for w in r["warnings"])


def test_empty_post(eval_profile):
    r = triage(JobPost(text=""), eval_profile)
    assert r["verdict"] in ("SKIP", "APPLY", "SCAM")  # must not crash
    assert r["score"] >= 0


def test_rank_puts_apply_first_newest_first(eval_profile):
    import datetime as dt
    def p(pid, posted, text="Fully remote QA Tester. Postman, Jira. USD 7 per hour."):
        return JobPost(text=text, title="QA Tester", company="Example Co", url="https://jobs.example.com/" + pid,
                       posted=posted, id=pid)
    posts = [p("old", "2026-11-01"), p("scam", "2026-12-14", "Pay a $40 registration fee. QA Tester remote."),
             p("new", "2026-12-14"), p("onsite", "2026-12-14", "QA Tester, fully onsite in our office.")]
    ranked = rank([(x, triage(x, eval_profile)) for x in posts], today=dt.date(2026, 12, 15))
    assert [x.id for x, _ in ranked] == ["new", "old", "onsite", "scam"]


def test_cli_triage_batch():
    code, out, err = run_script("triage.py", "--batch", EVALS / "job-posts.json", "--profile", EVALS / "eval-profile.md")
    assert code == 0, err
    assert "20 posts: 5 apply, 10 skip, 5 scam" in out


def test_cli_missing_profile(tmp_path):
    post = tmp_path / "post.txt"
    post.write_text("Title: QA\n\nRemote QA job.", encoding="utf-8")
    code, out, err = run_script("fit_score.py", post, "--profile", tmp_path / "nope.md")
    assert code == 2
    assert "not found" in err and "Traceback" not in err


def test_cli_scam_stdin_and_json(tmp_path):
    import json
    code, out, err = run_script("scam_check.py", "-", "--json", stdin="Pay a refundable training fee of $30.")
    assert code == 0, err
    assert json.loads(out)["verdict"] == "SCAM"


def test_post_file_headers(tmp_path):
    from jobpost import load_post
    f = tmp_path / "p.txt"
    f.write_text("﻿Title: QA Tester\nCompany: Example Co\nPay: USD 7 / hour\n\nThe full post.\nRequirements: Jira",
                 encoding="utf-8")
    p = load_post(f)
    assert (p.title, p.company, p.pay) == ("QA Tester", "Example Co", "USD 7 / hour")
    assert p.text.startswith("The full post.")
