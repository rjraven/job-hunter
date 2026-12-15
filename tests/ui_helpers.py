"""Start a real browser for the UI tests: Chrome, then Edge, then Playwright's own Chromium."""
import os
import sys
from pathlib import Path

from conftest import ROOT

sys.path.insert(0, str(ROOT / "skills" / "job-hunter" / "scripts"))


def launch(p):
    exe = os.environ.get("JH_BROWSER")
    tries = ([{"executable_path": exe}] if exe else []) + [{"channel": "chrome"}, {"channel": "msedge"}, {}]
    last = None
    for opts in tries:
        try:
            return p.chromium.launch(args=["--no-sandbox"] if sys.platform.startswith("linux") else [], **opts)
        except Exception as e:  # browser not installed: try the next one
            last = e
    raise RuntimeError(f"No browser for the UI tests: {last}")


def axe_serious(page):
    """Run axe-core in the page. Returns serious and critical violations (empty list = pass)."""
    try:
        from axe_playwright_python.sync_playwright import Axe
    except ImportError:
        return None
    results = Axe().run(page)
    return [v for v in results.response["violations"] if v["impact"] in ("serious", "critical")]


def file_url(path) -> str:
    return Path(path).resolve().as_uri()
