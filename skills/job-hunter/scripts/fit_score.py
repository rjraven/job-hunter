"""Score a job post against profile.md.

  python fit_score.py post.txt [--profile profile.md] [--json]

Prints a fit score from 0 to 100, every hard-filter result (with the text that
caused it), the reasons, and the tools the post asks for that the profile
doesn't list ("tools to learn").

Score parts: role title 15, skills 40, years 15, pay 20, remote/schedule 10.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Profile, fold, is_yes, load_profile, to_number, use_utf8_output  # noqa: E402
from jobpost import (LANGUAGE_NAMES, JobPost, detect_language, find_all, language_code,  # noqa: E402
                     load_post, parse_pay, parse_post_text, required_years, snippet)
from vocab import CASE_SENSITIVE, NEEDS_CONTEXT, TOOLS  # noqa: E402


@dataclass
class Check:
    code: str
    passed: bool
    message: str
    text: str = ""


# ---------------------------------------------------------------- patterns

ONSITE = [
    r"\bon[- ]?site\b", r"\bin[- ]office\b", r"\boffice[- ]based\b", r"\bhybrid\b",
    r"\breport(?:ing)? (?:daily |every day )?to (?:our|the) (?:\w+ )?(?:office|site|branch|warehouse)\b",
    r"\bwork(?:ing)? (?:from|at|in) (?:our|the) (?:\w+ )?(?:office|site|branch)\b",
    r"\b\d\s?(?:days?|x) (?:a|per|each) week (?:in|at) (?:the|our) (?:\w+ )?office\b",
    r"\bmust (?:live|reside|be located|be based) (?:near|within)\b", r"\bcommut(?:e|ing) (?:to|distance)\b",
    r"\bmust (?:live|reside|be located) in (?:or near )?(?:the )?(?:city of |metro )?(?!the\b)[A-Z][a-z]+ (?:city|area)\b",
    r"\bnot a remote\b", r"\bno remote\b", r"\bin[- ]person\b",
]
NOT_ONSITE = re.compile(r"\b(?:no|never|without)\s+(?:need\s+to\s+)?(?:\w+\s+){0,2}(?:office|commut|in[- ]person)", re.I)
REMOTE = [r"\bremote\b", r"\bwork from home\b", r"\bwfh\b", r"\btelecommut", r"\bwork from anywhere\b"]

VOICE = [
    r"\b(?<!non[- ])(?<!non)voice\s+(?:account|support|work|role|process|campaign|agent|calls?)\b",
    r"\b(?:inbound|outbound)\s+calls?\b", r"\b(?:handle|handling|answer|answering|make|making|take|taking)\s+"
    r"(?:\w+\s+){0,2}(?:phone\s+)?calls\b", r"\bphone\s+(?:support|calls?|sales|work|based)\b",
    r"\bcold[- ]call", r"\bcall cent(?:er|re)\b", r"\btelemarketing\b", r"\bover the phone\b",
]
NIGHT = [r"\bnight[- ]shift", r"\bgraveyard\b", r"\bovernight shift", r"\bnight differential\b",
         r"\bshifting schedule\b", r"\brotating (?:night )?shifts?\b"]
VIDEO_LONG = [
    r"\bvideo (?:introduction|intro|resume|cv|application|cover letter)\b",
    r"\b(?:record|submit|send|upload)\s+(?:a|an)?\s*(?:[2-9]|1\d)[- ]?(?:to[- ]\d+[- ])?min(?:ute)?s?\b[^.\n]{0,20}\bvideo\b",
    r"\b(?:[2-9]|1\d)[- ]?min(?:ute)?s?\s+(?:loom|video)\b", r"\bloom video\b", r"\bvlog\b",
]
VIDEO_SHORT = [r"\b(?:short|one[- ]way|recorded)\s+video\s+(?:answer|question|response|interview)s?\b",
               r"\bvideo\s+(?:answer|response)s?\b"]
PIECE_RATE = [
    r"\b(?:paid|pay(?:ment)?|earn(?:ings)?)\s+(?:is\s+)?(?:per|for each|by the)\s+"
    r"(?:task|item|review|approved|submission|record|survey|lead|sale|piece|word|hit)\b",
    r"\bper\s+(?:approved|completed|accepted)\s+(?:task|item|submission|review|record)s?\b",
    r"\bpiece[- ]?rate\b", r"\bcommission[- ](?:only|based)\b", r"\b100\s?% commission\b",
    r"(?:US\$|USD|PHP|[$₱€£])\s?\d[\d,.]*\s*(?:per|/|for each)\s*(?:task|item|review|submission|record|survey|lead|sale)\b",
]
BASE_PAY = re.compile(r"\b(?:base (?:salary|pay|rate)|hourly rate|monthly salary|fixed (?:salary|pay|rate)|"
                      r"guaranteed (?:hours|minimum|pay)|plus commission|\+ commission|basic (?:salary|pay))\b", re.I)
FLUENT = re.compile(r"\b(?:fluent|fluency|native|proficient|proficiency|business[- ]level|excellent)\s+"
                    r"(?:in\s+|speaker of\s+|level\s+)?(?:written and spoken\s+|spoken and written\s+)?"
                    r"(?P<lang>[A-Z][a-z]+)\b", re.I)
NATIVE = re.compile(r"\bnative\b", re.I)

COUNTRIES = {
    "us": ["us", "u.s.", "usa", "u.s.a.", "united states", "america", "american"],
    "uk": ["uk", "u.k.", "united kingdom", "britain", "great britain", "england"],
    "eu": ["eu", "european union", "europe"],
    "ca": ["canada", "canadian"], "au": ["australia", "australian"], "nz": ["new zealand"],
    "de": ["germany", "german"], "fr": ["france"], "es": ["spain"], "nl": ["netherlands"],
    "in": ["india"], "ph": ["philippines", "ph"], "sg": ["singapore"], "my": ["malaysia"],
    "id": ["indonesia"], "jp": ["japan"], "br": ["brazil"], "mx": ["mexico"], "za": ["south africa"],
    "ie": ["ireland"], "latam": ["latam", "latin america"], "apac": ["apac", "asia pacific", "asia"],
}
EU_MEMBERS = {"de", "fr", "es", "nl", "ie"}
APAC_MEMBERS = {"ph", "sg", "my", "id", "jp", "in", "au", "nz"}
LATAM_MEMBERS = {"br", "mx"}
_COUNTRY_WORDS = sorted({w for ws in COUNTRIES.values() for w in ws}, key=len, reverse=True)
_CW = "|".join(re.escape(w) for w in _COUNTRY_WORDS)
LOCATION_LIMIT = [
    rf"\b(?:must be|candidates? must be|applicants? must be|only)\s+(?:based|located|living|residing)\s+in\s+(?:the\s+)?(?P<c1>{_CW})\b",
    rf"\b(?:open|available)\s+(?:only\s+)?to\s+(?:candidates|applicants|residents|people)\s+(?:based\s+|located\s+)?in\s+(?:the\s+)?(?P<c2>{_CW})\b",
    rf"\b(?P<c3>{_CW})\s*(?:-|\()?\s*(?:only|based only|residents only|citizens only)\b",
    rf"\b(?:remote|wfh)\s*\(\s*(?P<c4>{_CW})\s*(?:only)?\s*\)",
    rf"\b(?:legally )?(?:eligible|authori[sz]ed)\s+to\s+work\s+in\s+(?:the\s+)?(?P<c5>{_CW})\b",
    rf"\b(?:residents?|citizens?)\s+of\s+(?:the\s+)?(?P<c6>{_CW})\b",
]


def country_code(word: str) -> str:
    w = fold(word).strip(". ")
    for code, words in COUNTRIES.items():
        if w in [fold(x) for x in words]:
            return code
    return ""


def profile_countries(profile: Profile) -> set[str]:
    """Countries the user can work in: from Location and Work authorization."""
    found = set()
    for value in (profile.contact.get("location", ""), profile.contact.get("work authorization", "")):
        for w in _COUNTRY_WORDS:
            if re.search(rf"(?<![\w.]){re.escape(w)}(?![\w])", fold(value)):
                c = country_code(w)
                if c:
                    found.add(c)
    expanded = set(found)
    if found & EU_MEMBERS:
        expanded.add("eu")
    if found & APAC_MEMBERS:
        expanded.add("apac")
    if found & LATAM_MEMBERS:
        expanded.add("latam")
    return expanded


# ---------------------------------------------------------------- tools

_tool_cache: list | None = None


def _tool_patterns():
    global _tool_cache
    if _tool_cache is None:
        out = []
        for entry in TOOLS:
            name = entry[0]
            pats = []
            if name in NEEDS_CONTEXT:
                pats.append(re.compile(NEEDS_CONTEXT[name]))
            for alias in entry:
                if alias in NEEDS_CONTEXT and alias != name:
                    continue
                if alias in NEEDS_CONTEXT:
                    continue
                flags = 0 if alias in CASE_SENSITIVE or (alias.isupper() and len(alias) <= 4) else re.I
                pats.append(re.compile(rf"(?<![\w.#+-]){re.escape(alias)}(?![\w#+])", flags))
            out.append((name, pats))
        _tool_cache = out
    return _tool_cache


def tools_in(text: str) -> list[str]:
    found = []
    for name, pats in _tool_patterns():
        if any(p.search(text) for p in pats):
            found.append(name)
    # "GitHub Actions" also contains "GitHub"; keep both, they are both real asks
    return found


def skill_in(text: str, names: list[str]) -> bool:
    for n in names:
        flags = 0 if (n.isupper() and len(n) <= 4) or n in CASE_SENSITIVE else re.I
        if n in NEEDS_CONTEXT:
            if re.search(NEEDS_CONTEXT[n], text):
                return True
            continue
        if re.search(rf"(?<![\w.#+-]){re.escape(n)}(?![\w#+])", text, flags):
            return True
    return False


# ---------------------------------------------------------------- scoring

LEVELS = {"a1": 1, "a2": 2, "b1": 3, "b2": 4, "c1": 5, "c2": 6, "native": 7, "fluent": 5}


def money(n: float) -> str:
    """30000 -> '30,000', 7.5 -> '7.50', 5 -> '5'."""
    return f"{n:,.0f}" if float(n).is_integer() else f"{n:,.2f}"


def level_value(level: str) -> int:
    return LEVELS.get(fold(level).split(" ")[0], 0)


def score(post: JobPost, profile: Profile) -> dict:
    text = post.full_text
    checks: list[Check] = []
    reasons: list[str] = []
    points: dict[str, float] = {}

    def fail(code, message, m=None, raw=""):
        checks.append(Check(code, False, message, snippet(text, m) if m else raw))

    def ok(code, message):
        checks.append(Check(code, True, message))

    f = profile.filters

    # remote / onsite
    onsite_hits = [m for m in find_all(ONSITE, text) if not NOT_ONSITE.search(text[max(0, m.start() - 30):m.end() + 5])]
    remote_hits = find_all(REMOTE, text)
    post_mode = ("hybrid" if any("hybrid" in m.group(0).lower() for m in onsite_hits) else "onsite") if onsite_hits \
        else ("remote" if remote_hits else "")
    want = profile.remote_mode()
    if want == "remote" and post_mode in ("onsite", "hybrid"):
        label = "remote" if remote_hits else ""
        msg = f"{post_mode} work" + (" (the post also says remote)" if label else "")
        fail("onsite", msg, onsite_hits[0])
        points["mode"] = 0
    elif want == "hybrid" and post_mode == "onsite":
        fail("onsite", "fully onsite work", onsite_hits[0])
        points["mode"] = 0
    else:
        points["mode"] = 10 if post_mode and (post_mode == want or want in ("", "onsite")) else 5
        if post_mode == "remote" and want == "remote":
            reasons.append("Fully remote, as you want")

    # location limits on "remote" jobs
    mine = profile_countries(profile)
    if mine:
        for pat in LOCATION_LIMIT:
            m = re.search(pat, text, re.I)
            if not m:
                continue
            word = next(v for k, v in m.groupdict().items() if v)
            code = country_code(word)
            if code and code not in mine:
                fail("location", f"only for people in {word.upper() if len(word) <= 3 else word.title()}", m)
                break

    # phone / voice
    if is_yes(f.get("no phone or voice work")):
        m = find_all(VOICE, text)
        if m:
            fail("phone", "phone or voice work", m[0])
    # night shift
    if is_yes(f.get("no night shifts")):
        m = find_all(NIGHT, text)
        if m:
            fail("night-shift", "night shifts", m[0])
    # videos
    if is_yes(f.get("no long talking videos")):
        m = find_all(VIDEO_LONG, text)
        if m:
            fail("video", "asks for a long talking video", m[0])
        else:
            m = find_all(VIDEO_SHORT, text)
            if m:
                reasons.append("Needs a short video answer: that step is yours")
    # piece rate
    piece = find_all(PIECE_RATE, text)
    if piece and not BASE_PAY.search(text) and is_yes(f.get("salary needed (no piece-rate only)", "yes")):
        fail("piece-rate", "paid per task with no base pay", piece[0])
    # blocked words
    for word in [w.strip() for w in re.split(r"[,;]", f.get("blocked words", "")) if w.strip()]:
        m = find_all([rf"(?<![\w]){re.escape(word)}(?![\w])"], text)
        if m:
            fail("blocked-word", f'blocked word "{word}"', m[0])
            break

    # language of the post and fluency asks
    langs = {language_code(k): level_value(v) for k, v in profile.language_levels().items()}
    code, share = detect_language(post.text)
    if code and code != "en" and share > 0.08 and langs.get(code, 0) < LEVELS["b2"]:
        lang_name = LANGUAGE_NAMES.get(code, code)
        fail("language", f"post is written in {lang_name}; your profile has no {lang_name} at B2 or above",
             raw=post.text.strip().split("\n")[0][:80])
    for m in FLUENT.finditer(text):
        want_code = language_code(m.group("lang"))
        if want_code not in {*LANGUAGE_NAMES, "ja", "zh", "ko", "ar", "hi", "ceb", "vi", "th", "ru", "pl", "tr"}:
            continue
        need = LEVELS["native"] if NATIVE.search(m.group(0)) else LEVELS["b2"]
        have = langs.get(want_code, 0)
        if want_code == "en" and not langs:
            continue
        if have < need:
            fail("language", f"asks for {m.group(0).strip()}", m)
            break

    # years
    total = profile.total_years()
    max_req = to_number(f.get("max years required", "") or "")
    if max_req is None and total is not None:
        max_req = total + 1
    req = required_years(text)
    if req:
        n, raw = req
        if max_req is not None and n > max_req:
            have = f"you have {total:g}" if total is not None else "your profile has no total"
            fail("years", f"asks for {n}+ years; {have}", raw=raw)
            points["years"] = 0
        elif total is not None and n <= total:
            points["years"] = 15
            reasons.append(f"Wants {n} year{'s' if n != 1 else ''}; you have {total:g}")
        else:
            points["years"] = 7
    else:
        points["years"] = 12

    # pay
    pays = [p for p in parse_pay(post.pay + "\n" + text) if p.period != "task"]
    table = {fold(r.get("currency", "")).upper(): r for r in profile.salary}
    pay_note = ""
    points["pay"] = 8
    for p in pays:
        row = table.get(p.currency)
        if not row:
            pay_note = f"Pay is in {p.currency}; add a {p.currency} minimum to profile.md to compare"
            continue
        period = fold(row.get("period", "month")) or "month"
        minimum = to_number(row.get("minimum", "") or "")
        ask = to_number(row.get("ask", "") or "")
        conv = p.in_period(period)
        if minimum is None or conv is None:
            continue
        lo, hi = conv
        if hi < minimum:
            fail("pay", f"pay {p.raw} is below your minimum ({p.currency} {money(minimum)} per {period})", raw=p.raw)
            points["pay"] = 0
        elif lo >= minimum:
            points["pay"] = 20 if ask is not None and lo >= ask else 16
            reasons.append(f"Pay bottom ({p.raw}) is at or above your {p.currency} {money(minimum)}/{period} minimum")
        else:
            points["pay"] = 10
            reasons.append(f"Pay range {p.raw} reaches your minimum only at the top")
        pay_note = ""
        break
    if pay_note:
        reasons.append(pay_note)

    # skills
    post_tools = tools_in(text)
    have_names = profile.skill_names()
    matched = [name for name, names in have_names if skill_in(text, names)]
    have_folded = {fold(n) for _, names in have_names for n in names}
    missing = [t for t in post_tools if fold(t) not in have_folded
               and not any(fold(alias) in have_folded for e in TOOLS if e[0] == t for alias in e)]
    asked = len(set(matched) | set(missing))
    if asked:
        points["skills"] = round(40 * len(matched) / asked)
        if matched:
            reasons.append(f"Asks for {', '.join(matched[:4])}; you have {'it' if len(matched) == 1 else 'them'}")
    else:
        points["skills"] = 20

    # role title
    roles = [r.strip() for r in re.split(r"[,;]", profile.target.get("roles", "")) if r.strip()]
    title_tokens = set(re.findall(r"[a-z0-9]+", fold(post.title or text[:80])))
    best = 0.0
    for r in roles:
        rt = set(re.findall(r"[a-z0-9]+", fold(r)))
        if rt:
            best = max(best, len(rt & title_tokens) / len(rt))
    points["title"] = 15 if best >= 0.99 else (8 if best >= 0.5 else 0)
    if points["title"] == 15:
        reasons.append("Title matches one of your target roles")

    total_score = int(round(sum(points.values())))
    hard_fails = [c for c in checks if not c.passed]
    return {
        "score": max(0, min(100, total_score)),
        "points": points,
        "passed_hard_filters": not hard_fails,
        "checks": [asdict(c) for c in checks],
        "reasons": reasons,
        "tools_asked": post_tools,
        "tools_matched": matched,
        "tools_to_learn": missing,
        "post_mode": post_mode or "unknown",
    }


def format_result(r: dict, post: JobPost) -> str:
    title = " at ".join(x for x in (post.title, post.company) if x) or "Job post"
    lines = [f"{title}", f"Fit: {r['score']} / 100   Hard filters: {'PASS' if r['passed_hard_filters'] else 'FAIL'}"]
    for c in r["checks"]:
        if not c["passed"]:
            lines.append(f"- FAIL {c['code']}: {c['message']}" + (f' ("{c["text"]}")' if c["text"] else ""))
    for reason in r["reasons"][:5]:
        lines.append(f"+ {reason}")
    if r["tools_to_learn"]:
        lines.append("Tools to learn: " + ", ".join(r["tools_to_learn"]))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    use_utf8_output()
    p = argparse.ArgumentParser(description="Score a job post against profile.md")
    p.add_argument("post", help="post text file (use - for stdin)")
    p.add_argument("--profile", default="profile.md")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    try:
        profile = load_profile(args.profile)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    post = parse_post_text(sys.stdin.read()) if args.post == "-" else load_post(args.post)
    result = score(post, profile)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else format_result(result, post))
    return 0


if __name__ == "__main__":
    sys.exit(main())
