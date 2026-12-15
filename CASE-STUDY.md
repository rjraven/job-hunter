# Case study: job-hunter

## The problem

Looking for a job online is slow and risky. A job seeker reads dozens of posts a day. Many "remote" jobs are really onsite, many "junior" jobs want five years, and some posts are scams that ask for a training fee or a copy of your passport. Applying means retyping the same facts into a different form every time, and after two weeks it's easy to apply to the same job twice under an agency's other name.

An AI assistant can do most of this work, but only if it is careful. It must not invent experience, must not type passwords or codes, must not press Submit by itself, and must explain every decision so the person can check it.

## What I built

A Claude skill, also packaged as a Claude Code / Cowork plugin, with six modes: onboarding, hunt, apply, resume and portfolio, interview prep, and status. Claude follows the rules and formats in `SKILL.md`, and calls small Python scripts (standard library only) for the parts that should be exact and testable:

- `scam_check.py`: a rule-based red-flag scan. Every flag quotes the text that matched.
- `fit_score.py`: hard filters (onsite, location, phone work, years, pay, video, piece-rate, blocked words, language) and a 0–100 score with reasons and "tools to learn".
- `triage.py`: one verdict per post (APPLY, SKIP or SCAM) and ranking for a batch.
- `tracker.py`: the tracker table and the duplicate check (company aliases, role titles, job IDs, reposts on other sites).
- `resume_build.py`, `portfolio_build.py`, `dashboard_build.py`: single-file HTML pages, and a PDF printed with headless Chrome or Edge.

The user's data stays in plain markdown files in their own folder. There are no accounts and no keys.

The workflow aims for **minimal human interaction**:
1. The user gives context once: resume, project folders, links and a few lines about what they want.
2. Claude reads all of it and asks only what's missing, one question per message, with its best guess ready.
3. Claude then finds one job or a batch and tailors each application to that company's needs.
4. It fills every form in its own tab and writes a skills-to-learn note and an interview prep sheet for each job.
5. It submits after the user's yes. One yes can cover a batch when it names every job.
6. The user steps in only for sign-ins and the steps a site keeps human-only (CAPTCHAs, emailed codes, video introductions). Those tabs are left open on the exact page, and the batch goes on.

## Safety design

The safety rules are the first section of `SKILL.md`, before any how-to, so they are read first. Three decisions matter most:

1. **The human-only list is explicit.** CAPTCHAs, passwords, ID, emailed codes, payments, skills tests and recordings are always handed back. The tracker row becomes `WAITING ON USER`, with the exact next step in its notes. The dashboard shows these rows in a "Needs you" strip at the very top.
2. **Submit needs a yes that names the application.** For speed, one yes can cover a batch, but only when it answers a list that names every job ("apply and submit 1–4", or the batch summary). "Apply to everything" names nothing, so it is not enough. Even after a yes in advance, Claude stops on any job where something new came up: a fact not in the profile, a fee, an ID upload, a consent box outside the user's setting. The summary lists every answer Claude wrote and every box it ticked.
3. **Nothing is invented.** When a form needs a fact that isn't in `profile.md`, Claude stops and asks one question, then saves the answer.

On the code side, every page inserts job text with `textContent`, and the data is embedded as JSON with `<` escaped. A test puts `<script>`, `<img onerror>` and `javascript:` links into every tracker field and checks that nothing runs.

## Design

The goal was a UI that a first-time user understands in 5 seconds: one question per screen, typography instead of boxes, colour only where it means something. `design/DESIGN.md` has the principles, the tokens with measured contrast, the wireframes, and two alternatives I rejected: a Kanban board (it breaks at 1,000 applications and hides the one urgent thing) and big coloured KPI cards (colour without meaning).

Design QA: 4 pages × 3 widths (375, 768, 1280 px) × light and dark = 24 screenshots, each scanned with axe-core and checked for console errors and sideways scrolling. I looked at every screenshot. That's how the design fixes below were found.

## Real bugs I hit while building

I found 14 real bugs: 13 while building, and 1 after publishing, by checking the live site. These are the three most useful ones, plus the one I found after publishing.

### 1. Monthly pay became 160 times bigger per hour

