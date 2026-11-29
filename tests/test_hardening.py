"""Upload hardening tests. AI assistance: written with Claude Code (Anthropic), https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC"""
import pytest

from syllabus_reader.parsing import UnsupportedFileError, read_text


def test_wrong_magic_bytes_rejected(tmp_path):
    fake = tmp_path / "evil.pdf"
    fake.write_bytes(b"MZ\x90\x00 this is an executable renamed to .pdf")
    with pytest.raises(UnsupportedFileError, match="not a real PDF"):
        read_text(fake)


def test_docx_must_be_zip(tmp_path):
    fake = tmp_path / "notes.docx"
    fake.write_bytes(b"plain text pretending to be Word")
    with pytest.raises(UnsupportedFileError):
        read_text(fake)


def test_upload_route_rejects_disguised_file(client):
    import io
    data = {"syllabi": (io.BytesIO(b"<html>"), "a.pdf")}
    resp = client.post("/review", data=data, content_type="multipart/form-data")
    assert resp.status_code == 400 and "could not be read" in resp.get_data(as_text=True)
