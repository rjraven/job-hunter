"""Real-browser tests for the dashboard, resume and portfolio (Playwright).

They click through the real pages, check for console errors, run axe-core, and
check that "hidden" things are really not on screen.
"""
import json
import shutil
import time

import pytest
from conftest import ROOT, SKILL, run_script

pw = pytest.importorskip("playwright.sync_api")
from ui_helpers import axe_serious, file_url, launch  # noqa: E402

pytestmark = pytest.mark.browser
DEMO = ROOT / "demo"


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        b = launch(p)
        yield b
        b.close()


def open_page(browser, url, width=1280, scheme="light", reduced=False):
    ctx = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme,
                              reduced_motion="reduce" if reduced else "no-preference")
    page = ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_load_state("load")
    return page, errors


def build_dashboard(folder, out, demo=False):
    args = ["--dir", folder, "--out", out] + (["--demo"] if demo else [])
    code, outp, err = run_script("dashboard_build.py", *args)
    assert code == 0, err
    return out


@pytest.fixture(scope="module")
def demo_dash(tmp_path_factory):
    return build_dashboard(DEMO, tmp_path_factory.mktemp("d") / "dashboard.html", demo=True)


def test_demo_dashboard_flow(browser, demo_dash):
    page, errors = open_page(browser, file_url(demo_dash))
    assert page.locator("#greet").inner_text().endswith("Kai.")
    assert page.locator("#needs-list li").count() == 3
    assert page.locator("#rows tr").count() == 14
    page.fill("#q", "tidewell")
    page.wait_for_timeout(200)
    assert page.locator("#rows tr").count() == 1
    assert page.locator("#announce").inner_text() == "1 application shown."
    page.fill("#q", "")
    page.get_by_role("button", name="Needs you").click()
    assert page.locator("#rows tr").count() == 3
    page.get_by_role("button", name="All").click()
    # open the panel from a row
    page.locator("#rows tr", has_text="Lumen Ridge").locator(".co").click()
    dialog = page.get_by_role("dialog")
    assert dialog.is_visible()
    assert dialog.get_by_role("heading", name="Lumen Ridge").is_visible()
    assert "bottom of your posted range" in dialog.inner_text()
    assert "Skills to learn" in dialog.inner_text()
    assert "Interview prep" in dialog.inner_text() and "My matching facts" in dialog.inner_text()
    assert page.evaluate("document.activeElement.getAttribute('aria-label')") == "Close"
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    assert not page.locator("#layer").is_visible()
    assert "Lumen Ridge" in page.evaluate("document.activeElement.textContent")  # focus went back to the row
    # skipped jobs: collapsed, then open with the red-flag text
    assert not page.locator(".skip-list").first.is_visible()
    page.locator("#skipped summary").click()
    assert page.locator("text=Scams and red flags (4)").is_visible()
    assert page.locator("q", has_text="refundable training fee").is_visible()
    assert errors == []


def test_keyboard_only(browser, demo_dash):
    page, errors = open_page(browser, file_url(demo_dash))
    seen = []
    for _ in range(14):
        page.keyboard.press("Tab")
        seen.append(page.evaluate("(document.activeElement.id || document.activeElement.textContent || '').trim().slice(0, 30)"))
    assert "q" in seen, seen                      # the search box
    assert any(s.startswith("All") for s in seen)  # the chips
    # Enter on the first company opens the panel, and Tab stays inside it
    page.focus("#rows tr:first-child .co")
    page.keyboard.press("Enter")
    page.wait_for_timeout(250)
    for _ in range(6):
        page.keyboard.press("Tab")
        assert page.evaluate("document.getElementById('panel').contains(document.activeElement)")
    # the focus ring is visible (2px outline)
    outline = page.evaluate("getComputedStyle(document.activeElement).outlineWidth")
    assert outline == "2px"
    assert errors == []


def test_job_text_is_never_run(browser, tmp_path):
    folder = tmp_path / "evil"
    folder.mkdir()
    (folder / "tracker.md").write_text(
        "| # | Date | Site | Job ID / URL | Company (aliases) | Role | Pay | Status | Notes | Answers |\n"
        "|---|---|---|---|---|---|---|---|---|---|\n"
        "| 1 | 2026-12-01 | X | javascript:window.__pwned=3 | <img src=x onerror=\"window.__pwned=1\"> | "
        "</script><script>window.__pwned=2</script> | $1 | WAITING ON USER | <b>bold?</b> | |\n"
        "| S1 | 2026-12-01 | X | search: <svg onload=window.__pwned=4> |  |  |  | SKIPPED | "
        "Evil / Role / SCAM: \"<script>window.__pwned=5</script>\" | |\n", encoding="utf-8")
    out = build_dashboard(folder, tmp_path / "evil.html")
    page, errors = open_page(browser, file_url(out))
    page.locator("#rows tr .co").first.click()
    page.keyboard.press("Escape")
    page.locator("#skipped summary").click()
    page.wait_for_timeout(200)
    assert page.evaluate("window.__pwned") is None
    assert page.locator("#rows").inner_text().count("<img src=x") == 1  # shown as text
    assert page.locator("#needs a").count() == 0                         # javascript: link was dropped
    assert errors == []


