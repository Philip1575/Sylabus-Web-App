"""Extract grading weights from syllabus text.

Grading sections vary wildly between professors, so several strategies run and the candidate
whose weights add up closest to 100% wins. `ok` tells the UI whether the result passed that
sanity check; if not the review screen flags it for the user to fix.

AI assistance: ported from the investigation notebook (v3) with help from Claude Code (Anthropic),
https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC
"""
import re
from itertools import combinations
from pathlib import Path

import pdfplumber

STOP = re.compile(r"(?i)\b(attempts?|earn|prior|penalized|grade of|at least|score|receive)\b")
LINE_GRADE = re.compile(
    r"^[\s•▪\-\*]*([A-Za-z][A-Za-z &/,'()\-]{2,60}?)\s*[:\-–.… ,]*\s*(\d{1,3}(?:\.\d+)?)(\s*½)?\s*%", re.M)
INLINE = re.compile(
    r"(?<![\d\-–/])([A-Z0-9](?:[A-Za-z0-9/&',?* \-]|(?<=\d):(?=\d)){2,60}?)"
    r"\s*[:\-–(]?\s*(\d{1,3}(?:\.\d+)?)(\s*½)?\s*%")
SECTION = re.compile(
    r"(?im)^\s*(?:\d+[.)]\s*)?(grading|grade (?:breakdown|distribution|components?|weights?)|"
    r"evaluation|assessment|course requirements|requirements and grading|grading policy|"
    r"assignments? and grading|basis for (?:the )?(?:final )?grade|major components)[^\n]{0,40}$")
LETTER = re.compile(r"^[A-DF][+-]?$")
NOISE = re.compile(
    r"(?i)\b(below|less than|threshold|starts? with|or (?:above|higher|more)|if you|at least|minimum|"
    r"sessions? during|everyone|total|worth|collectively)\b|^[A-DF][+-]?\s|^\d+\s*[ap]m\b")


def _pct(match):
    return float(match.group(2)) + (0.5 if match.group(3) else 0)


def line_percents(text):
    """'Label ... NN%' pairs that start a line."""
    rows, seen = [], set()
    for m in LINE_GRADE.finditer(text):
        label, pct = m.group(1).strip(" .:-,"), _pct(m)
        if STOP.search(label) or pct > 100 or len(label.split()) > 8 or (label.lower(), pct) in seen:
            continue
        seen.add((label.lower(), pct))
        rows.append((label, pct))
    return rows


def inline_percents(text):
    """Every 'Label NN%' pair in a block, including several on one line."""
    rows = []
    for m in INLINE.finditer(text.replace("\n", " \n ")):
        label = re.sub(r"\s+", " ", m.group(1)).strip(" :-–(")
        label = re.sub(r"^(?:and|the|your|a|of|is|are|will|be|worth|weights?|comprises?)\s+", "", label,
                       flags=re.I)
        if STOP.search(label) or len(label.split()) > 9:
            continue
        rows.append((label, _pct(m)))
    return rows


def clean_rows(rows):
    """Drop letter-grade scale rows, sentence fragments, zero weights and duplicate labels."""
    out, seen = [], set()
    for label, weight in rows:
        key = re.sub(r"\W+", " ", label.lower()).strip()
        if (not key or len(re.findall(r"[A-Za-z]", label)) < 3
                or LETTER.match(label.strip()) or NOISE.search(label) or key in seen or weight <= 0
                or (len(label) > 18 and " " not in label and "/" not in label)):
            continue
        seen.add(key)
        out.append((re.sub(r"(?i)\s+due\b.*$", "", label).strip(" ,") or label.strip(" ,"), weight))
    return out


def resolve_nesting(rows, target=100.0, tol=0.6, max_rows=16):
    """Syllabi often list a parent (Exams 50%) and its children (Midterm 25%, Final 25%).

    Returns (rows, was_nested): the largest subset of rows that sums to `target`, else all rows.
    """
    if sum(w for _, w in rows) <= target + tol or len(rows) > max_rows:
        return rows, False
    for size in range(len(rows) - 1, 1, -1):  # prefer the largest set: the "leaf" categories
        for combo in combinations(range(len(rows)), size):
            if abs(sum(rows[i][1] for i in combo) - target) <= tol:
                return [rows[i] for i in combo], True
    return rows, False


def points_table(text):
    """Fallback for syllabi graded by points ('Total 1,000') rather than percentages."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"(?i)^\s*total[^\d]*([\d,]{3,6})\s*$", line)
        if not m:
            continue
        total = float(m.group(1).replace(",", ""))
        rows = []
        for prev in reversed(lines[max(0, i - 15):i]):
            r = re.match(r"^\s*([A-Za-z][^|]{2,50}?)\s+(\d{1,4})\s*$", prev)
            if not r:
                break
            rows.append((r.group(1).strip(), round(100 * int(r.group(2)) / total, 1)))
        if rows:
            return list(reversed(rows))
    return []


POINTS_LINE = re.compile(r"(?im)^[\s•\-\*]*([A-Za-z][^\n\d]{2,70}?)[\s:\-–]*(\d{1,3})\s*points?\s*$")


def labeled_points(text):
    """'Final Project 26 points' lines; only trusted when the points add up to exactly 100."""
    rows = clean_rows([(m.group(1).strip(), float(m.group(2))) for m in POINTS_LINE.finditer(text)])
    return rows if abs(sum(w for _, w in rows) - 100) < 0.01 else []


def table_percents(path):
    """Use pdfplumber's table finder for rows like ['Midterm', '25%'] (PDF only)."""
    if Path(path).suffix.lower() != ".pdf":
        return []
    rows = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for row in table:
                    cells = [c for c in ((c or "").replace("\n", " ").strip() for c in row) if c]
                    if len(cells) >= 2 and re.match(r"^[A-Za-z]", cells[0]):
                        m = re.search(r"(\d{1,3}(?:\.\d+)?)\s*%", " ".join(cells[1:]))
                        if m:
                            rows.append((cells[0], float(m.group(1))))
    return clean_rows(rows)


def grading_sections(text):
    """Text windows following a grading-like heading (table-of-contents lines are skipped)."""
    for m in SECTION.finditer(text):
        if re.search(r"\.{4,}|\s\d+\s*$", m.group(0)):
            continue
        yield text[m.end(): m.end() + 2500]


def _distance(rows):
    return abs(sum(w for _, w in rows) - 100)


def extract_grading(text, path=None):
    """Return (rows, method, ok): [(label, weight%)], strategy name, and weights≈100% check."""
    cands = {}
    for window in grading_sections(text):
        rows, nested = resolve_nesting(clean_rows(inline_percents(window)))
        key = "section+nested" if nested else "section"
        if rows and (key not in cands or _distance(rows) < _distance(cands[key])):
            cands[key] = rows
    extra = {"points": clean_rows(points_table(text)), "points-100": labeled_points(text)}
    if path is not None:
        extra["table"] = table_percents(path)
    for name, rows in extra.items():
        if rows:
            cands[name] = resolve_nesting(rows)[0]
    whole, nested = resolve_nesting(clean_rows(inline_percents(text)))
    if whole:
        cands["whole-text+nested" if nested else "whole-text"] = whole
    if not cands:
        return [], "none", False
    method = min(cands, key=lambda k: (_distance(cands[k]), len(cands[k])))
    rows = cands[method]
    return rows, method, _distance(rows) <= 1.0
