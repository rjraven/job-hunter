# Onboarding

Goal: a complete and true `profile.md`, built from `templates/profile.template.md`, with as few questions as possible.

## 1. Read before you ask

Ask once: "Do you have a resume, LinkedIn text, GitHub or portfolio link I can read? You can paste, attach or link them."

Read everything the user gives you. Take from it:

| Source | What to take | What NOT to take |
|---|---|---|
| Resume (PDF, Word, text) | Jobs with dates, duties, results with numbers, education, certificates, skills | Skill levels the resume doesn't show. Mark them "ask" |
| LinkedIn text (pasted or the user's own profile page) | Headline, about, experience, education, languages | Endorsements as proof of skill |
| GitHub | Real projects: name, one-line purpose, link, language, any numbers in the README (tests, users, speed) | Forks with no own commits. Don't count stars as a result unless the user wants that |
| Portfolio site | Projects with links and numbers | Marketing words ("world-class") |

Rules:
- Copy numbers exactly as the source says them. Never round up or "improve" them.
- If two sources disagree (different dates), ask which one is right.
- If something is unclear, leave it out and ask. Never guess.

## 2. Ask what's missing, 1–3 questions at a time

Shortest and most important first. Use the onboarding question format from SKILL.md (section 7). Typical order:

1. Country, city and time zone. (This also picks the regional boards.)
2. Work authorization: where can they legally work? Do they need a visa? Can they work as a contractor for foreign companies?
3. Target roles and 2–4 job categories to rotate.
4. Remote only, hybrid, or onsite within how many km?
5. Full-time, part-time, contract? Earliest start date and notice period.
6. Minimum pay per currency, and the amount to ask for. Explain the default rule: "When a post shows a range above your minimum, I'll ask for the bottom of the range."
7. Hard filters. Ask directly: phone or voice work? Night shifts? Long talking videos? Commission-only? Anything else they never want?
8. Skills: for each main skill, honest years and level (beginner, intermediate, advanced).
9. Languages with a CEFR level (A1–C2, or native). Explain CEFR in one line if needed: "A2 = basic, B2 = can work in it, C1 = fluent, C2 = near-native."
10. Equipment and internet: computer, OS, headset, webcam, internet speed (from a speed test), backup power or internet.
11. Availability: hours per week, shifts, time zones they can overlap with.
12. Permissions: "May I use Sign in with Google on job sites?" and "May I tick privacy-policy and consent checkboxes for you?"
13. Tone rules: anything they want in or out of every letter.

## 3. Saved answers

While you learn the profile, write short saved answers in the "Saved answers" section for the common form questions: salary, notice period, "why do you want to work here" (a pattern, since the company part changes), equipment and internet, availability, and "years of experience with X". Follow `templates/common-answers.md`.

## 4. Finish

1. Show a 6–10 line summary of the profile.
2. Ask: "Anything wrong or missing?"
3. Save `profile.md` and run `python scripts/tracker.py init`.
4. Offer the next step: "Want me to start hunting, or build your resume first?"

## 5. Keep it true later

Whenever the user tells you a new fact (a new skill, a new certificate, a changed minimum), update `profile.md` right away and tell them in one line what you changed.
