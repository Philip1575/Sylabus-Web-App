"""End-to-end tests of the Flask routes. AI assistance: written with Claude Code (Anthropic), https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC"""
import io
import json

from syllabus_reader import create_app


def upload(client, name, data):
    return client.post("/review", data={"syllabi": (io.BytesIO(data), name)}, content_type="multipart/form-data")


def test_pages_load(client):
    assert client.get("/").status_code == 200
    assert client.get("/healthz").json == {"status": "ok"}


def test_security_headers(client):
    resp = client.get("/")
    assert resp.headers["X-Content-Type-Options"] == "nosniff" and resp.headers["Cache-Control"] == "no-store"


def test_upload_shows_review(client, syllabus_docx_bytes):
    resp = upload(client, "finance.docx", syllabus_docx_bytes)
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200 and "FINC 2101" in html and "Midterm Exam" in html


def test_upload_rejects_wrong_type_and_empty(client):
    assert upload(client, "notes.txt", b"hi").status_code == 400
    assert client.post("/review", data={}).status_code == 400
    assert upload(client, "bad.pdf", b"not a pdf").status_code == 400


def test_filename_is_escaped(client):
    html = upload(client, "<script>x</script>.txt", b"hi").get_data(as_text=True)
    assert "<script>x" not in html


def test_dashboard_and_downloads(client):
    payload = json.dumps({"courses": [{"code": "A 1000", "events": [
        {"date": "2025-09-30", "title": "Midterm", "kind": "exam"},
        {"date": "2025-10-01", "title": "Essay <b>due</b>", "kind": "assignment"}]}]})
    dash = client.post("/dashboard", data={"payload": payload}).get_data(as_text=True)
    assert "Midterm" in dash and "<b>due</b>" not in dash
    for kind, expected in (("exam", b"Midterm"), ("assignment", b"Essay")):
        resp = client.post(f"/download/{kind}.ics", data={"payload": payload})
        assert resp.status_code == 200 and resp.mimetype == "text/calendar" and expected in resp.data
    assert client.post("/download/other.ics", data={"payload": payload}).status_code == 404
    assert client.post("/download/exam.ics", data={"payload": "nope"}).status_code == 400
    assert client.post("/dashboard", data={"payload": "nope"}).status_code == 400


def test_csrf_enforced_by_default():
    app = create_app({"TESTING": True})
    assert app.test_client().post("/dashboard", data={"payload": "{}"}).status_code == 400


def test_review_explains_when_no_dates_found(client):
    import docx
    buffer = io.BytesIO()
    document = docx.Document()
    document.add_paragraph("ABCD 1000 Intro, Fall 2025. See Canvas for everything.")
    document.save(buffer)
    html = upload(client, "empty.docx", buffer.getvalue()).get_data(as_text=True)
    assert "No exam or due dates were found" in html
