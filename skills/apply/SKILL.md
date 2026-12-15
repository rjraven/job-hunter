---
name: apply
description: Tailor and fill the application for a job in your browser, then stop before Submit.
argument-hint: "[tracker # or job URL]"
disable-model-invocation: true
---

Use the job-hunter skill in **Apply** mode (its SKILL.md, section 6, Mode 3).

The job: $ARGUMENTS

If no job is given, use the newest `FOUND` row in `tracker.md`. Run the duplicate check first. Follow every hard rule in the job-hunter skill. Never press Submit without the user's yes for this application.