def test_empty_state(browser, tmp_path):
    out = build_dashboard(tmp_path, tmp_path / "empty.html")
    page, errors = open_page(browser, file_url(out))
    assert page.locator("text=No applications yet.").is_visible()
    assert not page.locator("#needs").is_visible()
    assert not page.locator("#controls").is_visible(), "controls must really be hidden, not just have hidden=true"
    assert not page.locator("#table").is_visible()
    assert errors == []


def test_one_item_and_long_names(browser, tmp_path):
    long_co = "The Extremely Long Cooperative Company Name of Independent Software Quality Testers International"
    (tmp_path / "tracker.md").write_text(
        "| # | Date | Site | Job ID / URL | Company (aliases) | Role | Pay | Status | Notes | Answers |\n"
        "|---|---|---|---|---|---|---|---|---|---|\n"
        f"| 1 | 2026-12-01 | Workable | https://jobs.example.com/{'x' * 120} | {long_co} | "
        "Senior Principal Quality Assurance and Test Automation Engineering Specialist (Remote, Contract) | "
        "PHP 35,000/mo | SUBMITTED | | |\n", encoding="utf-8")
    out = build_dashboard(tmp_path, tmp_path / "one.html")
    for width in (375, 768, 1280):
        page, errors = open_page(browser, file_url(out), width=width)
        assert page.locator("#rows tr").count() == 1
        overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 0, f"page scrolls sideways by {overflow}px at {width}px"
        page.locator(".co").click()
        assert page.evaluate("document.getElementById('panel').scrollWidth <= document.getElementById('panel').clientWidth")
        assert errors == []


def test_1000_rows(browser, tmp_path):
    from make_big_data import make
    make(tmp_path, rows=1000, posts=1)
    t0 = time.perf_counter()
    out = build_dashboard(tmp_path, tmp_path / "big.html")
    build_s = time.perf_counter() - t0
    page, errors = open_page(browser, "about:blank")
    t0 = time.perf_counter()
    page.goto(file_url(out))
    page.wait_for_selector("#rows tr")
    load_ms = (time.perf_counter() - t0) * 1000
    assert page.locator("#rows tr").count() == 200
    assert "800 left" in page.locator("#more-btn").inner_text()
    t0 = time.perf_counter()
    page.locator("#more-btn").click()
    page.wait_for_function("document.querySelectorAll('#rows tr').length === 1000")
    more_ms = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    page.fill("#q", "kestrel")
    page.wait_for_function("document.getElementById('announce').textContent.indexOf('shown') > 0 && "
                           "document.querySelectorAll('#rows tr').length < 1000")
    search_ms = (time.perf_counter() - t0) * 1000
    size_kb = out.stat().st_size / 1024
    print(f"\n1,000-row dashboard: build {build_s:.2f} s, file {size_kb:.0f} KB, first render {load_ms:.0f} ms, "
          f"show all {more_ms:.0f} ms, search {search_ms:.0f} ms")
    assert load_ms < 3000 and search_ms < 1000
    assert errors == []


def test_reduced_motion(browser, demo_dash):
    page, _ = open_page(browser, file_url(demo_dash), reduced=True)
    assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--dur').trim()") == "0ms"


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_axe_dashboard(browser, demo_dash, scheme):
    page, _ = open_page(browser, file_url(demo_dash), scheme=scheme)
    page.locator("#skipped summary").click()
    bad = axe_serious(page)
    if bad is None:
        pytest.skip("axe-playwright-python is not installed (needs Python 3.11+)")
    assert bad == [], json.dumps(bad, indent=1)[:2000]
    page.locator("#rows tr .co").first.click()
    page.wait_for_timeout(250)
    assert axe_serious(page) == []


def test_resume_and_portfolio(browser, tmp_path):
    for name in ("profile.md", "photo.svg"):
        shutil.copy(DEMO / name, tmp_path / name)
    code, out, err = run_script("resume_build.py", "--html-only", "--out", tmp_path / "resume.pdf", cwd=tmp_path)
    assert code == 0, err
    code, out, err = run_script("portfolio_build.py", "--out", tmp_path / "portfolio.html", cwd=tmp_path)
    assert code == 0, err
    for f in ("resume.html", "portfolio.html"):
        for scheme in ("light", "dark"):
            page, errors = open_page(browser, file_url(tmp_path / f), scheme=scheme)
            bad = axe_serious(page)
            if bad is not None:
                assert bad == [], f"{f} {scheme}: " + json.dumps(bad, indent=1)[:1500]
            assert page.locator("table").count() == 0  # ATS: no layout tables
            assert errors == []
    page, _ = open_page(browser, file_url(tmp_path / "resume.html"))
    headings = page.locator("h2").all_inner_texts()
    assert [h.title() for h in headings] == ["Summary", "Experience", "Projects", "Skills", "Education",
                                             "Certifications", "Languages"]
