# job-hunter design system

The interface must feel calm and precise. A first-time user should understand every screen in 5 seconds. Each screen answers one question, typography does the work, and colour always means something.

## 1. Principles

1. **One job per screen.** The dashboard answers "What needs me today?" The resume answers "Who is this person, in one page?" The portfolio answers "What have they built?"
2. **One primary action per screen at most.** The dashboard has none: rows and links are enough. The demo landing page has one: "Install".
3. **No decoration.** No gradients, no stacked shadows, no icons that don't carry meaning, no emoji, no illustrations.
4. **Typography does the work.** Hierarchy comes from size, weight and space. Boxes are used only where a surface has a different job (the "Needs you" strip, the side panel).
5. **Colour means something.** Everything is neutral grey, except one accent (links, focus and the single primary action) and four status colours. A status colour is always a small dot next to a text label, never colour alone.
6. **White space on an 8 px grid.** Content is at most 960 px wide.
7. **Designed empty states.** One sentence and what to do next. Never a blank page.
8. **Works for everyone.** WCAG AA contrast, full keyboard use, visible focus, `prefers-reduced-motion`, and light and dark mode from `prefers-color-scheme`.
9. **Fast and offline.** Each page is one self-contained HTML file: no frameworks, no web fonts, no CDNs.

## 2. Tokens (`skills/job-hunter/templates/tokens.css`)

Defined once as CSS variables. The build scripts inline the file into every page, so each page stays one file.

### Type

| Token | Value | Why |
|---|---|---|
| `--font-sans` | `system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif` | The fonts the user's computer already has: instant load, and they look native on Windows (Segoe UI), macOS (SF) and Linux |
| `--font-mono` | `ui-monospace, "SF Mono", "Cascadia Mono", Consolas, "Liberation Mono", monospace` | Job IDs and quoted red-flag text |
| `--text-12 … --text-40` | 12, 14, 16, 20, 28, 40 px | Six steps are enough. Each step is about 1.25–1.4× the one below, so levels are clearly different |
| `--leading-body` / `--leading-tight` | 1.5 / 1.2 | Readable body text, compact headings |
| Weights | 400, 500, 600 | Three weights only. 600 for titles, 500 for labels, 400 for reading |
| `font-variant-numeric: tabular-nums` | on counts, money and dates | Numbers line up in columns |

### Space

`--space-1 … --space-8` = 4, 8, 12, 16, 24, 32, 48, 64 px. Every gap and padding uses one of these.

### Colour

Neutrals, 9 steps, tuned separately for each mode:

| Token | Light | Dark | Used for |
|---|---|---|---|
| `--n-0` | `#FFFFFF` | `#111113` | Page background |
| `--n-50` | `#F7F7F8` | `#17171A` | Panels, hover |
| `--n-100` | `#EFEFF2` | `#1E1E22` | Pressed, selected chip |
| `--n-200` | `#E4E4E8` | `#2A2A30` | Hairlines |
| `--n-300` | `#CDCDD3` | `#3A3A42` | Control borders |
| `--n-500` | `#6E6E78` | `#8A8A94` | Secondary text (faint) |
| `--n-600` | `#5C5C66` | `#A3A3AD` | Muted text |
| `--n-800` | `#2A2A30` | `#D4D4DA` | Strong text |
| `--n-900` | `#151518` | `#EDEDEF` | Main text |

Measured contrast (WCAG ratio, light / dark): main text on background 18.2 / 16.1; muted text 6.6 / 7.5; faint text 5.0 / 5.5 (4.7 / 5.2 on panels). All are above AA (4.5).

Rule learned from the axe-core scan: faint text (`--n-500`) is only allowed on `--n-0` and `--n-50`. On the pressed-chip grey (`--n-100`) it measured 4.39:1, so text there uses `--n-600` (muted) instead.

