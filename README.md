# job-hunter

[![Tests](https://github.com/rjraven/job-hunter/actions/workflows/ci.yml/badge.svg)](https://github.com/rjraven/job-hunter/actions/workflows/ci.yml)
![Evals 31/31](https://img.shields.io/badge/evals-31%2F31-1E8A4F)
![axe-core: 0 serious](https://img.shields.io/badge/axe--core-0%20serious-1E8A4F)
![License MIT](https://img.shields.io/badge/license-MIT-2F54D1)

A Claude skill and plugin that **finds jobs that fit you, skips the scams, fills the applications in your browser (one or a whole batch), and submits only after your yes.** You give your context once: resume, project folders, preferences. Claude does the rest, and hands you only sign-ins and the few steps a site lets only a human do. It works for job seekers in any country.

**New here? Read the [simple guide](docs/GUIDE.md).**

**Live demo: [rjraven.github.io/job-hunter](https://rjraven.github.io/job-hunter/)**. Click through the tracker dashboard of Kai Navarro, a fictional job seeker two weeks into a search.

![The tracker dashboard: a "Needs you" strip, quiet pipeline numbers and the list of applications](docs/images/dashboard.png)

## Demo

![Searching, filtering, opening an application and the skipped scams](docs/images/demo.gif)

Search the list, filter it, open an application to see the answers Claude wrote, the cover letter and the "skills to learn" notes, then open "Skipped jobs" to see the scams it caught, each with the text that gave it away.

## What it does

| You say | Claude does |
|---|---|
| "Set me up for my job search" | Reads everything you send at once (resume, project folders, links, a few lines about what you want), writes `profile.md`, then asks only what's missing, **one question at a time**, with its best guess ready. Nothing is invented |
| "Find me a job" / "Find me 10 jobs" | Searches job boards and JSON feeds, removes scams, bad fits and jobs you already applied to, ranks the rest, and shows one job or a numbered list |
| "Apply to 1, 3 and 4" / "Apply and submit all" | Tailors each cover letter and answer to that company's needs, fills each form in its own tab, reads every field back, and submits after your yes. One yes can cover a batch when it names every job |
| (any human-only step) | Leaves that job's tab open on the exact page, marks it "Needs you", and goes on with the next job |
| "Make my resume" | Builds a one-page, ATS-friendly resume (HTML and PDF) and a simple portfolio page from your real projects |
| (after every application) | Writes a SKILLS TO LEARN note and an interview prep sheet: what they need, your matching facts, likely questions with true answers, questions to ask them |
| "How is my search going?" | Shows a daily recap and opens the dashboard |

Everything lives in plain files in your own folder: `profile.md`, `tracker.md`, `learn.md` and `applications/<company>-<role>/` (answers, cover letter, interview prep). No accounts and no API keys.

## Install

**Claude Code or Cowork (plugin).** Adds the skill and five slash commands:

```
/plugin marketplace add rjraven/job-hunter
/plugin install job-hunter@rjraven
```

**Claude apps (skill file).** Download [`job-hunter.skill`](https://rjraven.github.io/job-hunter/downloads/job-hunter.skill), then in Claude open **Customize → Skills** and upload it. Say "set me up for my job search" to start.

To search job sites and fill forms, Claude needs a browser: install [Claude in Chrome](https://claude.com/chrome). The scripts need Python 3.9 or newer (standard library only).

## Modes and slash commands

| Mode | Slash command | Result |
|---|---|---|
| Onboarding | (starts on its own when there is no `profile.md`) | `profile.md`, one question at a time |
| Hunt | `/job-hunter:hunt [role, category or how many]` | One next-job card, or a numbered job list: pay, fit score with reasons, red flags |
| Apply | `/job-hunter:apply [tracker #, URL or list]` | Filled forms (one or a batch), a summary, then your yes; open tabs for your steps |
| Resume & portfolio | `/job-hunter:resume [a4 or letter]` | `resume.pdf`, `resume.html`, `portfolio.html` |
| Prep | `/job-hunter:prep [tracker #]` (also runs after every application) | A section in `learn.md` and `interview-prep.md` |
| Status | `/job-hunter:tracker` | The daily recap and `dashboard.html` |

The slash commands are small skills that start the main skill in one mode. Plugin commands carry the plugin's name as a prefix, which is how Claude Code names them.

## Safety rules

These rules sit at the top of [`SKILL.md`](skills/job-hunter/SKILL.md). They only add to Claude's own safety rules.

- **Never submits without your yes.** One yes can cover a batch only when it names every application. Even after "apply and submit", it stops on any job where something new came up (a fact not in your profile, a fee, an ID upload, an unexpected consent box).
- **Never types passwords, one-time codes, ID numbers or bank numbers.** Sign-ins, CAPTCHAs, ID checks, emailed codes, payments, skills tests and video recordings are yours: the tab stays open on that page, and the tracker row says exactly what to do.
- **Never invents** experience, employers, numbers, certificates or language levels. If a form needs a fact it doesn't have, it asks you one question.
- **Skips scams:** upfront fees, requests for bank or ID details before an offer, chat-app-only contact, unrealistic pay, piece-rate pay with no base.
- **Never applies twice:** before every application it checks company names, agency aliases, role titles, job IDs and reposts on other sites.
- Uses "Sign in with Google" only if your profile allows it. Consent checkboxes follow your setting: ask, required only, or all ("please select all consent every time").

## How it works

```
 you ──► Claude + job-hunter skill (SKILL.md: rules, modes, chat formats)
            │
            ├─ references/   browser playbook · job sources · scam & fit rules · writing guide
            │
            ├─ scripts/      (Python standard library, run in your folder)
            │    triage.py ── scam_check.py  red flags, each with the matching text
            │              └─ fit_score.py   hard filters + score 0–100 + tools to learn
            │    tracker.py   add / update / duplicate check (aliases, job IDs, reposts)
            │    resume_build.py · portfolio_build.py · dashboard_build.py
            │
            ├─ Claude in Chrome ──► job boards and application forms (stops before Submit)
            │
            └─ your folder:  profile.md · tracker.md · learn.md · applications/ · dashboard.html
```

The dashboard, resume and portfolio are single, self-contained HTML files: no framework, no web fonts, no internet needed. Job text is always shown as text, so a `<script>` inside a job post can't run. The design system (principles, tokens, wireframes and two rejected alternatives) is in [`design/DESIGN.md`](design/DESIGN.md).

## Project layout

```
.claude-plugin/        plugin.json, marketplace.json, icon
skills/job-hunter/     the skill: SKILL.md, references/, scripts/, templates/, evals/
skills/hunt … resume/  the five slash commands
tests/                 unit, golden-file, speed and real-browser tests (cases.json is shared)
demo/                  the fictional demo person's files (a showcase only; your own files start empty)
site/                  the demo site (built by CI into GitHub Pages)
design/                DESIGN.md
docs/                  GUIDE.md (how to use it), design-qa.md, images
tools/                 package_skill.py (builds and tests dist/)
```

## Testing

Run `run-tests.bat` on Windows (the evals print `TOTAL: 31/31`), or `python -m pytest` and `python skills/job-hunter/evals/run_evals.py`.

| Check | Result (run on 2026-12-15) |
|---|---|
| Automated tests (pytest) | 130 passed |
| Evals: 20 fictional job posts (APPLY / SKIP with reason / SCAM with flags) | 20/20 |
| Evals: tracker duplicate cases (aliases, reposts, same job ID) | 5/5 |
| Evals: form-filling scenario checklists (including a bulk batch) | 6/6 complete |
| Accessibility: axe-core, 4 pages × 375/768/1280 px × light/dark | 0 serious or critical issues in 24 runs |
| 1,000-row tracker: one duplicate check | 31 ms |
| 300 job posts through scam check and fit score | 0.88 s |
| 1,000-row dashboard: build / first render / search | 0.14 s / 116 ms / 108 ms |

- **Shared cases:** `tests/cases.json` holds the pay, years, language, tool, scam, fit and matching cases that the tests read.
- **Skill contract:** `tests/test_skill_md.py` fails if a promise disappears from `SKILL.md` (one question at a time, a yes that names each application, open tabs for human steps, and so on).
- **Golden files:** `tests/golden/` holds checked outputs (eval verdicts, demo dashboard data, resume and portfolio HTML). Tests compare them exactly.
- **Real browser:** Playwright clicks through the dashboard, checks keyboard-only use and the focus trap in the side panel, checks that hidden things are really off screen, tries HTML and `<script>` in every field, and runs axe-core.
- **Bad input:** empty and missing files, broken markdown tables, `|` inside cells, emoji, non-English posts.
- **The first eval score was not the final one.** A stricter eval found two scam flags raised for the wrong reason (18/20). The cause was a pay-conversion bug. After the fix: 20/20. See [CASE-STUDY.md](CASE-STUDY.md).

The design QA results (screens, widths, modes, keyboard and states) are in [docs/design-qa.md](docs/design-qa.md). CI runs all of this on every push, builds the packages, and publishes the demo site.

## Known limitations

- The scam and fit checks read words, not meaning. They are a first pass. The skill tells Claude to read every post in full as well.
- Pay can only be compared in currencies that `profile.md` lists a minimum for. Other currencies are reported, not guessed.
- Language detection covers English, Spanish, German, French, Portuguese, Italian, Dutch, Indonesian and Filipino.
- Job sites change often. `references/job-sources.md` marks which facts were checked on 2026-12-15 and which to check first.
- The PDF resume needs Chrome or Edge (every Windows PC has Edge). Without one, the HTML version is built and can be printed from any browser.
- Filling forms needs a browser tool such as Claude in Chrome. Without one, job-hunter still finds, checks, tracks and writes the materials.

## Credits and license

Made by RJ Raven Lariosa. MIT license, see [LICENSE](LICENSE).

All people, companies, jobs and links in `demo/`, `evals/` and `tests/` are fictional. Links use the reserved `example.com` domain. Accessibility checks use [axe-core](https://github.com/dequelabs/axe-core) through [axe-playwright-python](https://pypi.org/project/axe-playwright-python/).
