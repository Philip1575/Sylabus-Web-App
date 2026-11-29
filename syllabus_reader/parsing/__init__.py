"""Rule-based syllabus parsing: file -> text -> course info, grading weights and dated events."""
from pathlib import Path

from .course import extract_course_info, guess_year, term_year
from .dates import extract_events
from .grading import extract_grading
from .meetings import extract_meeting, term_dates
from .readers import SUPPORTED_SUFFIXES, UnsupportedFileError, read_text

__all__ = ["analyze", "read_text", "UnsupportedFileError", "SUPPORTED_SUFFIXES"]

DEFAULT_YEAR = 2026


def analyze(path, display_name=None):
    """Parse one syllabus file into the course dict used by the review screen.

    Returns {'file', 'code', 'name', 'term', 'emails', 'grading': [{'label','weight'}],
    'grading_ok', 'grading_method', 'meeting': {'days','start','end','first','last'},
    'events': [{'date','title','kind','include'}]}.
    """
    name = display_name or Path(path).name
    text = read_text(path)
    info = extract_course_info(text, name)
    rows, method, ok = extract_grading(text, path)
    year = term_year(info["term"], guess_year(text, DEFAULT_YEAR))
    events = extract_events(text, year)
    meeting = extract_meeting(text) or {"days": [], "start": "", "end": ""}
    meeting["first"], meeting["last"] = term_dates(info["term"], year)
    return {
        "file": name,
        "code": info["code"] or "",
        "name": Path(name).stem[:60],
        "term": info["term"] or "",
        "emails": info["emails"],
        "grading": [{"label": label, "weight": weight} for label, weight in rows],
        "grading_ok": ok,
        "grading_method": method,
        "meeting": meeting,
        "events": [{**e, "include": True} for e in events],
    }