- **What happened:** after the first eval run scored 20/20, I wrote 16 new tricky job-post wordings to test it. Several gave strange pay results. A "PHP 25,000 per month, no experience" post was flagged "unrealistic pay".
- **How I found it:** I made the eval stricter: two scam posts must NOT have the unrealistic-pay flag. The score dropped from 20/20 to 18/20. Both posts were correctly SCAM for other reasons, so the wrong flag had been hidden.
- **Root cause:** `Pay.in_period()` converted periods with the factor upside down (`160 / 1` instead of `1 / 160`). PHP 25,000 a month became PHP 4,000,000 an hour. Same-period comparisons were fine, so most tests passed.
- **Fix and proof:** flipped the factor and added conversion cases (month→hour, hour→month, year→hour) to the shared test file. Eval back to 20/20, and the golden verdict file was checked by hand before saving.
- **Lesson:** a perfect first score on tests you wrote yourself proves little. Test the "should NOT happen" side too.

### 2. "Hidden" controls were still on screen

- **What happened:** on an empty dashboard, the search box and filter chips stayed visible, although the code set `hidden = true`.
- **How I found it:** the Playwright test checks `is_visible()`, not the `hidden` attribute. I had seen this class of bug in an earlier project, so I wrote the test to catch it.
- **Root cause:** the CSS rule `.controls { display: flex }` is more specific than the browser's own `[hidden] { display: none }`, so it wins.
- **Fix and proof:** one rule in the shared tokens file, `[hidden] { display: none !important; }`, so every page is safe. The empty-state test passes, and all 24 design-QA runs are unchanged.

### 3. axe-core found three serious accessibility issues I had missed

- **Label in name (WCAG 2.5.3):** "Open job ↗" links had an `aria-label` that didn't contain the visible words, so a voice-control user saying "click Open job" would fail. Fix: visible text plus visually-hidden extra text.
- **Contrast:** the faint count on the selected filter chip measured 4.39:1, just under 4.5. I had measured that colour on white and on the panel grey, but not on the pressed-chip grey. Fix: a darker grey there, plus a written rule in `DESIGN.md`.
- **Links by colour only, and a scroll box with no keyboard access** on the demo site. Fix: underline links inside sentences; `tabindex="0"` on the code box.
- **Lesson:** measuring tokens one by one isn't enough. Combinations matter, and an automated scan in every width and mode finds them.

### 4. The live site said "100+ tests" (found after publishing)

- **What happened:** CI was green and the demo site loaded, but its "automated tests" number said "100+" (the fallback text) and the CI summary said "Tests passed:" with nothing after it.
- **How I found it:** after publishing, I opened the live site and the CI summary instead of trusting the green tick.
- **Root cause:** `pytest.ini` already adds `-q`. CI added a second `-q`, and `pytest -qq` doesn't print the "N passed" line that the CI step reads. I reproduced it locally.
- **Fix:** CI now runs pytest without the extra `-q`.
- **Lesson:** a green build isn't the same as a correct result. Check what users actually see.

### The other bugs

- "Applicants must be located in the Philippines" was read as onsite work.
- "PHP 32,000" was listed as a programming language to learn.
- "P250 per hour" lost its currency.
- "EUR 2.800" (European thousands separator) was read as 2.8.
- "$500 a day, no company, no link" was only a warning.
- "per approved rating" wasn't recognised as piece-rate pay.
- A filter chip clicked within 80 ms of typing used the old search text.
- Cover-letter line breaks disappeared in the side panel.

Each one now has a test case.

## Design improvements (before → after)

- On phones, the "Needs you" links sat between a job's title and its instruction. Now the instruction comes first.
- The pipeline numbers and filter chips left one item alone on a line. They are now in grids.
- Status labels sat 1.5 px lower than the rest of the row. I measured this with `getBoundingClientRect` and fixed the alignment.
- The Letter-size resume jumped straight to a compact layout and left a quarter of the page empty. It now tries three density levels and stops at the first that fits on one page.

## Results (run on 2026-12-15)

| Measure | Result |
|---|---|
| Automated tests | 130 passed |
| Evals: job posts | 18/20 before the pay fix → 20/20 after |
| Evals: duplicate checks / form checklists | 5/5 / 6/6 |
| axe-core, 24 runs | 0 serious or critical |
| 1,000-row tracker duplicate check | 31 ms |
| 300 posts through scam check + fit score | 0.88 s |
| 1,000-row dashboard first render / search | 116 ms / 108 ms |
| Package test (unzipped in a clean folder) | SKILL.md and every referenced file present; evals 30/30 from the package |

