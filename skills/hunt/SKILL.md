---
name: hunt
description: Find the next best job that fits your profile, checked for scams and duplicates.
argument-hint: "[role or category]"
disable-model-invocation: true
---

Use the job-hunter skill in **Hunt** mode (its SKILL.md, section 6, Mode 2).

What the user asked for: $ARGUMENTS

If the request above is empty, rotate to the next category in `profile.md`. If there is no `profile.md`, run Onboarding first. Follow every hard rule in the job-hunter skill. Show one next-job card, then wait.
