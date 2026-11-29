"""HTTP routes: upload -> review -> dashboard -> .ics downloads.

Uploaded files are parsed from a temp file that is deleted immediately; nothing is stored server side.

AI assistance: written with help from Claude Code (Anthropic),
https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC
"""
import datetime
import os
import tempfile
from pathlib import Path

from flask import Blueprint, Response, abort, current_app, render_template, request
from werkzeug.utils import secure_filename

from .calendar_export import FILES, REMINDER_CHOICES, build_ics
from .insights import crunch_weeks
from .models import PayloadError, flatten_events, parse_payload
from .parsing import SUPPORTED_SUFFIXES, UnsupportedFileError, analyze

bp = Blueprint("web", __name__)
MAX_FILES = 10
SAMPLE_SYLLABUS = Path(__file__).parent / "samples" / "sample-syllabus.docx"


def parse_upload(storage):
    """Analyze one uploaded file. Returns (course_dict, None) or (None, error_message)."""
    filename = secure_filename(storage.filename or "") or "syllabus"
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        return None, f"{filename}: only PDF and DOCX files are supported."
    limit = current_app.config["MAX_UPLOAD_MB"] * 1024 * 1024
    fd, tmp = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(fd, "wb") as handle:
            storage.save(handle)
        if os.path.getsize(tmp) > limit:
            return None, f"{filename}: larger than {current_app.config['MAX_UPLOAD_MB']} MB."
        return analyze(tmp, display_name=filename), None
    except UnsupportedFileError:
        return None, f"{filename}: could not be read (is it a damaged or password-protected file?)."
    finally:
        os.remove(tmp)


@bp.get("/")
def index():
    """Landing page with the drag-and-drop uploader."""
    return render_template("index.html")


@bp.post("/demo")
def demo():
    """Review screen for a built-in sample syllabus, so visitors can try the app without a file."""
    course = analyze(SAMPLE_SYLLABUS, display_name="sample-syllabus.docx")
    return render_template("review.html", courses=[course], errors=[])


@bp.app_errorhandler(413)
def too_large(_error):
    """Friendly message when the whole upload exceeds MAX_CONTENT_LENGTH."""
    return render_template("index.html", errors=["That upload is too large. Try fewer or smaller files."]), 413


@bp.app_errorhandler(404)
def not_found(_error):
    """Friendly 404 page."""
    return render_template("404.html"), 404


@bp.get("/healthz")
def healthz():
    """Health check used by Render."""
    return {"status": "ok"}


@bp.post("/review")
def review():
    """Parse the uploaded syllabi and show an editable review screen."""
    files = [f for f in request.files.getlist("syllabi") if f.filename]
    if not files:
        return render_template("index.html", errors=["Choose at least one syllabus file."]), 400
    courses, errors = [], []
    for storage in files[:MAX_FILES]:
        course, error = parse_upload(storage)
        courses.append(course) if course else errors.append(error)
    if len(files) > MAX_FILES:
        errors.append(f"Only the first {MAX_FILES} files were read.")
    if not courses:
        return render_template("index.html", errors=errors), 400
    return render_template("review.html", courses=courses, errors=errors)


@bp.post("/dashboard")
def dashboard():
    """Show everything due, in date order, from the (corrected) review data."""
    try:
        payload = parse_payload(request.form.get("payload"))
    except PayloadError as exc:
        return render_template("index.html", errors=[str(exc)]), 400
    events = flatten_events(payload)
    return render_template("dashboard.html", payload=payload, events=events, files=FILES,
                           busy_weeks=crunch_weeks(events), reminders=REMINDER_CHOICES)


@bp.post("/download/<kind>.ics")
def download(kind):
    """Download one of the two calendar files (kind: 'exam' or 'assignment')."""
    if kind not in FILES:
        abort(404)
    try:
        payload = parse_payload(request.form.get("payload"))
    except PayloadError:
        abort(400)
    try:
        reminder = int(request.form.get("reminder", 0))
    except ValueError:
        reminder = 0
    filename, data = build_ics(payload, kind, reminder if reminder in REMINDER_CHOICES else 0)
    return Response(data, mimetype="text/calendar",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@bp.app_template_filter("month_name")
def month_name(iso):
    """'2026-09-14' -> 'September 2026'."""
    return datetime.date.fromisoformat(iso).strftime("%B %Y")


@bp.app_template_filter("week_range")
def week_range(start):
    """date -> 'Oct 19 – Oct 25' (pass the week's Monday)."""
    end = start + datetime.timedelta(days=6)
    return f"{start:%b} {start.day} \u2013 {end:%b} {end.day}"


@bp.app_template_filter("short_date")
def short_date(iso):
    """'2026-09-14' -> 'Mon Sep 14'."""
    day = datetime.date.fromisoformat(iso)  # avoid %-d: it is not portable to Windows
    return f"{day:%a %b} {day.day}"
