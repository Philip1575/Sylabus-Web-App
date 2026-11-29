"""Build the two Google-Calendar-importable .ics files.

* class dates/exams file: weekly class meetings (recurring) plus events of kind 'exam'
* assignments file (optional for the user): events of kind 'assignment'

All events are all-day. UIDs are deterministic so re-importing updates instead of duplicating.

AI assistance: written with help from Claude Code (Anthropic),
https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC
"""
import datetime
import hashlib

from icalendar import Alarm, Calendar, Event

from .models import DAY_CODES, flatten_events

FILES = {
    "exam": ("class_dates_and_exams.ics", "Class dates and exams"),
    "assignment": ("assignments.ics", "Assignments"),
}


def _meeting_event(course, meeting):
    """A weekly recurring (floating-time) event for a course's class meetings."""
    first = datetime.date.fromisoformat(meeting["first"])
    wanted = {DAY_CODES.index(d) for d in meeting["days"]}
    while first.weekday() not in wanted:  # DTSTART must itself be a meeting day
        first += datetime.timedelta(days=1)
    start = datetime.time.fromisoformat(meeting["start"])
    end = datetime.time.fromisoformat(meeting["end"])
    last = datetime.date.fromisoformat(meeting["last"])
    event = Event()
    event.add("summary", f"{course['label']}: Class")
    event.add("dtstart", datetime.datetime.combine(first, start))
    event.add("dtend", datetime.datetime.combine(first, end))
    event.add("dtstamp", datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc))
    event.add("rrule", {"freq": "weekly", "byday": meeting["days"],
                        "until": datetime.datetime.combine(last, end)})
    digest = hashlib.sha1(f"{course['label']}|class|{meeting['first']}|{meeting['days']}".encode()).hexdigest()[:16]
    event.add("uid", f"{digest}@syllabus-reader")
    return event


REMINDER_CHOICES = (0, 1, 3, 7)  # days before; 0 = no reminder
ALARM_HOUR = 9  # all-day events start at 00:00, so alarms are set to 9 AM on the reminder day


def _add_alarm(event, days_before):
    """Attach a display reminder `days_before` days ahead at 9 AM (relative to the all-day start)."""
    alarm = Alarm()
    alarm.add("action", "DISPLAY")
    alarm.add("description", event["summary"])
    alarm.add("trigger", -datetime.timedelta(days=days_before) + datetime.timedelta(hours=ALARM_HOUR))
    event.add_component(alarm)


def build_ics(payload, kind, reminder_days=0):
    """Return (filename, bytes) of an .ics calendar holding the included events of `kind`.

    `reminder_days` (one of REMINDER_CHOICES) adds a reminder that many days before each due date/exam.
    """
    filename, title = FILES[kind]
    cal = Calendar()
    cal.add("prodid", "-//Syllabus Reader//EN")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", title)
    if kind == "exam":  # the class-dates file also carries the weekly class meetings
        for course in payload["courses"]:
            if course["meeting"]:
                cal.add_component(_meeting_event(course, course["meeting"]))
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
        if reminder_days in REMINDER_CHOICES and reminder_days:
            _add_alarm(event, reminder_days)
        cal.add_component(event)
    return filename, cal.to_ical()
