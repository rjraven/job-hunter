"""The skill's instructions: valid frontmatter, every referenced file exists, and the
rules the product promises are still written in SKILL.md."""
import re

import pytest
from conftest import ROOT, SKILL

TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "SKILL.md must start with --- frontmatter ---"
    return dict(re.findall(r"^(\w[\w-]*):\s*(.*)$", m.group(1), re.M))


def test_frontmatter():
    f = frontmatter(TEXT)
    assert f["name"] == "job-hunter"
    assert 0 < len(f["description"]) <= 1024
    assert len(TEXT.splitlines()) < 500  # the docs say: keep SKILL.md under 500 lines


def test_every_referenced_file_exists():
    refs = set(re.findall(r"((?:references|scripts|templates|evals)/[\w./-]+\.\w+)", TEXT))
    assert refs
    missing = [r for r in sorted(refs) if not (SKILL / r).exists()]
    assert missing == []


@pytest.mark.parametrize("name", ["hunt", "apply", "tracker", "prep", "resume"])
def test_slash_command_skills(name):
    text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
    f = frontmatter(text)
    assert f["name"] == name and f["disable-model-invocation"] == "true"
    assert "$ARGUMENTS" in text


PROMISES = {
    "one onboarding question per message": r"ONE question per message",
    "never submit without a yes naming the application": r"Never press the final Submit without an explicit yes that names that application",
    "a batch yes must answer a list naming every application": r"names every application by company and role",
    "a yes in advance still stops when something new comes up": r"stop before Submit on any application where something new came up",
    "minimal human interaction": r"minimal human interaction",
    "human-only tab stays open": r"Leave its browser tab open",
    "a stuck application never stops the batch": r"Never let one stuck application stop the batch",
    "consent setting with an 'all' option": r"`all` \(tick every consent box",
    "never type passwords or codes": r"Never type passwords",
    "never solve CAPTCHAs": r"Never solve CAPTCHAs",
    "never invent experience": r"Never invent experience",
    "duplicate check before every application": r"Before every application, run `scripts/tracker.py check`",
    "interview prep sheet per application": r"interview-prep\.md",
    "skills to learn per application": r"Add one section to `learn.md`",
}


@pytest.mark.parametrize("promise", list(PROMISES))
def test_promise_is_in_skill_md(promise):
    assert re.search(PROMISES[promise], TEXT), f"SKILL.md no longer says: {promise}"
