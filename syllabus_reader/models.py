"""Validation of the review-screen payload (everything the user can edit).

The app is stateless: the browser sends the (possibly user-corrected) data back as JSON and
this module turns it into clean, bounded values before it is shown or exported. Nothing is stored.

AI assistance: written with help from Claude Code (Anthropic),
https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC
"""
import datetime
import json

KINDS = ("exam", "assignment")
MAX_COURSES, MAX_EVENTS, MAX_GRADES, MAX_TEXT = 30, 300, 40, 120


class PayloadError(ValueError):
    """Raised when submitted data is not valid JSON of the expected shape."""


def _text(value, limit=MAX_TEXT):
    return str(value or "").strip()[:limit]


def _event(raw):
    try:
        day = datetime.date.fromisoformat(_text(raw.get("date"), 10))
    except ValueError:
        return None  # rows with a missing/invalid date are dropped
    kind = raw.get("kind") if raw.get("kind") in KINDS else "assignment"
    return {"date": day.isoformat(), "title": _text(raw.get("title")) or "Untitled", "kind": kind,
            "include": bool(raw.get("include", True))}


def _grade(raw):
    try:
        weight = float(raw.get("weight"))
    except (TypeError, ValueError):
        return None
    label = _text(raw.get("label"))
    return {"label": label, "weight": round(weight, 2)} if label and 0 <= weight <= 100 else None


DAY_CODES = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")


def _clock(value):
    try:
        return datetime.time.fromisoformat(_text(value, 5)).strftime("%H:%M")
    except ValueError:
        return ""


def _day(value):
    try:
        return datetime.date.fromisoformat(_text(value, 10)).isoformat()
    except ValueError:
        return ""


def _meeting(raw):
    """A weekly meeting is only kept when days, times and a date range are all valid."""
    raw = raw if isinstance(raw, dict) else {}
    days = [d for d in DAY_CODES if d in (raw.get("days") or [])] if isinstance(raw.get("days"), list) else []
    meeting = {"days": days, "start": _clock(raw.get("start")), "end": _clock(raw.get("end")),
               "first": _day(raw.get("first")), "last": _day(raw.get("last"))}
    valid = (days and meeting["start"] and meeting["end"] and meeting["start"] < meeting["end"]
             and meeting["first"] and meeting["last"] and meeting["first"] <= meeting["last"])
    return meeting if valid else None


def _items(raw_list, convert, limit):
    """Convert up to `limit` dict items, dropping invalid ones; non-lists give []."""
    if not _all_dicts(raw_list):
        return []
    return [item for item in map(convert, raw_list[:limit]) if item]


def _all_dicts(items):
    return isinstance(items, list) and all(isinstance(i, dict) for i in items)


def _course(raw):
    code = _text(raw.get("code"), 20)
    events = _items(raw.get("events"), _event, MAX_EVENTS)
    grading = _items(raw.get("grading"), _grade, MAX_GRADES)
    return {"code": code, "name": _text(raw.get("name")), "term": _text(raw.get("term"), 20),
            "label": code or _text(raw.get("name")) or "Course", "grading": grading, "events": events,
            "meeting": _meeting(raw.get("meeting")),
            "grading_total": round(sum(g["weight"] for g in grading), 2)}


def parse_payload(raw_json):
    """Parse and validate the JSON string from the review form. Returns {'courses': [...]}."""
    try:
        data = json.loads(raw_json or "")
    except (TypeError, ValueError) as exc:
        raise PayloadError("Could not read the submitted data.") from exc
    courses = data.get("courses") if isinstance(data, dict) else None
    if not _all_dicts(courses) or not courses:
        raise PayloadError("No courses were submitted.")
    return {"courses": [_course(c) for c in courses[:MAX_COURSES]]}


def flatten_events(payload, include_only=True):
    """All events across courses, sorted by date, each tagged with its course label."""
    rows = [{**e, "course": c["label"]} for c in payload["courses"] for e in c["events"]
            if e["include"] or not include_only]
    return sorted(rows, key=lambda e: (e["date"], e["course"], e["title"]))
