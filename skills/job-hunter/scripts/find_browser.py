"""Find a Chrome, Edge or Chromium browser that can print a page to PDF.

  python find_browser.py        prints the path it found, or how to fix it

Every Windows PC has Microsoft Edge, so Windows always works. Set the
JH_BROWSER environment variable to use a different browser.
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def candidates() -> list[str]:
    system = platform.system()
    out: list[str] = []
    if os.environ.get("JH_BROWSER"):
        out.append(os.environ["JH_BROWSER"])
    if system == "Windows":
        roots = [os.environ.get(k, "") for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
        for root in filter(None, roots):
            out += [str(Path(root) / "Google/Chrome/Application/chrome.exe"),
                    str(Path(root) / "Microsoft/Edge/Application/msedge.exe"),
                    str(Path(root) / "Chromium/Application/chrome.exe")]
    elif system == "Darwin":
        out += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge",
                 "microsoft-edge-stable", "msedge", "chrome"):
        found = shutil.which(name)
        if found:
            out.append(found)
    return out


def find_browser() -> str | None:
    for c in candidates():
        if c and Path(c).is_file():
            return c
    return None


def print_to_pdf(html_path: Path, pdf_path: Path, browser: str | None = None, timeout: int = 90) -> None:
    """Print a local HTML file to PDF with headless Chrome or Edge."""
    browser = browser or find_browser()
    if not browser:
        raise FileNotFoundError("No Chrome or Edge found. Install Google Chrome, or set JH_BROWSER to the browser's path.")
    pdf_path = pdf_path.resolve()
    if pdf_path.exists():
        pdf_path.unlink()
    with tempfile.TemporaryDirectory(prefix="jh-browser-") as profile_dir:
        args = [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--no-first-run",
                "--disable-extensions", f"--user-data-dir={profile_dir}", f"--print-to-pdf={pdf_path}",
                html_path.resolve().as_uri()]
        if platform.system() == "Linux" and ((hasattr(os, "geteuid") and os.geteuid() == 0) or os.environ.get("CI")):
            args.insert(1, "--no-sandbox")  # root in containers, and CI runners without a usable sandbox
        subprocess.run(args, capture_output=True, timeout=timeout, check=False)
    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise RuntimeError(f"The browser did not write {pdf_path.name}. Try closing all {Path(browser).stem} windows "
                           "and run this again.")


def pdf_page_count(pdf_path: Path) -> int:
    import re
    data = Path(pdf_path).read_bytes()
    return len(re.findall(rb"/Type\s*/Page(?![s\w])", data))


if __name__ == "__main__":
    b = find_browser()
    if b:
        print(b)
    else:
        print("No Chrome or Edge found. Install Google Chrome, or set JH_BROWSER to the browser's path.")
        sys.exit(1)
