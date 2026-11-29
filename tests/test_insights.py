"""Tests for busy-week insight and calendar reminders. AI assistance: written with Claude Code (Anthropic), https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC"""
import json

from icalendar import Calendar

from syllabus_reader.calendar_export import build_ics
from syllabus_reader.insights import crunch_weeks
from syllabus_reader.models import flatten_events, parse_payload


def ev(date, kind="assignment"):
    return {"date": date, "title": "x", "kind": kind, "course": "A"}


def test_crunch_weeks_flags_three_items_in_a_week():
    events = [ev("2026-10-19"), ev("2026-10-21"), ev("2026-10-25"), ev("2026-10-26")]  # Mon-Sun, then next Monday
    weeks = crunch_weeks(events)
    assert len(weeks) == 1 and weeks[0]["count"] == 3 and str(weeks[0]["start"]) == "2026-10-19"


def test_two_exams_count_as_busy():
    assert len(crunch_weeks([ev("2026-10-19", "exam"), ev("2026-10-22", "exam")])) == 1


def test_quiet_semester_has_no_busy_weeks():
    assert crunch_weeks([ev("2026-10-01"), ev("2026-10-20")]) == []


MIDTERM = {"date": "2026-10-20", "title": "Midterm", "kind": "exam"}
PAYLOAD = json.dumps({"courses": [{"code": "A 1", "events": [MIDTERM]}]})


def test_reminder_adds_alarm():
    _, data = build_ics(parse_payload(PAYLOAD), "exam", reminder_days=1)
    alarm = Calendar.from_ical(data).walk("VALARM")[0]
    assert alarm["trigger"].dt.total_seconds() == -15 * 3600  # 9 AM the day before an all-day event


def test_no_reminder_by_default_and_invalid_ignored():
    assert b"VALARM" not in build_ics(parse_payload(PAYLOAD), "exam")[1]
    assert b"VALARM" not in build_ics(parse_payload(PAYLOAD), "exam", reminder_days=99)[1]


def test_dashboard_shows_busy_weeks_and_download_accepts_reminder(client):
    events = [{"date": f"2026-10-{d}", "title": f"HW {d}", "kind": "assignment"} for d in (19, 20, 21)]
    payload = json.dumps({"courses": [{"code": "A 1", "events": events}]})
    assert "busy weeks" in client.post("/dashboard", data={"payload": payload}).get_data(as_text=True)
    resp = client.post("/download/assignment.ics", data={"payload": payload, "reminder": "3"})
    assert resp.data.count(b"BEGIN:VALARM") == 3
    resp = client.post("/download/assignment.ics", data={"payload": payload, "reminder": "abc"})
    assert b"VALARM" not in resp.data
    assert flatten_events(parse_payload(payload))