**Accent: `#2F54D1` (light), `#8EA6FF` (dark).** A calm indigo-blue.
- **Why blue:** in almost every app people already use, blue means "you can act here" (a link, a focused field). Nothing needs to be learned.
- **Why this blue:** it sits far from the four status hues (green, amber, grey, red), so an action is never mistaken for a status. No meaning depends on telling blue from red or green, which helps colour-blind users.
- **Contrast:** 6.35:1 on white and 5.93:1 on the panel grey (light); 8.13:1 on near-black (dark). Text on an accent button is white in light mode (6.35:1) and near-black in dark mode (8.13:1), because white on the light dark-mode blue is only 2.32:1.

**Status** (a 8 px dot plus a text label, always):

| Status | Light | Dark | Dot contrast on background |
|---|---|---|---|
| Submitted | `#1E8A4F` | `#3FBF78` | 4.4 / 8.0 |
| Waiting on you | `#B86E00` | `#E7A43A` | 4.0 / 8.8 |
| Skipped | `#8C8C96` | `#7A7A84` | 3.3 / 4.4 |
| Scam | `#C8361F` | `#F2664F` | 5.3 / 6.1 |
| Found, Filled | hollow dot in `--n-500` | | |

Non-text graphics need 3:1 (WCAG 1.4.11). Every dot passes in both modes.

### Shape and motion

| Token | Value |
|---|---|
| `--radius-control` | 6 px (inputs, chips, buttons) |
| `--radius-surface` | 10 px (strip, panel, cards) |
| `--hairline` | 1 px solid `--n-200` |
| `--ease` | `cubic-bezier(0.2, 0, 0, 1)` (ease-out) |
| `--dur-fast` / `--dur` | 120 ms / 180 ms, opacity and transform only |

With `prefers-reduced-motion: reduce`, every duration becomes 0.

## 3. Wireframes

### Tracker dashboard (`dashboard.html`)

```
┌──────────────────────────────────────────────────────────────┐
│ Good morning, Mika.                                   28/600 │
│ Tuesday, 15 December 2026 · 14 sent so far. 2 need you.  16  │
│                                                              │
│ ┌ Needs you ───────────────────────────────────────────────┐ │
│ │ ● Orchard Data Co. · Data Annotator                      │ │
│ │   Take their 20-minute skills test.          Open job ↗  │ │
│ │ ● Lumen Ridge · QA Tester                                │ │
│ │   Paste the code Greenhouse emailed you.     Open job ↗  │ │
│ └──────────────────────────────────────────────────────────┘ │
│                                                              │
│ 23 found    19 filled    14 submitted    31 skipped   (quiet)│
│                                                              │
│ [ Search company or role…      ] (All)(Needs you)(Sent)(Open)│
│ ──────────────────────────────────────────────────────────── │
│ Company            Role               Pay         Status Date│
│ Lumen Ridge        QA Tester          USD 7–9/h   ● Sent 12/14│
│ Tidewell Analytics Data Annotator     PHP 35k/mo  ● Sent 12/13│
│ …                                                            │
│                                                              │
│ ▸ Skipped jobs (31) · 6 scams                                │
│                                                              │
│ Built from tracker.md, learn.md and profile.md · 15 Dec 10:40│
└──────────────────────────────────────────────────────────────┘

Row click → side panel (right, 440 px; full screen on phones):
┌──────────────────────────────┐
│ Lumen Ridge              [×] │
│ QA Tester · ● Submitted      │
│ USD 7–9/h · Workable · 14 Dec│
│ Open the job post ↗          │
│ ── Answers ─────────────────  │
│ Expected pay                 │
│ USD 7 per hour               │
│ ── Cover letter ────────────  │
│ ── Skills to learn ─────────  │
│ ── Notes ───────────────────  │
└──────────────────────────────┘
```

### Resume (`resume.html`, `resume-photo.html`)

