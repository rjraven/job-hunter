"""Realistic size: 1,000 tracker rows and 300 job posts. Prints the real times."""
import time

import pytest
from conftest import EVALS
from make_big_data import make

from common import load_profile, load_tracker
from jobpost import load_batch
from tracker import check
from triage import triage


@pytest.fixture(scope="module")
def big(tmp_path_factory):
    folder = tmp_path_factory.mktemp("big")
    make(folder, rows=1000, posts=300)
    return folder


@pytest.mark.slow
def test_tracker_1000_rows_check(big):
    t0 = time.perf_counter()
    tracker = load_tracker(big / "tracker.md")
    parse = time.perf_counter() - t0
    assert len([r for r in tracker.rows if not r.is_skip_batch]) == 1000
    t0 = time.perf_counter()
    for _ in range(20):
        check(tracker, "Lumen Ridge", "QA Tester", ["LR Staffing"], "LR-1234", "https://jobs.example.com/x", "Indeed")
    per_check = (time.perf_counter() - t0) / 20
    print(f"\n1,000-row tracker: parse {parse * 1000:.0f} ms, one duplicate check {per_check * 1000:.0f} ms")
    assert per_check < 1.0


@pytest.mark.slow
def test_300_posts_triage(big):
    profile = load_profile(EVALS / "eval-profile.md")
    posts = load_batch(big / "posts.json")
    t0 = time.perf_counter()
    verdicts = [triage(p, profile)["verdict"] for p in posts]
    elapsed = time.perf_counter() - t0
    print(f"\n300 posts through scam_check + fit_score: {elapsed:.2f} s "
          f"({verdicts.count('APPLY')} apply, {verdicts.count('SKIP')} skip, {verdicts.count('SCAM')} scam)")
    assert len(verdicts) == 300
    assert elapsed < 30
