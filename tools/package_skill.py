"""Build and test the packages in dist/.

  python tools/package_skill.py

Makes:
  dist/job-hunter.skill        the skill, for Claude apps (Customize > Skills > upload)
  dist/job-hunter.zip          the same file with a .zip name
  dist/job-hunter-plugin.zip   the plugin folder (skills + manifest), for "Upload plugin"

Then tests them: unzips each one into a new empty folder, checks that SKILL.md
and every file it mentions are there, and runs a script from the unzipped copy.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
DIST = ROOT / "dist"
FIXED_TIME = (2026, 1, 1, 0, 0, 0)  # same bytes every build
SKIP = {"__pycache__", ".pytest_cache", ".DS_Store"}


def files_under(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file() and not (set(p.parts) & SKIP) and p.suffix != ".pyc")


def write_zip(target: Path, entries: list[tuple[Path, str]]) -> None:
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for src, name in entries:
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, src.read_bytes())


def referenced_paths(skill_md: str) -> set[str]:
    return set(re.findall(r"`?((?:references|scripts|templates|evals)/[\w./-]+\.\w+)`?", skill_md))


def check_skill_folder(folder: Path) -> list[str]:
    problems = []
    md = folder / "SKILL.md"
    if not md.exists():
        return [f"{folder.name}/SKILL.md is missing"]
    text = md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        problems.append("SKILL.md has no frontmatter")
    else:
        front = dict(re.findall(r"^(\w[\w-]*):\s*(.*)$", m.group(1), re.M))
        if front.get("name") != folder.name:
            problems.append(f"name '{front.get('name')}' does not match the folder '{folder.name}'")
        if not front.get("description") or len(front["description"]) > 1024:
            problems.append("description is missing or longer than 1,024 characters")
    for ref in sorted(referenced_paths(text)):
        if not (folder / ref).exists():
            problems.append(f"SKILL.md mentions {ref}, which is not in the package")
    return problems


def main() -> int:
    DIST.mkdir(exist_ok=True)
    skill = SKILLS / "job-hunter"
    skill_entries = [(p, "job-hunter/" + p.relative_to(skill).as_posix()) for p in files_under(skill)]
    write_zip(DIST / "job-hunter.skill", skill_entries)
    shutil.copyfile(DIST / "job-hunter.skill", DIST / "job-hunter.zip")
    plugin_entries = [(p, "job-hunter/" + p.relative_to(ROOT).as_posix())
                      for p in files_under(ROOT / ".claude-plugin") + files_under(SKILLS)]
    plugin_entries += [(ROOT / n, f"job-hunter/{n}") for n in ("README.md", "LICENSE") if (ROOT / n).exists()]
    write_zip(DIST / "job-hunter-plugin.zip", plugin_entries)

    # --- test the packages in clean folders
    failures = []
    with tempfile.TemporaryDirectory(prefix="jh-pkg-") as tmp:
        tmp = Path(tmp)
        with zipfile.ZipFile(DIST / "job-hunter.skill") as z:
            names = z.namelist()
            if not all(n.startswith("job-hunter/") for n in names):
                failures.append("job-hunter.skill: every entry must start with job-hunter/")
            z.extractall(tmp / "skill")
        failures += [f"job-hunter.skill: {p}" for p in check_skill_folder(tmp / "skill" / "job-hunter")]
        work = tmp / "work"
        work.mkdir()
        r = subprocess.run([sys.executable, str(tmp / "skill/job-hunter/scripts/tracker.py"), "--dir", str(work), "init"],
                           capture_output=True, text=True)
        if r.returncode != 0 or not (work / "tracker.md").exists():
            failures.append(f"the unzipped tracker.py did not run: {r.stderr.strip()}")
        r = subprocess.run([sys.executable, str(tmp / "skill/job-hunter/evals/run_evals.py")], capture_output=True, text=True)
        eval_line = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
        if r.returncode != 0:
            failures.append(f"the evals failed inside the package: {eval_line}")

        with zipfile.ZipFile(DIST / "job-hunter-plugin.zip") as z:
            z.extractall(tmp / "plugin")
        plugin = tmp / "plugin" / "job-hunter"
        manifest = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        if manifest.get("name") != "job-hunter":
            failures.append("plugin.json name is not job-hunter")
        if (plugin / "bin").exists():
            failures.append("the plugin has a top-level bin/ folder, which Claude apps refuse to install")
        commands = sorted(p.parent.name for p in (plugin / "skills").glob("*/SKILL.md"))
        for name in commands:
            failures += [f"plugin skill {name}: {p}" for p in check_skill_folder(plugin / "skills" / name)]
        for needed in ("hunt", "apply", "tracker", "prep", "resume", "job-hunter"):
            if needed not in commands:
                failures.append(f"plugin is missing skills/{needed}")

    for f in ("job-hunter.skill", "job-hunter.zip", "job-hunter-plugin.zip"):
        print(f"dist/{f}: {(DIST / f).stat().st_size / 1024:.0f} KB")
    print(f"Skill files: {len(skill_entries)}. Plugin skills: {', '.join(commands)}.")
    print(f"Evals run from the unzipped package: {eval_line}")
    if failures:
        print("PACKAGE TEST FAILED:\n- " + "\n- ".join(failures))
        return 1
    print("Package test passed: SKILL.md and every file it mentions are in the package, and the scripts run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
