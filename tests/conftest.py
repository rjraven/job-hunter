"""Shared test setup: import paths, the shared cases file and small helpers."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "job-hunter"
SCRIPTS = SKILL / "scripts"
EVALS = SKILL / "evals"
sys.path.insert(0, str(SCRIPTS))

CASES = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))


@pytest.fixture
def eval_profile():
    from common import load_profile
    return load_profile(EVALS / "eval-profile.md")


def run_script(name, *args, cwd=None, stdin=None):
    """Run one of the skill's scripts as the user would, and return (code, stdout, stderr)."""
    p = subprocess.run([sys.executable, str(SCRIPTS / name), *map(str, args)], cwd=cwd, input=stdin,
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr
