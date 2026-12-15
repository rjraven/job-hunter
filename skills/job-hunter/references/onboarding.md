# Onboarding

Goal: a complete and true `profile.md`, built from `templates/profile.template.md`, with as little of the user's time as possible. The user gives context once; you do the reading and the deciding.

## 1. Read before you ask

Ask once, for everything: "Send me whatever you have: your resume, the folders of your projects, links (LinkedIn, GitHub, portfolio), and a few lines about what you want. I'll read it all and only ask about what's missing."

Read everything the user gives you. Take from it:

| Source | What to take | What NOT to take |
|---|---|---|
| Resume (PDF, Word, text) | Jobs with dates, duties, results with numbers, education, certificates, skills | Skill levels the resume doesn't show. Mark them "ask" |
| LinkedIn text (pasted or the user's own profile page) | Headline, about, experience, education, languages | Endorsements as proof of skill |
| GitHub | Real projects: name, one-line purpose, link, language, any numbers in the README (tests, users, speed) | Forks with no own commits. Don't count stars as a result unless the user wants that |
| Portfolio site | Projects with links and numbers | Marketing words ("world-class") |
| A project folder | The project's name and purpose (README), the language and tools (code, `package.json`, `requirements.txt`), real numbers the project proves itself (test counts from the test files, results written in the README, a live link) | Guesses about users or impact that the folder doesn't show |
| The user's own notes | Preferences in their words: roles, remote or onsite, pay, never-do items | Anything you would have to interpret loosely: ask instead |

Rules:
- Copy numbers exactly as the source says them. Never round up or "improve" them.
- If two sources disagree (different dates), ask which one is right.
- If something is unclear, leave it out and ask. Never guess.

## 2. Ask only what's missing, ONE question per message

Never send a list of questions or a form. One short question, wait for the answer, save it to `profile.md`, then the next one. Skip every question the user's documents and notes already answered. Put your best guess in the question, so the user can just say "ok". Show progress ("2 of about 5 left").

The full list, in order (most users need only a few of these):

1. **Resume.** "Do you have a resume I can read? Attach it or paste the text." (If not: "No problem, I'll ask a few questions instead.")
2. **LinkedIn.** "Do you have a LinkedIn profile? Paste the text of your About and Experience sections, or skip."
3. **GitHub or portfolio.** "Any GitHub or portfolio link with your projects?"
4. **Skills check**, one skill per message, only where the documents don't show it: "About how many years of Postman, and would you say beginner, intermediate or advanced?"
5. **Target roles.** "Which job titles should I look for?" (Suggest 3–5 from the resume.)
6. **Country, city and time zone.** (This also picks the regional job boards.)
7. **Work authorization.** "Where can you legally work? Can you work as a contractor for foreign companies?"
8. **Remote, hybrid or onsite.** If hybrid or onsite: "How far can you travel?"
9. **Work type.** "Full-time, part-time, contract, or any?"
10. **Start date / notice period.**
11. **Minimum pay**, one currency per question: "What's the lowest monthly pay you'd accept in PHP?" Then the amount to ask for. Explain the default rule once: "When a post shows a range above your minimum, I'll ask for the bottom of the range."
12. **Hard filters**, one per message, each as a yes/no: phone or voice work? night shifts? long talking videos? pay per task with no base? any words that mean "never" (for example "commission only")?
13. **Languages**, with a level. Explain once: "A2 = basic, B2 = can work in it, C1 = fluent, C2 = near-native."
14. **Equipment and internet**: computer, headset, webcam, internet speed, backup.
15. **Consent checkboxes.** "Application forms often have consent boxes (privacy policy, talent pool, marketing emails). Should I: ask you each time, tick only the required ones, or tick all of them every time?" Save `ask`, `required only` or `all`.
16. **Google sign-in.** "May I use 'Sign in with Google' on job sites? I'll still check with you the first time on each site."
17. **Tone.** "Anything you always want in or out of your cover letters?" (Optional.)

## 3. Saved answers

While you learn the profile, write short saved answers in the "Saved answers" section for the common form questions: salary, notice period, "why do you want to work here" (a pattern, since the company part changes), equipment and internet, availability, and "years of experience with X". Follow `templates/common-answers.md`.

## 4. Finish

1. Show a 6–10 line summary of the profile.
2. Ask: "Anything wrong or missing?"
3. Save `profile.md` and run `python scripts/tracker.py init`.
4. Offer the next step: "Want me to start hunting, or build your resume first?"

## 5. Keep it true later

Whenever the user tells you a new fact (a new skill, a new certificate, a changed minimum), update `profile.md` right away and tell them in one line what you changed.