```
┌────────────────────────────────────┐   A4 or Letter, one page
│ Mika Santos                  20 pt │   one column, real text
│ QA Tester · Manual and API testing │   standard section names
│ email · phone · city · links       │
│                                    │
│ SUMMARY ────────────────────────── │   accent only on headings
│ 2–3 sentences                      │
│ EXPERIENCE ─────────────────────── │
│ QA Intern, Kestrel Works   Jun–Aug │
│ • result with a number             │
│ PROJECTS ───────────────────────── │
│ SKILLS ─────────────────────────── │
│ EDUCATION · CERTIFICATIONS · LANGS │
└────────────────────────────────────┘
Photo variant: a 30 mm square photo (6 px radius) to the left of the name block.
```

### Portfolio (`portfolio.html`)

```
┌──────────────────────────────────────────────┐
│ Mika Santos                            40    │
│ QA Tester · Manual and API testing     20    │
│                                              │
│ Contact cleaner ↗           Job tracker ↗    │  2 columns ≥ 720 px,
│ One sentence.               One sentence.    │  1 column below,
│ 81 tests · 10k rows in 4 s  …                │  1 project = 1 column
│ Python, TypeScript                           │
│                                              │
│ email · GitHub · LinkedIn                    │
└──────────────────────────────────────────────┘
```

### Demo site (GitHub Pages)

```
job-hunter                                     [Install] ← the one primary action
Find real jobs, skip the scams, apply without applying twice.   40/600

How it works:  1 Learn your profile   2 Hunt and check   3 Fill, then wait for your yes

┌ live demo dashboard (fictional data), in a frame, 720 px tall ┐
└───────────────────────────────────────────────────────────────┘
Resume sample ↗   Portfolio sample ↗
Safety rules in plain words (6 short lines)
Install (two ways) · MIT · GitHub
```

### Chat output (SKILL.md, section 7)

Short labelled lines: **Label:** value. Bold labels only, no emoji, at most 12 lines, and any question goes alone at the end.

## 4. Alternatives I rejected

### Rejected 1: a Kanban board (Found → Filled → Submitted → Skipped columns)

It's the usual "job tracker" look, so I sketched it first.
- **Status changes belong to Claude, not the user.** Drag-and-drop says "move these yourself", which is the wrong message.
- **It breaks at real sizes.** With 1,000 applications, the Submitted column becomes a very long scroll. Four columns don't fit a 375 px phone without sideways scrolling.
- **It hides the one urgent thing.** A "waiting on you" card sits in the middle of a column instead of at the top of the page.

A list sorted by date, with a "Needs you" strip above it, answers the page's question directly.

### Rejected 2: big coloured KPI cards and charts

The common "analytics dashboard" style: four large coloured number cards and a weekly bar chart.
- **The colours mean nothing.** Four bright cards compete with the "Needs you" strip, the only thing that is urgent.
- **The charts tell the user nothing new.** A chart of 3 applications a day adds no information that a sentence ("14 sent so far") doesn't already give.
- **It breaks principles 3, 4 and 5.**

The pipeline became four quiet numbers in one line, in the text colour.

### Also considered: a green accent

Green is popular for "career" products, but it would collide with the Submitted status (green), so an action could be mistaken for a status. That's why the accent is blue.

## 5. Accessibility decisions

- The applications list is a real `<table>` with a caption and column headers, so screen readers announce "Company, Lumen Ridge". The company cell is a `<button>` that opens the panel, so the keyboard works without extra code.
- The side panel is a `role="dialog"` with `aria-modal`, a labelled title and a close button. Focus moves into it, Tab stays inside it, Esc closes it, and focus returns to the row that opened it.
- Filter chips are `<button aria-pressed>`. Search results are announced through a polite live region ("12 applications shown").
- "Skipped jobs" is a native `<details>`: it's keyboard- and screen-reader-friendly for free.
- Focus is a 2 px accent outline with a 2 px offset, on every interactive element.
- All job text is inserted with `textContent`, never `innerHTML`, so a `<script>` in a job post is shown as text.

## 6. Design QA

See `docs/design-qa.md` for the results of the checklist: 375 / 768 / 1280 px in light and dark mode, axe-core, keyboard walkthrough, empty / 1-item / 1,000-item states, long names, and console errors.
