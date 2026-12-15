"""tracker.py: matching rules, the command line, and bad input."""
import pytest
from conftest import CASES, EVALS, run_script

from common import load_tracker, parse_tracker, render_tracker, skip_items, company_and_aliases
from tracker import check, company_match, role_match


@pytest.mark.parametrize("a,b,expected", CASES["company_match"])
def test_company_match(a, b, expected):
    assert company_match(a, b) is expected
    assert company_match(b, a) is expected


@pytest.mark.parametrize("a,b,expected", CASES["role_match"])
def test_role_match(a, b, expected):
    assert role_match(a, b) is expected


def test_aliases_parsed():
    assert company_and_aliases("Lumen Ridge (aka Ridge Talent Partners, LR Staffing)") == \
        ("Lumen Ridge", ["Ridge Talent Partners", "LR Staffing"])
    assert company_and_aliases("Plain Co") == ("Plain Co", [])


def test_duplicate_eval_tracker_cases():
    tracker = load_tracker(EVALS / "duplicates-tracker.md")
    r = check(tracker, "Ridge Talent Partners", "Quality Assurance Tester")
    assert r["duplicates"] and "alias" in r["duplicates"][0]["why"]
    r = check(tracker, "Kestrel Works", "Software Tester", job_id="KW-2210")
    assert r["duplicates"] and "job ID" in r["duplicates"][0]["why"]
    r = check(tracker, "Bayfront Digital", "QA Tester")
    assert not r["duplicates"] and any("skipped before" in n["why"] for n in r["notes"])


def test_cli_flow(tmp_path):
    code, out, _ = run_script("tracker.py", "--dir", tmp_path, "init")
    assert code == 0 and "tracker.md" in out and (tmp_path / "learn.md").exists()
    code, out, err = run_script("tracker.py", "--dir", tmp_path, "add", "--site", "Workable", "--company", "Lumen Ridge",
                                "--aliases", "LR Staffing", "--role", "QA Tester", "--job-id", "LR-1",
                                "--url", "https://jobs.example.com/lr/1", "--pay", "USD 7/h")
    assert code == 0, err
    assert "Added #1" in out
    code, out, _ = run_script("tracker.py", "--dir", tmp_path, "check", "LR Staffing", "QA Tester")
    assert code == 1 and "POSSIBLE DUPLICATE" in out
    code, out, _ = run_script("tracker.py", "--dir", tmp_path, "check", "Other Co", "QA Tester")
    assert code == 0 and "NO MATCH" in out
    code, out, _ = run_script("tracker.py", "--dir", tmp_path, "add", "--site", "Indeed", "--company", "Lumen Ridge Inc",
                              "--role", "Quality Assurance Tester")
    assert code == 1 and "not added" in out
    code, out, _ = run_script("tracker.py", "--dir", tmp_path, "update", "1", "--status", "waiting on user",
                              "--notes", "Enter the code | Greenhouse emailed you")
    assert code == 0 and "WAITING ON USER" in out
    code, out, _ = run_script("tracker.py", "--dir", tmp_path, "skip-batch", "--site", "LinkedIn", "--search", "qa remote",
                              "--item", "Acme / QA / onsite", "--item", "Bad Co / VA / SCAM: \"pay a fee\"")
    assert code == 0 and "S1" in out
    rows = load_tracker(tmp_path / "tracker.md").rows
    assert [r.num for r in rows] == ["1", "S1"]
    assert rows[0].notes == "Enter the code | Greenhouse emailed you"   # the | survived the round trip
    assert [i["scam"] for i in skip_items(rows[1].notes)] == [False, True]
    code, out, _ = run_script("tracker.py", "--dir", tmp_path, "list", "--status", "SKIPPED")
    assert "1 row(s)" in out


def test_cli_bad_status_and_missing_row(tmp_path):
    run_script("tracker.py", "--dir", tmp_path, "init")
    code, _, err = run_script("tracker.py", "--dir", tmp_path, "add", "--site", "X", "--company", "C", "--role", "R",
                              "--status", "MAYBE")
    assert code == 2 and "status must be" in err
    code, _, err = run_script("tracker.py", "--dir", tmp_path, "update", "99", "--status", "SUBMITTED")
    assert code == 2 and "no row #99" in err


def test_broken_table_does_not_crash():
    text = ("# Job tracker\n\n| # | Date | Site | Job ID / URL | Company (aliases) | Role | Pay | Status | Notes | Answers |\n"
            "|---|---|---|---|---|---|---|---|---|---|\n"
            "| 1 | 2026-12-01 | Workable | x | Lumen Ridge | QA Tester |\n"
            "| 2 | 2026-12-02 | Indeed | y | Café Ñandú 🚀 | Tester | PHP 30k | submitted | ok | | extra |\n")
    t = parse_tracker(text)
    assert len(t.rows) == 2
    assert len(t.warnings) == 2
    assert t.rows[1].status == "SUBMITTED"
    assert t.rows[1].company == "Café Ñandú 🚀"


def test_empty_and_missing_tracker(tmp_path):
    assert load_tracker(tmp_path / "none.md").rows == []
    (tmp_path / "empty.md").write_text("", encoding="utf-8")
    assert load_tracker(tmp_path / "empty.md").rows == []


def test_render_round_trip_is_stable():
    text = (EVALS / "duplicates-tracker.md").read_text(encoding="utf-8")
    once = render_tracker(parse_tracker(text))
    twice = render_tracker(parse_tracker(once))
    assert once == twice
    assert len(parse_tracker(once).rows) == 4
