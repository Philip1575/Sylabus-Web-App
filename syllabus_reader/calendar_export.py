"""Build the two Google-Calendar-importable .ics files.

* class dates/exams file: events of kind 'exam'
* assignments file (optional for the user): events of kind 'assignment'

All events are all-day. UIDs are deterministic so re-importing updates instead of duplicating.

AI assistance: written with help from Claude Code (Anthropic),
https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC
"""
import datetime
import hashlib

from icalendar import Calendar, Event

from .models import flatten_events

FILES = {
    "exam": ("class_dates_and_exams.ics", "Class dates and exams"),
    "assignment": ("assignments.ics", "Assignments"),
}


def build_ics(payload, kind):
    """Return (filename, bytes) of an .ics calendar holding the included events of `kind`."""
    filename, title = FILES[kind]
    cal = Calendar()
    cal.add("prodid", "-//Syllabus Reader//EN")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", title)
    for item in flatten_events(payload):
        if item["kind"] != kind:
            continue
        day = datetime.date.fromisoformat(item["date"])
        event = Event()
        event.add("summary", f"{item['course']}: {item['title']}")
        event.add("dtstart", day)
        event.add("dtend", day + datetime.timedelta(days=1))
        event.add("dtstamp", datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc))
        digest = hashlib.sha1(f"{item['course']}|{item['date']}|{item['title']}".encode()).hexdigest()[:16]
        event.add("uid", f"{digest}@syllabus-reader")
        cal.add_component(event)
    return filename, cal.to_ical()
