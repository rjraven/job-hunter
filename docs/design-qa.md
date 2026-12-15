# Design QA results

Run on 2026-12-15 with Playwright and Google Chrome, on the fictional demo data. The checklist comes from [`design/DESIGN.md`](../design/DESIGN.md).

## Screens × widths × modes

4 pages (demo site, dashboard, resume, portfolio) × 3 widths (375, 768, 1280 px) × light and dark = **24 runs**.

| Check | Result |
|---|---|
| axe-core 4.14.1: serious or critical issues | 0 in 24 runs |
| axe-core: any other issues | 0 in 24 runs |
| Console errors | 0 in 24 runs |
| Page wider than the screen (sideways scrolling) | 0 px in 24 runs |
| Every screenshot looked at by a person | yes |

![The dashboard at 375, 768 and 1280 px, light and dark](images/design-qa-dashboard.png)

## States

| State | How it's tested | Result |
|---|---|---|
| Empty (no tracker yet) | `test_empty_state` | One sentence and what to do next. The controls are really off screen |
| One application, very long names | `test_one_item_and_long_names` at 375, 768 and 1280 px | No sideways scrolling; the side panel wraps long text |
| 1,000 applications | `test_1000_rows` | First render 116 ms, search 108 ms, file 401 KB |
| HTML and `<script>` in every field | `test_job_text_is_never_run` | Shown as text, never run; `javascript:` links dropped |
| Reduced motion | `test_reduced_motion` | All durations become 0 ms |

## Keyboard-only walkthrough (`test_keyboard_only`)

1. Tab reaches the search box, then each filter chip, then each company in the list.
2. Enter on a company opens the side panel, and focus moves to its Close button.
3. Tab and Shift+Tab stay inside the panel.
4. Esc closes it, and focus goes back to the row that opened it.
5. Every focused element shows a 2 px accent outline.

## Issues found and fixed during QA

| Found by | Issue | Fix |
|---|---|---|
| Browser test | Search box and chips visible on the empty dashboard, although `hidden` was set | `[hidden] { display: none !important; }` in the shared tokens |
| axe-core | "Open job" links: the accessible name didn't contain the visible text | Visible text plus visually-hidden extra words |
| axe-core | Faint text on the selected chip: 4.39:1 | Muted text on pressed chips (rule added to DESIGN.md) |
| axe-core | Demo site: links told apart by colour only; a scroll box with no keyboard access | Underlined in-text links; `tabindex="0"` on the code box |
| Screenshot review | Phone: action links between a job's title and its instruction | Instruction first, links last |
| Screenshot review | Phone: one number or chip alone on a line | Grid layouts |
| Measurement | Status labels 1.5 px lower than the other cells | `vertical-align: top` on the inline-flex label |
| Screenshot review | Letter resume jumped straight to the compact layout and left a quarter page empty | Three density levels; the first that fits on one page is used |
| Screenshot review | Cover-letter line breaks lost in the side panel | `white-space: pre-line` |
