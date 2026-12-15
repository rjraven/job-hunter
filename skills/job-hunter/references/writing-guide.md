# Writing guide

How to write cover letters and form answers that sound like a real person who read the post.

## Tone

- Warm, human, slightly informal. Short sentences. No buzzwords ("synergy", "passionate self-starter", "dynamic").
- Match the company's own voice. A playful startup post gets a lighter letter. A bank or a hospital gets a plainer one.
- Follow the tone rules in `profile.md` first.
- Write in the language of the post if the user's level in it is B2 or higher. Otherwise write in English and don't pretend fluency.

## Every application must have

1. **One specific detail about the company.** Something from their site, product or post that a copy-paste letter wouldn't have. ("Your changelog ships every Friday, and the release notes are written for users, not engineers.")
2. **A clear match to 2–3 duties in the post**, each backed by a true fact from `profile.md` (a project, a number, a tool used for real).
3. **Only the tools the job asks for.** Don't list every tool the user knows.
4. **No invented facts.** If the post asks for something the user doesn't have, either leave it out or say it honestly with a plan ("I haven't used Cypress at work yet. I've started its tutorial this week.").

## Cover letter

Use `templates/cover-letter.md` as the structure. Aim for 120–200 words unless the post asks for more. Save it to `applications/<company>-<role>/cover-letter.md`.

## Form answers

- Answer the question that was asked, in 1–4 sentences.
- Use the saved answers in `profile.md` as the base and adjust them to this job.
- Salary: follow the salary rules in `profile.md`. Default: if the post shows a range and its bottom is at or above the user's minimum, ask for the bottom of the range. If there is no range, use the profile's ask amount for that currency.
- "Years of experience with X": use the honest number in the skills table. Never round up.
- Free-text boxes with a word or character limit: count, and stay under it.
- Save every answer in `applications/<company>-<role>/answers.json` as `{"question": "answer"}` pairs, in the order of the form.

## Before you move on

Read the letter and every answer once more:
- no placeholders (`[`, `]`, "your name", "company name", "Lorem")
- the right company name everywhere (a common copy-paste mistake)
- no tool, number or certificate that isn't in `profile.md`
