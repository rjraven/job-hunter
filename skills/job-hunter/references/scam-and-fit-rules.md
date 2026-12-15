# Scam and fit rules

What `scam_check.py`, `fit_score.py` and `triage.py` check, so you can explain a result to the user or spot a wrong one. The scripts are a first pass. Always read the post yourself as well.

## Scam check (`scam_check.py`)

Each flag quotes the text that matched. A match right after a negation ("we **never** charge a fee") is ignored.

| Code | Severity | What it looks for |
|---|---|---|
| `fee` | HIGH | Registration, training, processing or starter-kit fees; "pay a deposit"; buying equipment from the employer; "a fee of $50" |
| `sensitive-data` | HIGH | Asks you to send bank details, card numbers, ID or passport copies, passwords or one-time codes. Not flagged when the text says it happens after a written offer |
| `money-mule` | HIGH | Cashing cheques, receiving and reshipping packages, buying gift cards, salary paid in crypto |
| `chat-app` | MEDIUM (INFO if the post has a company name and a link) | Contact moves to Telegram, WhatsApp, Signal, Viber, WeChat, `t.me/…`, `wa.me/…` |
| `dm-me` | MEDIUM | "DM me", "PM me", "message me", "comment 'interested'" |
| `too-good` | MEDIUM | "No interview", "hired immediately", "guaranteed income", "no skills needed" |
| `free-email` | MEDIUM | A recruiter address at Gmail, Yahoo, Outlook and similar |
| `social-post` | MEDIUM | The source is a Facebook group, Telegram, WhatsApp or TikTok |
| `no-company` | MEDIUM (INFO if there is a link and no chat contact) | No company name |
| `unrealistic-pay` | MEDIUM | Entry-level work ("no experience", "data entry", "typing") with hourly pay above a per-currency limit (for example USD 40, PHP 1,500), or "earn $X a day" above 8 times that limit |
| `piece-rate` | MEDIUM if `profile.md` needs a salary, else INFO | Paid per task, per approved item, commission-only, with no base pay mentioned |
| `script-code` | INFO | `<script>`, `javascript:` or `onerror=` in the post. The post is only ever shown as text |

**Verdict:** SCAM if there is at least one HIGH flag, or two or more MEDIUM flags. WARN if there is one MEDIUM flag. Otherwise OK.

## Fit score (`fit_score.py`)

### Hard filters (any fail means SKIP)

| Code | Fails when |
|---|---|
| `onsite` | The user wants remote only and the post says onsite, in-office, hybrid, "report to our office", "must live in <city> area", "not a remote role". This wins even if the title says "Remote" |
| `location` | A "remote" job only for people in a country the user is not in ("US only", "must be based in the United States", "eligible to work in the UK"). Location and Work authorization in `profile.md` decide where the user can work. EU, APAC and LATAM count as a match for their member countries |
| `phone` | Profile says "No phone or voice work: yes" and the post has inbound or outbound calls, a voice account, call centre work or cold calling. "Non-voice" is fine |
| `night-shift` | Profile says "No night shifts: yes" and the post has night shift, graveyard or rotating shifts |
| `video` | Profile says "No long talking videos: yes" and the post asks for a video introduction, a video resume, or a video of 2 minutes or more. A short video answer is not a fail: it is a hand-back step |
| `piece-rate` | Profile needs a salary and the post pays per task with no base |
| `pay` | The top of the posted pay is below the user's minimum in that currency (periods are converted at 8 hours a day, 40 a week, 160 a month, 1,920 a year) |
| `years` | The smallest "N+ years of experience" in the post is above "Max years required" (or, if that is empty, above total years + 1) |
| `blocked-word` | Any word from "Blocked words" in `profile.md` |
| `language` | The post is written in a language the user has below B2, or it asks for fluent or native skill in such a language |

### Score (0–100)

| Part | Points |
|---|---|
| Title matches a target role | 15 (8 if half the words match) |
| Skills: share of the tools the post asks for that the user has | up to 40 (20 if the post names no known tools) |
| Years: requirement met | 15 (12 if no requirement, 7 if within the +1 tolerance) |
| Pay: bottom of range at or above the Ask amount / the minimum / only the top reaches it / unknown | 20 / 16 / 10 / 8 |
| Remote and schedule match | 10 (5 if unclear) |

`tools_to_learn` lists the tools in the post that the Skills table doesn't have (including the "Also called" names). The tool list lives in `scripts/vocab.py`.

## Triage (`triage.py`)

1. SCAM if the scam check says SCAM.
2. Else SKIP if any hard filter fails.
3. Else SKIP if the score is below "Minimum fit score" in `profile.md` (default 50).
4. Else APPLY.

A batch is ranked: APPLY first, then the newest post, then the highest score, then company legitimacy (a company name, a real link, a link that isn't a chat app or a form host).

## Known limits

- Pay in a currency that isn't in the profile's Salary table can't be compared. The result says so: ask the user for a minimum in that currency.
- A bare currency code before a version number ("PHP 8") can be read as pay. It has no period, so it is never compared.
- Language detection covers English, Spanish, German, French, Portuguese, Italian, Dutch, Indonesian and Filipino, and needs at least 20 words.
- The rules read words, not meaning. A careful human read of the full post is still required.
