"""Rule-based red-flag scan for a job post.

  python scam_check.py post.txt [--profile profile.md] [--json]

Each flag has a code, a severity and the matching text. The verdict is SCAM
when there is at least one HIGH flag, or two or more MEDIUM flags. This is a
first pass: always read the post yourself as well.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Profile, fold, is_yes, load_profile, use_utf8_output  # noqa: E402
from jobpost import JobPost, find_all, load_post, parse_pay, snippet  # noqa: E402

HIGH, MEDIUM, INFO = "high", "medium", "info"


@dataclass
class Flag:
    code: str
    severity: str
    label: str
    text: str


# Each rule: (code, severity, label, [patterns], skip negated matches?)
FEE = [
    r"\b(?:registration|training|processing|application|placement|onboarding|activation|membership|"
    r"verification|enrol(?:l)?ment|starter|equipment|uniform|medical|background[- ]check)\s+"
    r"(?:fee|fees|deposit|kit\s+fee|charge|payment)\b",
    r"\b(?:pay|send|deposit|transfer|remit)\s+(?:us\s+)?(?:a|an|the)?\s*(?:small\s+|one[- ]time\s+|refundable\s+)?"
    r"(?:fee|deposit|payment|amount)\b",
    r"\bpay\s+(?:for\s+)?(?:your\s+)?(?:own\s+)?(?:training|starter kit|kit|materials|equipment)\b",
    r"\b(?:refundable|one[- ]time)\s+(?:fee|deposit|payment)\b",
    r"\b(?:buy|purchase)\s+(?:the\s+|a\s+|your\s+)?(?:laptop|computer|equipment|software|starter kit|kit|headset)"
    r"\s+(?:from us|through us|from our|from the company|via our)\b",
    r"\b(?:fee|deposit)\s+of\s+(?:US\$|USD|PHP|EUR|GBP|INR|[$₱€£₹])\s?\d",
    r"(?:US\$|USD|PHP|EUR|GBP|INR|[$₱€£₹])\s?\d[\d,.]*\s+(?:training|registration|processing|starter)?\s*"
    r"(?:fee|deposit)\b",
]
SENSITIVE = [
    r"\b(?:send|provide|share|submit|email|give|attach|upload)\b[^.\n]{0,60}\b(?:bank account|bank details|"
    r"account number|routing number|credit card|debit card|card number|cvv|ssn|social security number|"
    r"passport (?:number|copy|details)|national id|government[- ]issued id|copy of your id|id number|"
    r"password|login details|one[- ]time (?:code|pin|password)|otp|gcash (?:pin|mpin)|mpin)\b",
]
AFTER_OFFER = re.compile(r"\bafter (?:an?|the|a written|your)?\s*(?:job\s+)?(?:offer|hire|hiring|you are hired|"
                         r"you're hired|onboarding begins)|\bonce (?:hired|you are hired|you accept)", re.I)
MONEY_MULE = [
    r"\b(?:cash(?:ing)?|deposit(?:ing)?)\s+(?:a\s+|the\s+)?(?:check|cheque)s?\b",
    r"\breship(?:ping)?\b|\breceive\s+(?:and\s+(?:re)?(?:send|forward)\s+)?(?:packages|parcels)\b",
    r"\b(?:buy|purchase)\s+(?:\w+\s+){0,2}gift\s?cards?\b",
    r"\b(?:paid|pay|salary)\s+(?:only\s+)?in\s+(?:crypto|bitcoin|usdt|btc)\b",
]
CHAT_APP = [
    r"\b(?:contact|message|text|add|reach|dm|chat with|apply (?:via|on|through)|send[^.\n]{0,20}(?:to|on|via))"
    r"[^.\n]{0,40}\b(?:telegram|whats\s?app|signal|wechat|viber|kik)\b",
    r"\b(?:telegram|whats\s?app|viber)\s*(?:only|:|@|\+?\d)",
    r"\bt\.me/\w+|wa\.me/\d+",
]
DM_ME = [
    r"\b(?:dm|pm|inbox)\s+me\b", r"\bsend\s+(?:me\s+)?an?\s+(?:dm|pm)\b", r"\bmessage me\b",
    r"\bcomment\s+['\"“]?(?:interested|int|yes)\b",
]
TOO_GOOD = [
    r"\bno interview(?:s)?\b", r"\bhired (?:immediately|instantly|on the spot|today)\b",
    r"\b(?:guaranteed|easy|quick|fast|passive)\s+(?:income|money|cash|earnings)\b",
    r"\binstant(?:ly)? hir(?:ed|ing)\b", r"\bno skills? (?:needed|required)\b", r"\bbe your own boss\b",
]
FREE_EMAIL = [r"[\w.+-]+@(?:gmail|yahoo|ymail|outlook|hotmail|live|proton|protonmail|icloud|aol)\.(?:com|me|ph)\b"]
PIECE_RATE = [
    r"\b(?:paid|pay(?:ment)?|earn(?:ings)?)\s+(?:is\s+)?(?:per|for each|by the)\s+"
    r"(?:task|item|review|approved|submission|record|survey|lead|sale|piece|word|hit)\b",
    r"\bper\s+(?:approved|completed|accepted)\s+(?:task|item|submission|review|record)s?\b",
    r"\bpiece[- ]?rate\b", r"\bcommission[- ](?:only|based)\b", r"\b100\s?% commission\b",
    r"(?:US\$|USD|PHP|[$₱€£])\s?\d[\d,.]*\s*(?:per|/|for each)\s*(?:task|item|review|submission|record|survey|lead|sale)\b",
]
BASE_PAY = re.compile(r"\b(?:base (?:salary|pay|rate)|hourly rate|monthly salary|fixed (?:salary|pay|rate)|"
                      r"guaranteed (?:hours|minimum|pay)|plus commission|\+ commission|basic (?:salary|pay))\b", re.I)
ENTRY_LEVEL = re.compile(r"\b(?:no experience|data entry|typing|copy[- ]paste|simple (?:online )?tasks|"
                         r"like (?:and|&) (?:share|follow)|rate (?:products|apps)|from your phone)\b", re.I)
EARN_PER_DAY = [r"\bearn\s+(?:up\s+to\s+)?(?:US\$|USD|PHP|[$₱€£])\s?\d[\d,.]*\s?[kK]?\s*\+?\s*(?:per|a|/|every)\s*(?:day|week)\b"]
SCRIPT_TAG = [r"<\s*script\b", r"\bjavascript:", r"\bon(?:error|load|click)\s*="]

# Hourly pay that is unrealistic for entry-level tasks (per currency). Only
# used when the post also has entry-level signals such as "no experience".
UNREALISTIC_HOURLY = {"USD": 40, "EUR": 40, "GBP": 35, "AUD": 60, "CAD": 55, "SGD": 55,
                      "PHP": 1500, "INR": 2500, "MYR": 120, "IDR": 400000}
UNREALISTIC_DAILY = {k: v * 8 for k, v in UNREALISTIC_HOURLY.items()}


def scan(post: JobPost, profile: Profile | None = None) -> dict:
    text = post.full_text
    flags: list[Flag] = []

    def add(code, severity, label, matches):
        if matches:
            flags.append(Flag(code, severity, label, snippet(text, matches[0])))

    add("fee", HIGH, "Asks you to pay (fee, deposit or equipment)", find_all(FEE, text))

    sensitive = [m for m in find_all(SENSITIVE, text)
                 if not AFTER_OFFER.search(text[max(0, m.start() - 120):m.end() + 120])]
    add("sensitive-data", HIGH, "Asks for bank, ID or password details before an offer", sensitive)
    add("money-mule", HIGH, "Cheque cashing, reshipping, gift cards or crypto pay", find_all(MONEY_MULE, text))

    has_company = bool(post.company.strip()) and fold(post.company) not in ("confidential", "n/a", "na", "-", "private")
    chat = find_all(CHAT_APP, text)
    if chat:
        sev = MEDIUM if not has_company or not post.url else INFO
        add("chat-app", sev, "Contact moves to a chat app (Telegram, WhatsApp…)", chat)
    add("dm-me", MEDIUM, '"DM me" style contact', find_all(DM_ME, text))
    add("too-good", MEDIUM, "Too good to be true (no interview, guaranteed income…)", find_all(TOO_GOOD, text))
    add("free-email", MEDIUM, "Recruiter uses a free email address", find_all(FREE_EMAIL, text, skip_negated=False))

    src = fold(post.source)
    if any(s in src for s in ("facebook", "fb group", "telegram", "whatsapp", "tiktok")):
        flags.append(Flag("social-post", MEDIUM, "Posted in a social media group: extra care",
                          post.source))
    if not has_company:
        # no name AND (a chat contact, a social post, or no link at all) = no company information
        flags.append(Flag("no-company", MEDIUM if (chat or src or not post.url.strip()) else INFO,
                          "No company name given", post.company or "(no company)"))

    # unrealistic pay
    entry = ENTRY_LEVEL.search(text)
    unrealistic = None
    for pay in parse_pay(text):
        hourly = pay.in_period("hour")
        limit = UNREALISTIC_HOURLY.get(pay.currency)
        if entry and hourly and limit and hourly[1] >= limit:
            unrealistic = pay.raw
            break
    for m in ([] if unrealistic else find_all(EARN_PER_DAY, text)):
        for pay in parse_pay(m.group(0)):
            per_day = pay.high / 5 if pay.period == "week" else pay.high
            limit = UNREALISTIC_DAILY.get(pay.currency)
            if limit and per_day >= limit:
                unrealistic = m.group(0)
    if unrealistic:
        flags.append(Flag("unrealistic-pay", MEDIUM, "Pay looks unrealistic for the work", unrealistic))

    piece = find_all(PIECE_RATE, text)
    if piece and not BASE_PAY.search(text):
        wants_salary = profile is None or is_yes(profile.filters.get("salary needed (no piece-rate only)", "yes"))
        add("piece-rate", MEDIUM if wants_salary else INFO, "Paid per task with no base pay", piece)

    add("script-code", INFO, "Post contains script or HTML code (shown as text only)",
        find_all(SCRIPT_TAG, text, skip_negated=False))

    highs = [f for f in flags if f.severity == HIGH]
    mediums = [f for f in flags if f.severity == MEDIUM]
    verdict = "SCAM" if highs or len(mediums) >= 2 else ("WARN" if mediums else "OK")
    return {"verdict": verdict, "flags": [asdict(f) for f in flags]}


def format_result(result: dict) -> str:
    lines = [f"Verdict: {result['verdict']}"]
    if not result["flags"]:
        lines.append("No red flags found.")
    for f in result["flags"]:
        lines.append(f"- [{f['severity'].upper()}] {f['label']} ({f['code']}): \"{f['text']}\"")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    use_utf8_output()
    p = argparse.ArgumentParser(description="Scan a job post for scam red flags")
    p.add_argument("post", help="post text file (use - for stdin)")
    p.add_argument("--profile", default="profile.md")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    from jobpost import parse_post_text
    post = parse_post_text(sys.stdin.read()) if args.post == "-" else load_post(args.post)
    profile = load_profile(args.profile) if Path(args.profile).exists() else None
    result = scan(post, profile)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else format_result(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
