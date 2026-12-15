"""Pay, years, language and tool detection, from the shared cases file."""
import pytest
from conftest import CASES

from jobpost import Pay, detect_language, parse_pay, required_years
from fit_score import tools_in


@pytest.mark.parametrize("case", CASES["pay"], ids=lambda c: c["text"][:30])
def test_pay(case):
    pays = parse_pay(case["text"])
    if case["expected"] is None:
        assert pays == []
        return
    assert pays, f"no pay found in {case['text']!r}"
    p = pays[0]
    cur, lo, hi, period = case["expected"]
    assert (p.currency, p.low, p.high, p.period) == (cur, pytest.approx(lo), pytest.approx(hi), period)


@pytest.mark.parametrize("case", CASES["in_period"], ids=lambda c: f"{c['pay'][3]}->{c['target']}")
def test_in_period(case):
    cur, lo, hi, period = case["pay"]
    got = Pay(cur, lo, hi, period, "").in_period(case["target"])
    assert got == (pytest.approx(case["expected"][0]), pytest.approx(case["expected"][1]))


@pytest.mark.parametrize("case", CASES["years"], ids=lambda c: c["text"][:30])
def test_required_years(case):
    got = required_years(case["text"])
    assert (got[0] if got else None) == case["expected"]


@pytest.mark.parametrize("case", CASES["language"], ids=lambda c: c["expected"] or "none")
def test_language(case):
    assert detect_language(case["text"])[0] == case["expected"]


@pytest.mark.parametrize("case", CASES["tools"], ids=lambda c: c["text"][:30])
def test_tools(case):
    found = tools_in(case["text"])
    for t in case["has"]:
        assert t in found, f"{t} not found in {found}"
    for t in case["not"]:
        assert t not in found, f"{t} wrongly found"
