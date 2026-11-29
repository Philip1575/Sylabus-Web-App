"""Tests for the sample-syllabus demo and error pages. AI assistance: written with Claude Code (Anthropic), https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC"""


def test_demo_shows_review_with_sample_data(client):
    html = client.post("/demo").get_data(as_text=True)
    assert "DEMO 1010" in html and "Midterm Exam" in html and "data-meeting" in html


def test_friendly_404(client):
    resp = client.get("/nope")
    assert resp.status_code == 404 and "Page not found" in resp.get_data(as_text=True)


def test_oversized_upload_message():
    from syllabus_reader import create_app
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False, "MAX_CONTENT_LENGTH": 10})
    resp = app.test_client().post("/review", data={"x": "y" * 100})
    assert resp.status_code == 413 and "too large" in resp.get_data(as_text=True)
