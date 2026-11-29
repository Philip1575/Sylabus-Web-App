"""Extract basic course information (code, term, instructor emails) from syllabus text.

AI assistance: ported from the investigation notebook with help from Claude Code (Anthropic),
https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC
"""
import re
from pathlib import Path

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
COURSE = re.compile(r"\b([A-Z]{2,5})[\s-]?(\d{4})\b")
TERM = re.compile(r"\b(Spring|Summer|Fall|Winter)\s+(20\d{2})\b")


def extract_course_info(text, filename=""):
    """Return {'code', 'term', 'emails'} found in the syllabus text (None when not found).

    The course code is searched only in the first 1500 characters (the header); the term
    falls back to the file name, e.g. 'Finance 2101 - Fall 2025.pdf'.
    """
    course = COURSE.search(text[:1500])
    term = TERM.search(text[:1500]) or TERM.search(text) or TERM.search(Path(filename).name)
    emails = list(dict.fromkeys(EMAIL.findall(text)))
    return {
        "code": " ".join(course.groups()) if course else None,
        "term": " ".join(term.groups()) if term else None,
        "emails": emails[:3],
    }


def term_year(term, default=None):
    """Return the year in a term string like 'Fall 2025' (or `default`)."""
    return int(term.split()[-1]) if term else default


def guess_year(text, default=None):
    """Most frequent 4-digit year (2000-2099) mentioned in the text; used when no term is printed."""
    years = re.findall(r"\b(20\d{2})\b", text)
    return int(max(set(years), key=years.count)) if years else default
