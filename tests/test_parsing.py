"""Unit tests for the rule-based parsers. AI assistance: written with Claude Code (Anthropic), https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC"""
import pytest

from syllabus_reader.parsing import UnsupportedFileError, analyze, read_text
from syllabus_reader.parsing.course import extract_course_info, guess_year
from syllabus_reader.parsing.dates import classify, extract_events, parse_date
from syllabus_reader.parsing.grading import extract_grading, resolve_nesting

from .conftest import SYLLABUS_LINES

TEXT = "\n".join(SYLLABUS_LINES)


def test_course_info():
    info = extract_course_info(TEXT, "x.pdf")
    assert info == {"code": "FINC 2101", "term": "Fall 2025", "emails": ["prof@example.edu"]}


def test_term_falls_back_to_filename():
    assert extract_course_info("no term here", "Course - Spring 2026.pdf")["term"] == "Spring 2026"


def test_guess_year():
    assert guess_year("due 2024, 2024 and 2023") == 2024
    assert guess_year("nothing", default=1999) == 1999


def test_grading_sums_to_100():
    rows, method, ok = extract_grading(TEXT)
    assert ok and sum(w for _, w in rows) == 100
    assert ("Midterm Exam", 30.0) in rows


def test_grading_missing_is_flagged():
    assert extract_grading("No percentages anywhere") == ([], "none", False)


def test_nested_weights_resolved():
    rows = [("Exams", 60.0), ("Midterm", 25.0), ("Final", 35.0), ("Homework", 40.0)]
    leaf, nested = resolve_nesting(rows)
    assert nested and sum(w for _, w in leaf) == 100 and ("Exams", 60.0) not in leaf


@pytest.mark.parametrize("line,kind", [("Midterm exam", "exam"), ("Paper due", "assignment"), ("Lecture", None)])
def test_classify(line, kind):
    assert classify(line) == kind


def test_parse_date_uses_given_year():
    assert parse_date("Sep 30", 2025).isoformat() == "2025-09-30"
    assert parse_date("not a date", 2025) is None


def test_extract_events():
    events = extract_events(TEXT, 2025)
    assert [(e["date"], e["kind"]) for e in events] == [
        ("2025-09-30", "exam"), ("2025-10-14", "assignment"), ("2025-12-12", "exam")]
    assert events[0]["title"] == "Midterm exam"


def test_read_docx_and_analyze(tmp_path, syllabus_docx_bytes):
    path = tmp_path / "syl.docx"
    path.write_bytes(syllabus_docx_bytes)
    assert "Midterm Exam 30%" in read_text(path)
    course = analyze(path)
    assert course["code"] == "FINC 2101" and course["grading_ok"] and len(course["events"]) == 3


def test_unsupported_and_corrupt_files(tmp_path):
    with pytest.raises(UnsupportedFileError):
        read_text(tmp_path / "notes.txt")
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"not a pdf")
    with pytest.raises(UnsupportedFileError):
        read_text(bad)


def test_prose_sentences_are_not_events():
    text = "If you are too sick to take the makeup exam on Dec 20, ask your advisor.\nDec 16 Final exam"
    assert [e["title"] for e in extract_events(text, 2025)] == ["Final exam"]


def test_titles_drop_weekday_columns_and_stray_punctuation():
    events = extract_events("11 W Oct 1 EXAM 1: ERP Systems\nFriday, Dec 13, , Final exam", 2025)
    assert [e["title"] for e in events] == ["EXAM 1: ERP Systems", "Friday, Final exam"]


def test_grading_labels_with_slashes_digits_and_question_marks():
    text = ("Grading\nPresence/Preparation/Participation 20%\n4 Reflective Activities: 20%\n"
            "Income Student at Georgetown?: 60%")
    rows, _, ok = extract_grading(text)
    assert ok and [label for label, _ in rows][:2] == ["Presence/Preparation/Participation", "4 Reflective Activities"]


def test_grading_ignores_deadline_times_and_grade_scales():
    text = "Grading\nQuizzes 50%\nProject 50%\nDue by 11:59pm 25%\n100 94% 87"
    rows, _, ok = extract_grading(text)
    assert ok and {label for label, _ in rows} == {"Quizzes", "Project"}


def test_grading_from_points_that_total_100():
    text = ("Grade breakdown\nReading Responses 46 points\nEngagement 8 points\nMidterm 20 points\n"
            "Final Project 26 points")
    rows, method, ok = extract_grading(text)
    assert ok and method == "points-100" and sum(w for _, w in rows) == 100


def test_date_wrapped_onto_next_line_is_attached():
    events = extract_events("Reflection paper is due\nWednesday, November 6th.\nOther text", 2024)
    assert [(e["date"], e["kind"]) for e in events] == [("2024-11-06", "assignment")]


def test_grading_label_with_deadline_time_is_trimmed():
    text = "Grading\nQuiz 50%\nFilm Proposal due May 1 st at 11:59pm (50%)"
    rows, _, ok = extract_grading(text)
    assert ok and [label for label, _ in rows] == ["Quiz", "Film Proposal"]
