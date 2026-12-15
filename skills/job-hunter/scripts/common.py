"""Shared helpers for the job-hunter scripts.

Standard library only. Reads profile.md, tracker.md and learn.md, renders the
HTML templates, and escapes every piece of user text that goes into HTML.
"""
from __future__ import annotations

import html
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "templates"

STATUSES = ["FOUND", "FILLED", "SUBMITTED", "WAITING ON USER", "SKIPPED"]
TRACKER_COLUMNS = ["#", "Date", "Site", "Job ID / URL", "Company (aliases)", "Role", "Pay", "Status", "Notes", "Answers"]


def use_utf8_output() -> None:
    """Windows consoles often default to a legacy code page. Print UTF-8 instead."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def read_text(path: Path | str) -> str:
    """Read a text file as UTF-8 (a BOM from Notepad is removed)."""
    return Path(path).read_text(encoding="utf-8-sig")


def write_text(path: Path | str, text: str) -> None:
    Path(path).write_text(text, encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------
# Markdown helpers
# --------------------------------------------------------------------------

_COMMENT = re.compile(r"<!--.*?-->", re.S)


def strip_comments(text: str) -> str:
    return _COMMENT.sub("", text)


def split_sections(text: str, level: int = 2) -> dict[str, str]:
    """Split markdown into {heading: body} for headings of exactly `level` #'s.

    Heading keys are lower-cased. Text before the first heading is under "".
    """
    marker = "#" * level + " "
    sections: dict[str, list[str]] = {"": []}
    current = ""
    for line in text.splitlines():
        if line.startswith(marker) and not line.startswith(marker + "#"):
            current = line[len(marker):].strip().lower()
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return {k: "\n".join(v).strip("\n") for k, v in sections.items()}


def split_subsections(body: str) -> list[tuple[str, str]]:
    """Return [(heading, body)] for '### ' headings, keeping their order."""
    items: list[tuple[str, list[str]]] = []
    for line in body.splitlines():
        if line.startswith("### "):
            items.append((line[4:].strip(), []))
        elif items:
            items[-1][1].append(line)
    return [(h, "\n".join(b).strip()) for h, b in items]


_KV = re.compile(r"^\s*[-*]\s+([^:]{1,80}?):\s*(.*)$")


def key_values(body: str) -> dict[str, str]:
    """Read '- Label: value' lines into {label (lower-case): value}."""
    out: dict[str, str] = {}
    for line in body.splitlines():
        m = _KV.match(line)
        if m:
            out[m.group(1).strip().lower()] = m.group(2).strip()
    return out


def bullets(body: str) -> list[str]:
    out = []
    for line in body.splitlines():
        m = re.match(r"^\s*(?:[-*]|\d+[.)])\s+(.*)$", line)
        if m and m.group(1).strip():
            out.append(m.group(1).strip())
    return out


def split_row(line: str) -> list[str]:
    """Split one markdown table row into cells. Handles \\| inside cells."""
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    cells, buf, i = [], [], 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line) and line[i + 1] == "|":
            buf.append("|")
            i += 2
            continue
        if ch == "|":
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def is_separator(line: str) -> bool:
    return bool(re.match(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$", line))


@dataclass
class Table:
    header: list[str]
    rows: list[list[str]]
    warnings: list[str] = field(default_factory=list)

    def dicts(self) -> list[dict[str, str]]:
        keys = [h.strip().lower() for h in self.header]
        return [dict(zip(keys, r)) for r in self.rows]


def parse_tables(text: str) -> list[Table]:
    """Find every markdown table. Rows with too few or too many cells are
    padded or cut, and a warning is recorded (broken tables don't crash)."""
    lines = text.splitlines()
    tables: list[Table] = []
    i = 0
    while i < len(lines):
        if "|" in lines[i] and i + 1 < len(lines) and is_separator(lines[i + 1]):
            header = split_row(lines[i])
            table = Table(header, [])
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = split_row(lines[i])
                if len(cells) != len(header):
                    table.warnings.append(
                        f"line {i + 1}: expected {len(header)} cells, found {len(cells)}")
                    cells = (cells + [""] * len(header))[: len(header)]
                table.rows.append(cells)
                i += 1
            tables.append(table)
        else:
            i += 1
    return tables


def escape_cell(value: str) -> str:
    """Make text safe for one markdown table cell."""
    value = str(value).replace("\r", "")
    value = value.replace("|", "\\|")
    return value.replace("\n", "<br>").strip()


# --------------------------------------------------------------------------
# Text normalising
# --------------------------------------------------------------------------

def fold(text: str) -> str:
    """Lower-case, remove accents, collapse spaces (for matching only)."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text.lower()).strip()


def slugify(text: str, max_len: int = 60) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-")
    return s[:max_len].strip("-") or "item"


def to_number(text: str) -> float | None:
    """'30,000' -> 30000.0, '7.5' -> 7.5, '35k' -> 35000.0. Returns None if not a number."""
    t = text.strip().lower().replace(",", "").replace(" ", "")
    mult = 1.0
    if t.endswith("k"):
        mult, t = 1000.0, t[:-1]
    try:
        return float(t) * mult
    except ValueError:
        return None


# --------------------------------------------------------------------------
# Profile
# --------------------------------------------------------------------------

YES = {"yes", "y", "true", "allowed", "ok"}


def is_yes(value: str | None) -> bool:
    return bool(value) and fold(value).split(" ")[0].strip(".,") in YES


@dataclass
class Profile:
    contact: dict[str, str]
    summary: str
    target: dict[str, str]
    salary: list[dict[str, str]]
    salary_rule: str
    filters: dict[str, str]
    skills: list[dict[str, str]]
    languages: list[dict[str, str]]
    experience: list[dict]
    projects: list[dict]
    education: list[str]
    certificates: list[str]
    equipment: list[str]
    availability: list[str]
    permissions: dict[str, str]
    tone: list[str]
    saved_answers: list[tuple[str, str]]
    warnings: list[str]

    @property
    def name(self) -> str:
        return self.contact.get("name", "")

    def total_years(self) -> float | None:
        v = self.target.get("total years of experience", "")
        return to_number(v) if v else None

    def min_fit(self) -> float:
        v = to_number(self.target.get("minimum fit score", "") or "")
        return v if v is not None else 50.0

    def remote_mode(self) -> str:
        v = fold(self.target.get("remote", ""))
        if "hybrid" in v:
            return "hybrid"
        if "onsite" in v or "on-site" in v or "office" in v:
            return "onsite"
        if "remote" in v:
            return "remote"
        return ""

    def skill_names(self) -> list[tuple[str, list[str]]]:
        """[(skill, [skill + other names])] for matching."""
        out = []
        for s in self.skills:
            name = s.get("skill", "").strip()
            if not name:
                continue
            names = [name] + [a.strip() for a in re.split(r"[,;/]", s.get("also called", "")) if a.strip()]
            out.append((name, names))
        return out

    def language_levels(self) -> dict[str, str]:
        return {fold(l.get("language", "")): l.get("level", "").strip() for l in self.languages if l.get("language")}


def _table_in(body: str) -> list[dict[str, str]]:
    tables = parse_tables(body)
    rows = tables[0].dicts() if tables else []
    return [r for r in rows if any(v.strip() for v in r.values())]


def parse_profile(text: str) -> Profile:
    text = strip_comments(text)
    sec = split_sections(text)
    warnings: list[str] = []
    for t in parse_tables(text):
        warnings.extend(t.warnings)

    def section(name: str) -> str:
        return sec.get(name, "")

    experience = []
    for heading, body in split_subsections(section("experience")):
        parts = [p.strip() for p in heading.split("|")]
        parts += [""] * (4 - len(parts))
        experience.append({"role": parts[0], "company": parts[1], "dates": parts[2],
                           "location": parts[3], "bullets": bullets(body)})

    projects = []
    for heading, body in split_subsections(section("projects")):
        kv = key_values(body)
        projects.append({"title": heading, "link": kv.get("link", ""), "summary": kv.get("summary", ""),
                         "numbers": kv.get("numbers", ""), "tools": kv.get("tools", "")})

    salary_body = section("salary")
    salary_rule = key_values(salary_body).get("rule", "")

    def plain_list(name: str) -> list[str]:
        body = section(name)
        items = bullets(body)
        if items:
            return items
        return [l.strip() for l in body.splitlines() if l.strip()]

    return Profile(
        contact=key_values(section("contact")),
        summary=" ".join(l.strip() for l in section("summary").splitlines() if l.strip()),
        target=key_values(section("target")),
        salary=_table_in(salary_body),
        salary_rule=salary_rule,
        filters=key_values(section("hard filters")),
        skills=_table_in(section("skills")),
        languages=_table_in(section("languages")),
        experience=experience,
        projects=projects,
        education=plain_list("education"),
        certificates=plain_list("certificates"),
        equipment=plain_list("equipment and internet"),
        availability=plain_list("availability"),
        permissions=key_values(section("permissions")),
        tone=plain_list("tone rules"),
        saved_answers=split_subsections(section("saved answers")),
        warnings=warnings,
    )


def load_profile(path: Path | str) -> Profile:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(
            f"{p} not found. Run onboarding first, or copy templates/profile.template.md to profile.md.")
    return parse_profile(read_text(p))


# --------------------------------------------------------------------------
# Tracker
# --------------------------------------------------------------------------

_LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]+)\)")
_URL = re.compile(r"https?://[^\s<>()\]]+")


@dataclass
class Row:
    num: str
    date: str
    site: str
    job: str
    company: str
    role: str
    pay: str
    status: str
    notes: str
    answers: str

    @property
    def is_skip_batch(self) -> bool:
        return self.num.upper().startswith("S")

    @property
    def job_id(self) -> str:
        m = _LINK.search(self.job)
        if m:
            return m.group(1).strip()
        return "" if _URL.match(self.job.strip()) else self.job.strip()

    @property
    def url(self) -> str:
        m = _LINK.search(self.job)
        if m:
            return m.group(2)
        m = _URL.search(self.job)
        return m.group(0) if m else ""

    @property
    def company_name(self) -> str:
        return company_and_aliases(self.company)[0]

    @property
    def aliases(self) -> list[str]:
        return company_and_aliases(self.company)[1]

    def cells(self) -> list[str]:
        return [self.num, self.date, self.site, self.job, self.company, self.role,
                self.pay, self.status, self.notes, self.answers]


def company_and_aliases(cell: str) -> tuple[str, list[str]]:
    """'Lumen Ridge (aka LR Talent, Ridge Staffing)' -> ('Lumen Ridge', ['LR Talent', 'Ridge Staffing'])."""
    m = re.match(r"^(.*?)\s*\((.*)\)\s*$", cell.strip())
    if not m:
        return cell.strip(), []
    inner = re.sub(r"^\s*(aka|a\.k\.a\.|also)\s*:?\s*", "", m.group(2), flags=re.I)
    aliases = [a.strip() for a in re.split(r"[,;]", inner) if a.strip()]
    return m.group(1).strip(), aliases


@dataclass
class Tracker:
    rows: list[Row]
    warnings: list[str]
    before: str   # text before the table (title, comments)
    after: str    # text after the table


def parse_tracker(text: str) -> Tracker:
    lines = text.splitlines()
    start = None
    for i in range(len(lines) - 1):
        if "|" in lines[i] and is_separator(lines[i + 1]):
            head = [fold(c) for c in split_row(lines[i])]
            if "status" in head and "role" in head:
                start = i
                break
    if start is None:
        return Tracker([], ["no tracker table found"] if text.strip() else [], text, "")
    header = [fold(c) for c in split_row(lines[start])]
    wanted = [fold(c) for c in TRACKER_COLUMNS]
    index = []
    for w in wanted:
        index.append(header.index(w) if w in header else None)
    warnings = []
    missing = [TRACKER_COLUMNS[i] for i, x in enumerate(index) if x is None]
    if missing:
        warnings.append("missing column(s): " + ", ".join(missing))
    rows = []
    i = start + 2
    while i < len(lines) and lines[i].strip().startswith("|"):
        cells = split_row(lines[i])
        if len(cells) != len(header):
            warnings.append(f"line {i + 1}: expected {len(header)} cells, found {len(cells)}")
        vals = [cells[x] if x is not None and x < len(cells) else "" for x in index]
        if any(v.strip() for v in vals):
            row = Row(*vals)
            row.status = normalize_status(row.status)
            rows.append(row)
        i += 1
    return Tracker(rows, warnings, "\n".join(lines[:start]), "\n".join(lines[i:]))


def normalize_status(value: str) -> str:
    v = re.sub(r"[^A-Z ]", " ", value.upper())
    v = re.sub(r"\s+", " ", v).strip()
    if v.startswith("WAITING"):
        return "WAITING ON USER"
    for s in STATUSES:
        if v.startswith(s):
            return s
    return v or "FOUND"


def render_tracker(tracker: Tracker) -> str:
    out = []
    before = tracker.before.rstrip("\n")
    if before:
        out.append(before)
        out.append("")
    out.append("| " + " | ".join(TRACKER_COLUMNS) + " |")
    out.append("|" + "---|" * len(TRACKER_COLUMNS))
    for r in tracker.rows:
        out.append("| " + " | ".join(escape_cell(c) for c in r.cells()) + " |")
    after = tracker.after.strip("\n")
    if after:
        out.append("")
        out.append(after)
    return "\n".join(out) + "\n"


def load_tracker(path: Path | str) -> Tracker:
    p = Path(path)
    if not p.exists():
        return Tracker([], [], "", "")
    return parse_tracker(read_text(p))


def skip_items(notes: str) -> list[dict[str, str]]:
    """Split a skip row's notes into items: 'Company / Role / reason' separated by <br>."""
    items = []
    for part in re.split(r"<br\s*/?>|\n", notes, flags=re.I):
        part = part.strip()
        if not part:
            continue
        bits = [b.strip() for b in part.split(" / ", 2)]
        while len(bits) < 3:
            bits.insert(0, "")
        company, role, reason = bits
        items.append({"company": company, "role": role, "reason": reason,
                      "scam": reason.upper().startswith("SCAM")})
    return items


# --------------------------------------------------------------------------
# learn.md
# --------------------------------------------------------------------------

def parse_learn(text: str) -> dict[str, dict]:
    """Return {tracker number: {title, meta, sections}} from learn.md.

    A section starts with a heading like '## #14 · Company · Role'.
    """
    text = strip_comments(text)
    out: dict[str, dict] = {}
    blocks: list[tuple[str, list[str]]] = []
    for line in text.splitlines():
        if line.startswith("## ") and not line.startswith("### "):
            blocks.append((line[3:].strip(), []))
        elif blocks:
            blocks[-1][1].append(line)
    for heading, lines in blocks:
        m = re.match(r"^#?(\d+)\s*[·\-–|:]\s*(.*)$", heading)
        if not m:
            continue
        body = "\n".join(lines)
        sections = [{"title": h, "items": bullets(b) or [l.strip() for l in b.splitlines() if l.strip()]}
                    for h, b in split_subsections(body)]
        out[m.group(1)] = {"title": m.group(2).strip(), "meta": key_values(body.split("### ")[0]),
                           "sections": sections}
    return out


# --------------------------------------------------------------------------
# Templates: a tiny, auto-escaping renderer
#   {{ name }}          escaped value
#   {{{ name }}}        raw value (only for HTML we built and escaped ourselves)
#   {{# list }}…{{/ list }}   repeat for each item (or once if truthy)
#   {{^ name }}…{{/ name }}   only if empty/false
# --------------------------------------------------------------------------

_BLOCK = re.compile(r"{{([#^])\s*([\w.]+)\s*}}(.*?){{/\s*\2\s*}}", re.S)
_RAW = re.compile(r"{{{\s*([\w.]+)\s*}}}")
_VAR = re.compile(r"{{\s*([\w.]+)\s*}}")


def _lookup(ctx_stack: list, key: str):
    if key == ".":
        return ctx_stack[-1]
    for ctx in reversed(ctx_stack):
        cur = ctx
        ok = True
        for part in key.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                ok = False
                break
        if ok:
            return cur
    return ""


def render(template: str, ctx: dict) -> str:
    return _render(template, [ctx])


def _render(template: str, stack: list) -> str:
    def block(m: re.Match) -> str:
        kind, key, inner = m.group(1), m.group(2), m.group(3)
        val = _lookup(stack, key)
        if kind == "^":
            return _render(inner, stack) if not val else ""
        if not val:
            return ""
        if isinstance(val, list):
            return "".join(_render(inner, stack + [item]) for item in val)
        return _render(inner, stack + [val if isinstance(val, dict) else {}])

    prev = None
    out = template
    while prev != out:  # nested blocks
        prev = out
        out = _BLOCK.sub(block, out)
    out = _RAW.sub(lambda m: str(_lookup(stack, m.group(1))), out)
    out = _VAR.sub(lambda m: html.escape(str(_lookup(stack, m.group(1))), quote=True), out)
    return out


def json_for_script(data) -> str:
    """JSON that is safe inside <script type="application/json">: no '</script>' can end the tag."""
    s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return s.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026") \
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def inline_tokens(page: str) -> str:
    """Replace the tokens.css link marker with the real CSS (one self-contained file)."""
    css = read_text(TEMPLATES / "tokens.css")
    return page.replace("/*@tokens*/", css)


def safe_url(url: str) -> str:
    """Only http(s) and mailto links are allowed in generated pages."""
    u = url.strip()
    return u if re.match(r"^(https?://|mailto:)", u, re.I) else ""
