"""A new user starts empty: no demo person, no demo applications."""
import subprocess
import sys
import zipfile

from conftest import ROOT, SKILL

DEMO_WORDS = ["Kai Navarro", "Lumen Ridge", "Tidewell", "example.com/kai"]


def test_package_has_no_demo_data():
    subprocess.run([sys.executable, str(ROOT / "tools" / "package_skill.py")], check=True,
                   capture_output=True, cwd=ROOT)
    with zipfile.ZipFile(ROOT / "dist" / "job-hunter.skill") as z:
        names = z.namelist()
        assert not [n for n in names if "/demo/" in n or n.startswith("demo/")]
        for n in names:
            if n.endswith("profile.template.md"):
                text = z.read(n).decode()
                assert not [w for w in DEMO_WORDS if w in text]


def test_new_folder_starts_empty(tmp_path):
    subprocess.run([sys.executable, str(SKILL / "scripts" / "tracker.py"), "--dir", str(tmp_path), "init"],
                   check=True, capture_output=True)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["learn.md", "tracker.md"]
    rows = [l for l in (tmp_path / "tracker.md").read_text().splitlines()
            if l.startswith("|") and not l.startswith("| #") and not l.startswith("|---")]
    assert rows == []
    assert not (tmp_path / "profile.md").exists()  # so the skill starts with onboarding
