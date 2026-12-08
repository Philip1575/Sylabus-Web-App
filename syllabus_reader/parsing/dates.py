"""Find dated assignments and exams in syllabus text and classify them.

AI assistance: ported from the investigation notebook with help from Claude Code (Anthropic),
https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC
"""
import datetime
import re

import dateparser

MONTHS = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
          r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
DATE = re.compile(
    rf"\b(\d{{1,2}}-{MONTHS}|{MONTHS}\.?\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,\s*20\d{{2}})?|"
    rf"\d{{1,2}}/\d{{1,2}}(?:/\d{{2,4}})?)\b")
HINT = re.compile(r"(?i)\b(due(?=at|on|by|\b)|exam|midterm|final|quiz|paper|assignment|project|presentation|deadline|"
                  r"submit|homework|problem set|essay|test)\b")
EXAM = re.compile(r"(?i)\b(exam|midterm|final exam|final|test)\b")
TASK = re.compile(r"(?i)\b(due|paper|essay|problem set|quiz|project|homework|presentation|submit|assignment)\b")

# Policy/prose sentences ("If you are too sick to take the makeup exam...") mention exams and dates
# but are not schedule entries.
PROSE = re.compile(r"(?i)\b(if you|you (?:will|are|must|may|can)|please|policy|students? (?:who|must|will)|"
                   r"will be (?:held|dropped|penalized)|ask your|grade of|registrar|conflict)\b")
MAX_LINE = 160
LEADING_NOISE = re.compile(r"^(?:\d{1,2}\s+)?(?:Mon|Tues?|Wed|Thur?s?|Fri|Sat|Sun|[MTWRF])\b[.,]?\s+", re.I)

EXAM_KIND, ASSIGNMENT_KIND = "exam", "assignment"


def classify(line):
    """Return 'exam', 'assignment' or None for a syllabus line."""
    if EXAM.search(line):
        return EXAM_KIND
    if TASK.search(line):
        return ASSIGNMENT_KIND
    return None


def parse_date(raw, year):
    """Parse a raw date string using `year` when the text omits it. Returns a date or None."""
    base = datetime.datetime(int(year), 1, 1) if year else None
    settings = {"PREFER_DATES_FROM": "future"}
    if base:
        settings["RELATIVE_BASE"] = base
    parsed = dateparser.parse(raw, settings=settings)
    return parsed.date() if parsed else None


def is_schedule_line(line):
    """True for short lines that look like a schedule entry rather than a prose sentence."""
    return len(line.strip()) <= MAX_LINE and not PROSE.search(line)


def _title(line, raw_date):
    """The line with the matched date removed and tidied, as an event title.

    Drops a leading week number / weekday column ('11 W EXAM 1' -> 'EXAM 1') and leftover
    punctuation such as ', ,' where the date used to be.
    """
    title = re.sub(r"\s+", " ", line.replace(raw_date, " "))
    title = re.sub(r"(?:\s*[,;]){2,}", ",", title).strip(" -–:|,.;()")
    title = LEADING_NOISE.sub("", title).strip(" -–:|,.;()")
    return title[:90] or "Untitled"


def _join_wrapped_dates(lines):
    """Re-attach a date that PDF text wrapping pushed onto its own short line.

    'Reflection paper is due' followed by 'Wednesday, November 6th.' becomes one line.
    """
    out = []
    for line in lines:
        bare = DATE.search(line) and len(line.strip()) <= 40 and not HINT.search(line)
        if bare and out and HINT.search(out[-1]) and not DATE.search(out[-1]):
            out[-1] = f"{out[-1].rstrip()} {line.strip()}"
        else:
            out.append(line)
    return out


def extract_events(text, year):
    """Return a sorted list of {'date': 'YYYY-MM-DD', 'title', 'kind'} for dated, relevant lines."""
    seen, events = set(), []
    for line in _join_wrapped_dates(text.splitlines()):
        kind = classify(line) if HINT.search(line) and is_schedule_line(line) else None
        if not kind:
            continue
        for m in DATE.finditer(line):
            parsed = parse_date(m.group(1), year)
            key = (parsed, line.strip()[:110])
            if parsed and key not in seen:
                seen.add(key)
                events.append({"date": parsed.isoformat(), "title": _title(line, m.group(1)), "kind": kind})
    return sorted(events, key=lambda e: (e["date"], e["title"]))
