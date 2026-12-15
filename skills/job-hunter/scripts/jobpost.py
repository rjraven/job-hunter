"""Read job posts and pull out the facts the checks need: pay, language, years.

A post file is plain text. Optional header lines come first, then a blank line,
then the full post:

    Title: QA Tester
    Company: Example Co
    Location: Remote
    Pay: USD 7-9 / hour
    URL: https://jobs.example.com/123
    Source: Workable
    Posted: 2026-12-14

    Full post text...

A batch file is JSON: a list of objects with the same keys in lower case, and
the post text in "text" (or HTML in "description_html").
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

from common import fold, read_text, to_number

HEADER_KEYS = ("title", "company", "location", "pay", "url", "source", "posted", "id")


@dataclass
class JobPost:
    text: str
    title: str = ""
    company: str = ""
    location: str = ""
    pay: str = ""
    url: str = ""
    source: str = ""
    posted: str = ""
    id: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def full_text(self) -> str:
        """Title, location and pay lines plus the body: everything the checks read."""
        head = "\n".join(v for v in (self.title, self.location, self.pay) if v)
        return (head + "\n\n" + self.text).strip()


class _TextOnly(HTMLParser):
    """HTML to text. Tags are dropped; nothing is ever run."""
    BLOCK = {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "tr", "section"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCK:
            self.parts.append("\n")
        if tag == "li":
            self.parts.append("- ")

    def handle_endtag(self, tag):
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def html_to_text(markup: str) -> str:
    p = _TextOnly()
    p.feed(markup)
    p.close()
    text = "".join(p.parts)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def parse_post_text(raw: str) -> JobPost:
    lines = raw.replace("\r\n", "\n").split("\n")
    header: dict[str, str] = {}
    i = 0
    while i < len(lines):
        m = re.match(r"^\s*([A-Za-z]+)\s*:\s*(.*)$", lines[i])
        if m and m.group(1).lower() in HEADER_KEYS and len(header) < 12:
            header[m.group(1).lower()] = m.group(2).strip()
            i += 1
            continue
        break
    if header and i < len(lines) and lines[i].strip() == "":
        body = "\n".join(lines[i + 1:])
    elif header:
        body = "\n".join(lines[i:])
    else:
        body = raw
    return JobPost(text=body.strip(), **{k: header.get(k, "") for k in HEADER_KEYS})


def post_from_dict(d: dict) -> JobPost:
    text = d.get("text") or ""
    if not text and d.get("description_html"):
        text = html_to_text(d["description_html"])
    known = {k: str(d.get(k, "") or "") for k in HEADER_KEYS}
    extra = {k: v for k, v in d.items() if k not in HEADER_KEYS and k not in ("text", "description_html")}
    return JobPost(text=str(text), extra=extra, **known)


def load_post(path: str | Path) -> JobPost:
    return parse_post_text(read_text(path))


def load_batch(path: str | Path) -> list[JobPost]:
    data = json.loads(read_text(path))
    if isinstance(data, dict):
        data = data.get("posts") or data.get("jobs") or []
    return [post_from_dict(d) for d in data]


# ---------------------------------------------------------------- negation

NEGATION = re.compile(
    r"\b(no|never|not|don'?t|do not|won'?t|will not|without|zero|free of|nor|isn'?t|aren'?t)\b[^.!?\n]{0,40}$",
    re.I)


def negated(text: str, start: int) -> bool:
    """True if the words just before `start` negate the match ("we never charge a fee")."""
    window = text[max(0, start - 60):start]
    window = re.split(r"[.!?\n;]", window)[-1]
    return bool(NEGATION.search(window))


def find_all(patterns, text: str, skip_negated: bool = True) -> list[re.Match]:
    hits = []
    for pat in patterns:
        for m in re.finditer(pat, text, re.I):
            if skip_negated and negated(text, m.start()):
                continue
            hits.append(m)
    hits.sort(key=lambda m: m.start())
    return hits


def snippet(text: str, m: re.Match, pad: int = 35) -> str:
    """The matched words with a little context, on one line."""
    start = max(0, m.start() - pad)
    end = min(len(text), m.end() + pad)
    s = text[start:end]
    if start > 0:
        s = s.split(" ", 1)[-1] if " " in s else s
    if end < len(text):
        s = s.rsplit(" ", 1)[0] if " " in s else s
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- pay

CURRENCY_TOKENS = [
    (r"US\$|USD", "USD"), (r"A\$|AU\$|AUD", "AUD"), (r"C\$|CA\$|CAD", "CAD"), (r"NZ\$|NZD", "NZD"),
    (r"S\$|SGD", "SGD"), (r"HK\$|HKD", "HKD"), (r"₱|PHP|Php", "PHP"), (r"€|EUR", "EUR"), (r"£|GBP", "GBP"),
    (r"₹|INR|Rs\.?", "INR"), (r"RM|MYR", "MYR"), (r"Rp|IDR", "IDR"), (r"AED", "AED"), (r"JPY|¥", "JPY"),
    (r"ZAR", "ZAR"), (r"BRL|R\$", "BRL"), (r"MXN", "MXN"), (r"\$", "USD"), (r"\bP(?=\s?\d{2})", "PHP"),
]
_CUR = "|".join(f"(?:{p})" for p, _ in CURRENCY_TOKENS)
_NUM = r"\d{1,3}(?:[,.\s]\d{3})+(?:[.,]\d{1,2})?(?!\d)|\d+(?:[.,]\d{1,2})?(?!\d)"
PAY_RE = re.compile(
    rf"(?P<cur>{_CUR})\s?(?P<lo>{_NUM})\s?(?P<k1>[kK])?"
    rf"(?:\s?(?:-|–|—|to)\s?(?:{_CUR})?\s?(?P<hi>{_NUM})\s?(?P<k2>[kK])?)?"
    rf"(?:\s?(?P<cur2>USD|EUR|GBP|PHP|AUD|CAD|INR))?"
    rf"(?P<tail>[^\n]{{0,30}})")
PAY_RE_AFTER = re.compile(  # "30,000 PHP per month"
    rf"(?P<lo>{_NUM})\s?(?P<k1>[kK])?(?:\s?(?:-|–|—|to)\s?(?P<hi>{_NUM})\s?(?P<k2>[kK])?)?\s?"
    rf"(?P<cur>USD|EUR|GBP|PHP|AUD|CAD|INR|SGD|MYR|IDR)\b(?P<tail>[^\n]{{0,30}})")

PERIODS = [
    ("hour", r"(per|an|a|/)\s?(hour|hr|h)\b|hourly|\bp/?h\b"),
    ("day", r"(per|a|/)\s?day\b|daily"),
    ("week", r"(per|a|/)\s?(week|wk)\b|weekly"),
    ("month", r"(per|a|/)\s?(month|mo)\b|monthly|\bpm\b"),
    ("year", r"(per|a|/)\s?(year|yr|annum)\b|annual(ly)?|\bp\.?a\.?\b"),
    ("task", r"(per|for each|/)\s?(?:approved\s|completed\s|accepted\s)?"
             r"(task|item|review|rating|submission|record|survey|lead|sale|piece|word|minute of audio)\b"),
]

HOURS_PER = {"hour": 1, "day": 8, "week": 40, "month": 160, "year": 1920}


@dataclass
class Pay:
    currency: str
    low: float
    high: float
    period: str  # hour, day, week, month, year, task or ""
    raw: str

    def in_period(self, target: str) -> tuple[float, float] | None:
        if self.period == target:
            return self.low, self.high
        if self.period in HOURS_PER and target in HOURS_PER:
            # e.g. month -> hour: 25,000 per month * 1 / 160 = 156.25 per hour
            f = HOURS_PER[target] / HOURS_PER[self.period]
            return self.low * f, self.high * f
        return None


def _currency_code(token: str) -> str:
    if token == "P":  # "P25,000" is how many Philippine posts write pesos
        return "PHP"
    for pat, code in CURRENCY_TOKENS:
        if re.fullmatch(pat, token):
            return code
    return token.upper()


def _period(tail: str, k_suffix: bool) -> str:
    for name, pat in PERIODS:
        if re.match(rf"\s?(?:{pat})", tail, re.I) or re.search(rf"^[^\n]{{0,14}}(?:{pat})", tail, re.I):
            return name
    return "year" if k_suffix else ""


def amount(raw: str, thousands: bool = False) -> float | None:
    """'30,000' -> 30000, '2.800' -> 2800 (European), '7.50' -> 7.5, '1.234,56' -> 1234.56."""
    s = raw.replace(" ", "")
    if re.fullmatch(r"\d{1,3}([.,])\d{3}(\1\d{3})*", s):
        s = re.sub(r"[.,]", "", s)                 # only thousands separators
    elif "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
        s = s.replace("." if dec == "," else ",", "").replace(dec, ".")
    else:
        s = s.replace(",", ".")                    # "7,5" -> 7.5
    value = to_number(s)
    return value * 1000 if value is not None and thousands else value


def parse_pay(text: str) -> list[Pay]:
    found: list[Pay] = []
    seen_spans: list[tuple[int, int]] = []
    for regex in (PAY_RE, PAY_RE_AFTER):
        for m in regex.finditer(text):
            if any(a <= m.start() < b for a, b in seen_spans):
                continue
            k1, k2 = bool(m.group("k1")), bool(m.group("k2"))
            lo = amount(m.group("lo"), k1)
            hi = amount(m.group("hi"), k2 or k1) if m.group("hi") else lo
            if lo is None or hi is None or lo <= 0:
                continue
            cur = _currency_code(m.group("cur"))
            period = _period(m.group("tail") or "", k1 or k2)
            if hi < lo:
                lo, hi = hi, lo
            raw = re.sub(r"\s+", " ", m.group(0)).strip()
            found.append(Pay(cur, lo, hi, period, raw))
            seen_spans.append((m.start(), m.end()))
    return found


# ---------------------------------------------------------------- years

YEARS_RE = re.compile(
    r"(?P<a>\d{1,2})\s?(?:\+|plus)?\s?(?:(?:-|–|to)\s?(?P<b>\d{1,2})\s?\+?\s?)?"
    r"(?:years?|yrs?)\b(?P<tail>[^.\n]{0,60})", re.I)
WORD_NUMBERS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
                "seven": "7", "eight": "8", "nine": "9", "ten": "10"}


def required_years(text: str) -> tuple[int, str] | None:
    """Smallest 'N+ years' experience requirement in the post, with its text."""
    t = re.sub(r"\b(" + "|".join(WORD_NUMBERS) + r")\b",
               lambda m: WORD_NUMBERS[m.group(1).lower()], text, flags=re.I)
    best = None
    for m in YEARS_RE.finditer(t):
        context = t[max(0, m.start() - 40):m.end()]
        if not re.search(r"experience|exp\b|background|working|in (a|the) role|track record", context, re.I):
            continue
        if re.search(r"\b(old|age|aged|warranty|contract of|in business|founded|company)\b", context, re.I):
            continue
        a = int(m.group("a"))
        if a == 0 or a > 30:
            continue
        if best is None or a < best[0]:
            best = (a, re.sub(r"\s+", " ", t[m.start():m.end()]).strip())
    return best


# ---------------------------------------------------------------- language

STOPWORDS = {
    "en": "the and to of in for is you with we our will are be this on as your have from an or".split(),
    "es": "el la que y los las para con por una del se es su al como más experiencia trabajo".split(),
    "de": "der die und das ist mit für wir sie ein eine zu von auf den dem nicht ihre erfahrung".split(),
    "fr": "le les et des pour avec vous nous une est dans du sur au pas votre expérience travail".split(),
    "pt": "o que e do da em para com uma os não por você seu sua experiência trabalho".split(),
    "it": "il di e che per con una del della sono non le gli esperienza lavoro".split(),
    "nl": "de het een en van voor met je wij is op ervaring werk".split(),
    "id": "dan yang di untuk dengan ini kami anda pengalaman dari akan".split(),
    "tl": "ang mga sa ng na at ay ito para kami ikaw karanasan trabaho".split(),
}
LANGUAGE_NAMES = {"en": "English", "es": "Spanish", "de": "German", "fr": "French", "pt": "Portuguese",
                  "it": "Italian", "nl": "Dutch", "id": "Indonesian", "tl": "Filipino"}
LANGUAGE_ALIASES = {"tagalog": "tl", "filipino": "tl", "pilipino": "tl", "english": "en", "spanish": "es",
                    "espanol": "es", "german": "de", "deutsch": "de", "french": "fr", "francais": "fr",
                    "portuguese": "pt", "italian": "it", "dutch": "nl", "indonesian": "id", "bahasa": "id",
                    "japanese": "ja", "mandarin": "zh", "chinese": "zh", "korean": "ko", "arabic": "ar",
                    "hindi": "hi", "cebuano": "ceb", "bisaya": "ceb", "vietnamese": "vi", "thai": "th",
                    "russian": "ru", "polish": "pl", "turkish": "tr"}


def detect_language(text: str) -> tuple[str, float]:
    """Return (code, share of words) for the most likely language, or ('', 0)."""
    words = re.findall(r"[^\W\d_]+", fold(text))
    if len(words) < 20:
        return "", 0.0
    counts = {}
    folded = {k: {fold(w) for w in v} for k, v in STOPWORDS.items()}
    for code, stop in folded.items():
        counts[code] = sum(1 for w in words if w in stop)
    code = max(counts, key=counts.get)
    share = counts[code] / len(words)
    if counts[code] < 5:
        return "", 0.0
    return code, share


def language_code(name: str) -> str:
    n = fold(name).split(" ")[0].strip("(),")
    if n in LANGUAGE_ALIASES:
        return LANGUAGE_ALIASES[n]
    for code, full in LANGUAGE_NAMES.items():
        if fold(full) == n:
            return code
    return n


# ---------------------------------------------------------------- dates

def posted_date(value: str, today: dt.date | None = None) -> dt.date | None:
    today = today or dt.date.today()
    v = value.strip().lower()
    if not v:
        return None
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", v)
    if m:
        try:
            return dt.date.fromisoformat(m.group(1))
        except ValueError:
            return None
    if v in ("today", "just now", "new"):
        return today
    if v == "yesterday":
        return today - dt.timedelta(days=1)
    m = re.match(r"^(\d+)\+?\s*(hour|day|week|month)s?\s+ago", v)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        days = {"hour": 0, "day": n, "week": 7 * n, "month": 30 * n}[unit]
        return today - dt.timedelta(days=days)
    return None


def unescape(text: str) -> str:
    return html.unescape(text)
