# Syllabus Reader

Drag and drop your course syllabi (PDF or Word) and get:

1. **A dashboard** of every exam and due date across your courses, in date order.
2. **Two separate `.ics` files** you can import into Google Calendar:
   * *Class dates and exams*
   * *Assignments* (optional: skip it if you don't want the clutter)
3. **Busy-week warnings** on the dashboard: weeks with 3+ deadlines or 2+ exams across all courses.
4. **A review screen** where you can correct anything the reader got wrong. Grading weights in particular
   are only detected correctly for roughly 40% of syllabi, so fixing them is part of the flow.

There is **no AI** in the parsing: it is plain Python (`pdfplumber`, `python-docx`, regular expressions and
`dateparser`). Files are parsed from a temporary file that is deleted right away; nothing is stored on the server.

Course project for OPAN 3244 (Georgetown, Fall 2026). Investigation notebook:
[`investigation/Syllabus_Reader_Investigation.ipynb`](investigation/Syllabus_Reader_Investigation.ipynb).
Architecture: [`docs/code-floor-plan.png`](docs/code-floor-plan.png).

## How it works

```
upload -> /review  (parse each file, show editable results)
       -> /dashboard  (submit corrected JSON, show timeline + grading bars)
       -> /download/exam.ics | /download/assignment.ics
```

| Module | Job |
|---|---|
| `syllabus_reader/parsing/readers.py` | PDF/DOCX to text |
| `syllabus_reader/parsing/course.py` | course code, term, emails |
| `syllabus_reader/parsing/grading.py` | grading weights (several strategies, picks the one closest to 100%) |
| `syllabus_reader/parsing/dates.py` | dated exams and assignments |
| `syllabus_reader/parsing/meetings.py` | weekly class meeting days and times |
| `syllabus_reader/models.py` | validates the data the review form sends back |
| `syllabus_reader/calendar_export.py` | builds the two `.ics` files |
| `syllabus_reader/insights.py` | busy-week detection for the dashboard |
| `syllabus_reader/web.py` | Flask routes |

## Setup

Requires Python 3.10+.

```bash
# 1. Create and activate a virtual environment (Anaconda)
conda create -n syllabus-reader python=3.12 -y
conda activate syllabus-reader

# 2. Install dependencies
pip install -r requirements-dev.txt

# 3. Environment variables
cp .env.example .env        # Windows: copy .env.example .env
# edit .env and set SECRET_KEY, e.g. python -c "import secrets; print(secrets.token_hex(32))"
```

| Variable | Purpose | Default |
|---|---|---|
| `SECRET_KEY` | signs CSRF tokens; **required in production** | random per start |
| `MAX_UPLOAD_MB` | largest single syllabus accepted | `10` |

`.env` is git-ignored; never commit real secrets.

## Run

```bash
flask --app wsgi run --debug      # http://127.0.0.1:5000
```

## Test

```bash
python -m pytest
ruff check .        # lint (also runs in CI)
```

Tests are offline and build their sample syllabi in memory. GitHub Actions runs them on every push and pull request.

## Deploy on Render

`render.yaml` is a Render blueprint: create a new *Blueprint* from this repo and Render will build it, generate a
`SECRET_KEY`, and use `/healthz` as the health check. The start command is `gunicorn wsgi:app`.

## Security notes

* Secrets only come from environment variables / `.env`.
* CSRF protection on every POST (Flask-WTF); Jinja auto-escapes everything shown, including file names and syllabus text.
* Only `.pdf`/`.docx` accepted (extension and file signature must match), size- and page-limited, file names sanitised, temp files always removed, responses `no-store`.
* No accounts, database, or cookies: the app is stateless.

## Known limitations

* Syllabi are free-form, so lines like "the exam on ___ will..." can produce noisy events. Delete them on the review screen.
* Scanned (image-only) PDFs have no text to read.
* Due dates and exams are all-day events (optional reminders 1, 3 or 7 days ahead at 9 AM). Weekly class meetings are detected for roughly half of syllabi, and semester start/end dates are rough defaults you can edit on the review screen.

## Credits and AI use

Built by Philip and Eddie with assistance from Claude Code (Anthropic). As the course requires, AI-assisted files cite
the session in a comment at the top of the file.
