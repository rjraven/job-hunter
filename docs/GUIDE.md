# How to use job-hunter

A simple guide, from install to your first applications. You give your context once. Claude does the reading, searching, writing, filling and tracking. You only step in to sign in to job sites, and for the few steps a site lets only a human do.

## 1. Install (once)

**In Claude Code or Cowork**, type these two lines:

```
/plugin marketplace add rjraven/job-hunter
/plugin install job-hunter@rjraven
```

**In the Claude app**, download [`job-hunter.skill`](https://rjraven.github.io/job-hunter/downloads/job-hunter.skill), then go to **Customize → Skills** and upload it.

To search job sites and fill forms, Claude also needs [Claude in Chrome](https://claude.com/chrome).

## 2. Give your context (once)

Make a folder for your job search, open it with Claude, and say:

> Set me up for my job search.

Then send everything in one go:

- your resume (attach the file or paste the text)
- the folders of your projects, and your GitHub, LinkedIn or portfolio links
- a few lines about what you want, for example: *"QA or data jobs, remote only, at least PHP 30,000 a month, no phone calls, no night shifts"*

Claude reads all of it and writes your `profile.md`. Then it asks only about what's still missing, **one short question at a time**, with its best guess ready, so most answers are just "ok".

One question worth answering: **consent checkboxes**. Say *"please select all consent every time"* if you want every consent box ticked for you. Otherwise Claude ticks only the required ones, or asks you.

## 3. Find jobs

> Find me a job.
>
> Find me 10 remote QA jobs.

Claude searches job boards, then skips:
- scams: fees, chat-app-only contact, unrealistic pay
- bad fits: onsite, too many years required, pay too low
- jobs you already applied to, even when an agency reposts them under another name

It shows you a numbered list with the pay, a fit score and any red flags.

## 4. Apply: one job or a batch

> Apply to 1, 3 and 4.
>
> Apply and submit all.

For each job, Claude:
1. writes a cover letter and answers matched to what that company needs,
2. fills the form in its own browser tab and reads every field back,
3. saves the answers in `applications/<company>-<role>/`,
4. writes a **skills to learn** note and an **interview prep sheet** for that job.

**"Apply"** fills the forms, then shows one summary of the whole batch, and you say yes once to send them all.

**"Apply and submit"** sends each one as soon as it's filled. Claude still stops on any job where something new came up: a question your profile can't answer, a fee, an ID upload, or a consent box outside your setting.

## 5. Your turn: the open tabs

Some steps only a human can do. When Claude meets one, it leaves that job's tab **open** on the exact page, marks it "Needs you" in the tracker, and moves on to the next job.

| You'll be asked to | Why |
|---|---|
| Sign in to a job site | Claude never types passwords |
| Tick "I'm not a robot" | Claude never solves CAPTCHAs |
| Paste a code from your email or phone | One-time codes are yours |
| Record a video introduction | It has to be you |
| Take a skills test | It has to be you |

At the end, Claude lists the open tabs and what to do in each. Do the step, say **"done"**, and Claude checks the page and finishes that application.

## 6. See where you stand

> How is my job search going?

Claude shows a short recap and opens your dashboard (`dashboard.html`):
- **Needs you**, at the top: what to do, and in which tab
- every application with its status
- click a company to see its answers, cover letter, skills to learn and interview prep
- **Skipped jobs**, with the reason for each and the scams it caught

You can open the dashboard any time with `open-dashboard.bat`: drag your job-search folder onto it.

## 7. Before an interview

Open `applications/<company>-<role>/interview-prep.md`. It has:
- what the company needs most
- your matching facts
- likely questions with short true answers
- a 3-sentence story
- questions to ask them
- the pay and start date you gave

## 8. Resume and portfolio

> Make my resume.

You get a one-page, ATS-friendly `resume.pdf` and a `portfolio.html`, built only from your real experience and projects.

## Your files

Everything stays in your own folder, as plain files you can read and edit:

| File | What it is |
|---|---|
| `profile.md` | Everything about you and what you want |
| `tracker.md` | Every application and every skipped job |
| `learn.md` | Skills to learn, per application |
| `applications/<company>-<role>/` | Cover letter, answers, interview prep sheet |
| `dashboard.html` | The visual tracker |

You start fresh. These files are made in your folder the first time you use job-hunter, starting with onboarding. The `demo/` folder in this repo belongs to Kai Navarro, a fictional person; it is only a showcase, and job-hunter never reads it.

## What Claude never does

- Submit without your yes. One yes can cover a batch when it names every job.
- Type passwords, codes, ID numbers or bank details.
- Solve CAPTCHAs.
- Invent experience, numbers, certificates or language skills.
- Apply to the same job twice.
- Apply to a job that asks you to pay.
