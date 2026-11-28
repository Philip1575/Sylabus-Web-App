"""Shared fixtures. AI assistance: written with Claude Code (Anthropic), https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC"""
import io

import docx
import pytest

from syllabus_reader import create_app

SYLLABUS_LINES = [
    "FINC 2101 Corporate Finance",
    "Fall 2025",
    "Instructor: prof@example.edu",
    "Grading",
    "Homework 20%",
    "Midterm Exam 30%",
    "Final Exam 40%",
    "Participation 10%",
    "Schedule",
    "Sep 30 Midterm exam",
    "Oct 14 Homework 3 due",
    "Dec 12 Final exam",
]


@pytest.fixture
def syllabus_docx_bytes():
    """A small in-memory DOCX syllabus (no network, no files on disk)."""
    document = docx.Document()
    for line in SYLLABUS_LINES:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False})
    return app.test_client()
