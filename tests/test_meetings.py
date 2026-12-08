"""Tests for class meeting detection and recurring .ics events. AI assistance: written with Claude Code (Anthropic), https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC"""
import json

import pytest
from icalendar import Calendar

from syllabus_reader.calendar_export import build_ics
from syllabus_reader.models import parse_payload
from syllabus_reader.parsing.meetings import extract_meeting, term_dates


@pytest.mark.parametrize("text,days,start,end", [
    ("Class meets Tuesdays and Thursdays, 2:00-3:15 PM", ["TU", "TH"], "14:00", "15:15"),
    ("Time: Mon/Wed 9:30 am - 10:45 am", ["MO", "WE"], "09:30", "10:45"),
    ("Lecture: Friday 12 - 1 pm", ["FR"], "12:00", "13:00"),
])
def test_extract_meeting(text, days, start, end):
    assert extract_meeting(text) == {"days": days, "start": start, "end": end}


def test_no_meeting_found():
    assert extract_meeting("Office hours by appointment") is None


def test_term_dates():
    assert term_dates("Fall 2025", 2025) == ("2025-08-25", "2025-12-12")
    assert term_dates("", 2025) == ("", "")


def make_payload(**meeting):
    base = {"days": ["TU", "TH"], "start": "14:00", "end": "15:15", "first": "2025-09-01", "last": "2025-12-12"}
    return json.dumps({"courses": [{"code": "FINC 2101", "meeting": {**base, **meeting}, "events": []}]})


def test_meeting_becomes_weekly_recurring_event():
    _, data = build_ics(parse_payload(make_payload()), "exam")
    event = Calendar.from_ical(data).walk("VEVENT")[0]
    assert event["dtstart"].dt.isoformat() == "2025-09-02T14:00:00"  # Mon Sep 1 -> first Tuesday
    assert event["rrule"]["FREQ"] == ["WEEKLY"] and event["rrule"]["BYDAY"] == ["TU", "TH"]


@pytest.mark.parametrize("bad", [{"days": []}, {"start": "16:00"}, {"first": "nope"}, {"last": "2025-08-01"}])
def test_invalid_meeting_is_dropped(bad):
    assert parse_payload(make_payload(**bad))["courses"][0]["meeting"] is None
    assert b"RRULE" not in build_ics(parse_payload(make_payload(**bad)), "exam")[1]


def test_assignments_file_has_no_meetings():
    assert b"RRULE" not in build_ics(parse_payload(make_payload()), "assignment")[1]


def test_meeting_pm_inferred_for_start_time():
    assert extract_meeting("Tuesday/Thursday,11:00-12:15pm|Classroom: Maguire")["start"] == "11:00"


def test_meeting_letter_codes_without_meridiem():
    got = extract_meeting("Class: MW, 5:00-6:15, Rm. 155")
    assert got == {"days": ["MO", "WE"], "start": "17:00", "end": "18:15"}
