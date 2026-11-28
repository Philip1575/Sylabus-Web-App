"""Tests for payload validation and .ics export. AI assistance: written with Claude Code (Anthropic), https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC"""
import json

import pytest
from icalendar import Calendar

from syllabus_reader.calendar_export import build_ics
from syllabus_reader.models import PayloadError, flatten_events, parse_payload

PAYLOAD = {"courses": [{"code": "FINC 2101", "name": "Finance", "term": "Fall 2025",
    "grading": [{"label": "Exam", "weight": "60"}, {"label": "HW", "weight": 40}, {"label": "bad", "weight": "x"}],
    "events": [
        {"date": "2025-09-30", "title": "Midterm", "kind": "exam", "include": True},
        {"date": "2025-10-14", "title": "HW 3", "kind": "assignment", "include": True},
        {"date": "2025-10-20", "title": "Skipped", "kind": "assignment", "include": False},
        {"date": "garbage", "title": "No date", "kind": "exam"}]}]}


def parsed():
    return parse_payload(json.dumps(PAYLOAD))


def test_parse_payload_cleans_data():
    course = parsed()["courses"][0]
    assert course["grading_total"] == 100 and len(course["events"]) == 3  # bad weight and bad date dropped
    assert course["label"] == "FINC 2101"


@pytest.mark.parametrize("raw", [None, "", "not json", "[]", '{"courses": []}', '{"courses": [1]}'])
def test_parse_payload_rejects_bad_input(raw):
    with pytest.raises(PayloadError):
        parse_payload(raw)


def test_flatten_excludes_unchecked():
    assert [e["title"] for e in flatten_events(parsed())] == ["Midterm", "HW 3"]


@pytest.mark.parametrize("kind,summary", [("exam", "FINC 2101: Midterm"), ("assignment", "FINC 2101: HW 3")])
def test_ics_contains_only_requested_kind(kind, summary):
    filename, data = build_ics(parsed(), kind)
    events = [c for c in Calendar.from_ical(data).walk("VEVENT")]
    assert len(events) == 1 and str(events[0]["summary"]) == summary
    assert events[0]["dtstart"].dt.isoformat() in ("2025-09-30", "2025-10-14")
    assert filename.endswith(".ics")


def test_ics_uids_are_stable():
    assert build_ics(parsed(), "exam")[1] == build_ics(parsed(), "exam")[1]
