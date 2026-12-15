# Skills to learn

<!-- FICTIONAL DEMO DATA. One section per application. -->

## #1 · Lumen Ridge · QA Tester (Manual + API)
- Job: https://jobs.example.com/lumen-ridge/qa-4471
- Date: 2026-12-01

### Tools to learn
- Nothing new: the post asks for Postman and Jira, and you use both.

### Likely interview questions
1. Walk us through the last bug you found that a developer couldn't reproduce.
2. How do you test an API endpoint that has no documentation yet?
3. Our release is Friday and you find a bug on Thursday night. What do you do?
4. How do you decide which test cases to run when there's no time for all of them?
5. What makes a bug report good?

### My 3-sentence story
At Example Clinic Software, bugs in the booking calendar kept coming back after fixes. I added a 40-test Playwright smoke suite that runs on every pull request. In three months, the same calendar bug never reached a release again.

### Company facts
- They ship every Friday, and their release notes are written for nurses, not engineers (from the post).
- Their product schedules appointments for small clinics.

## #2 · Tidewell Analytics · Data Annotator (English)
- Job: https://careers.example.com/tidewell/data-annotator
- Date: 2026-12-02

### Tools to learn
- Label Studio: an open-source labelling tool many annotation teams use. Start: label 20 sample texts in its online demo (about 1 hour).

### Likely interview questions
1. How do you stay consistent when the guidelines don't cover a case?
2. How fast can you label without losing accuracy?
3. Tell us about a time you found a mistake in someone else's data.

### My 3-sentence story
My bug-report template turned vague reports into clear ones. I wrote down what every report must contain and checked new reports against it. Reopened bugs fell from 1 in 4 to 1 in 10.

### Company facts
- They label retail and logistics data for machine-learning teams (from the post).

## #3 · Glasswing Logistics · Test Automation Engineer
- Job: https://jobs.example.com/glasswing/test-automation
- Date: 2026-12-03

### Tools to learn
- GitHub Actions: runs tests on every push. Start: add a workflow that runs pytest on a small repo (about 1 hour).

### Likely interview questions
1. How do you keep a Playwright suite from becoming flaky?
2. Which tests would you automate first for a delivery-tracking app?
3. How do you explain a failing test to a non-technical teammate?

### My 3-sentence story
Our smoke tests failed randomly about once a week. I replaced fixed waits with Playwright's auto-waiting checks and gave each test its own test data. Random failures stopped in the next month.

### Company facts
- They track 20,000 deliveries a day across Southeast Asia (from the post).

## #5 · Marigold Health Systems · QA Analyst
- Job: https://jobs.example.com/marigold/qa-analyst
- Date: 2026-12-05

### Tools to learn
- TestRail reports: build a weekly test-run report. Start: the "Reports" tab in a free trial (about 1 hour).

### Likely interview questions
1. How do you test a feature that handles patient data?
2. What do you check before you sign off a release?

### My 3-sentence story
Clinic staff reported double bookings only on Mondays. I compared the logs and found the bug only happened when two people booked in the same minute. I wrote a test for it, and the fix shipped that week.

### Company facts
- Check their website before the interview: the post gave few details.

## #7 · Orchard Data Co. · Data Quality Analyst
- Job: https://jobs.example.com/orchard/data-quality
- Date: 2026-12-08

### Tools to learn
- dbt tests: checks that run on database tables. Start: the dbt "jaffle shop" tutorial (about 2 hours).
- Looker Studio: dashboards from Google Sheets. Start: build one chart from a sheet you already have.

### Likely interview questions
1. How would you find duplicate customers in a table with no clean IDs?
2. What SQL would you write to count rows with missing values per column?

### My 3-sentence story
A 10,000-row customer list had the same people typed in different ways. I built a cleaner with 81 shared test cases that merges real duplicates and flags unclear ones. It cleans the list in about 4 seconds.

### Company facts
- They expect a skills test after the first screen (from their email).

## #13 · Kestrel Works · Software Tester
- Job: https://jobs.example.com/kestrel/software-tester
- Date: 2026-12-14

### Tools to learn
- Nothing new for this post.

### Likely interview questions
1. How do you test a money transfer feature?
2. What would you do if a developer says your bug "works on my machine"?
