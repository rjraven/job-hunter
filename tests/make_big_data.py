"""Make large FICTIONAL data sets for speed tests: a tracker, learn notes and job posts.

  python tests/make_big_data.py <folder> [--rows 1000] [--posts 300]

Everything is random and made up. Company names are built from word lists.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
from pathlib import Path

A = ["Lumen", "Tide", "Kestrel", "Orchard", "Salt", "Harbor", "Pine", "Glass", "Quill", "North", "Bay", "Copper",
     "Fern", "Wave", "Swift", "Bright", "Cedar", "Maple", "Iron", "Silver", "Blue", "Red", "Stone", "River"]
B = ["Ridge", "well", "Works", "Data", "marsh", "line", "crest", "wing", "feather", "beam", "front", "leaf",
     "field", "gate", "stone", "point", "path", "craft", "labs", "forge"]
C = ["", " Inc.", " Studio", " Analytics", " Digital", " Health", " Software", " Partners"]
ROLES = ["QA Tester", "QA Analyst", "Data Annotator", "Automation Specialist", "Test Automation Engineer",
         "Support Specialist", "Data Entry Assistant", "Junior QA Engineer", "Content Moderator", "AI Rater"]
SITES = ["Workable", "LinkedIn", "Indeed", "Greenhouse", "Lever", "JobStreet", "OnlineJobs.ph", "Himalayas"]
STATUS = ["SUBMITTED"] * 6 + ["FILLED"] * 2 + ["FOUND"] * 2 + ["WAITING ON USER"] + ["SKIPPED"]


def company(r: random.Random) -> str:
    return r.choice(A) + r.choice(B) + r.choice(C)


def make(folder: Path, rows: int = 1000, posts: int = 300, seed: int = 7) -> None:
    r = random.Random(seed)
    folder.mkdir(parents=True, exist_ok=True)
    start = dt.date(2026, 6, 1)
    lines = ["# Job tracker", "", "<!-- FICTIONAL generated test data -->", "",
             "| # | Date | Site | Job ID / URL | Company (aliases) | Role | Pay | Status | Notes | Answers |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    learn = ["# Skills to learn", "", "<!-- FICTIONAL generated test data -->", ""]
    for i in range(1, rows + 1):
        d = start + dt.timedelta(days=i * 190 // rows)
        c, role, site, st = company(r), r.choice(ROLES), r.choice(SITES), r.choice(STATUS)
        jid = f"{c[:2].upper()}-{r.randint(1000, 99999)}"
        notes = "Take the 20-minute skills test (link in the email)" if st == "WAITING ON USER" else ""
        pay = r.choice(["USD 6-8/h", "PHP 30,000/mo", "PHP 35-40k/mo", "USD 1,500/mo", ""])
        lines.append(f"| {i} | {d} | {site} | [{jid}](https://jobs.example.com/{i}) | {c} | {role} | {pay} | {st} "
                     f"| {notes} | applications/{i}/ |")
        if i % 3 == 0:
            learn += [f"## #{i} · {c} · {role}", f"- Job: https://jobs.example.com/{i}", "",
                      "### Tools to learn", "- Cypress: browser tests in JavaScript.", "",
                      "### Likely interview questions", "1. How do you write a good bug report?", ""]
        if i % 20 == 0:
            lines.append(f"| S{i // 20} | {d} | {site} | search: qa remote |  |  |  | SKIPPED | "
                         f"{company(r)} / QA Tester / onsite: \"report to our office\"<br>"
                         f"{company(r)} / VA / SCAM: \"pay a refundable training fee\" |  |")
    (folder / "tracker.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (folder / "learn.md").write_text("\n".join(learn) + "\n", encoding="utf-8")
    texts = [
        "Fully remote {role}. Test our API with Postman and log bugs in Jira. 1-2 years of experience. USD 7 per hour.",
        "{role}. This role is fully onsite in our Makati office. PHP 32,000 per month.",
        "{role}, remote. Pay a refundable training fee of PHP 1,500 before onboarding. PHP 30,000 monthly.",
        "{role}. Remote. 5+ years of experience in automation required. Playwright, Python.",
        "{role}. Remote. Handle inbound calls from US customers. PHP 30,000 per month.",
        "{role}. Remote, non-voice. Google Sheets, Excel and Zapier. PHP 35,000 - 40,000 per month.",
    ]
    data = []
    for i in range(posts):
        role = r.choice(ROLES)
        data.append({"id": f"B{i:03}", "title": role, "company": company(r), "url": f"https://jobs.example.com/b{i}",
                     "source": r.choice(SITES), "posted": str(dt.date(2026, 12, 1) + dt.timedelta(days=r.randint(0, 14))),
                     "text": (r.choice(texts).format(role=role) + " ") * r.randint(3, 8)})
    (folder / "posts.json").write_text(json.dumps(data, indent=1), encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("--rows", type=int, default=1000)
    p.add_argument("--posts", type=int, default=300)
    a = p.parse_args()
    make(Path(a.folder), a.rows, a.posts)
