# Syllabus Reader

[![CI](https://github.com/Philip1575/Sylabus-Web-App/actions/workflows/ci.yml/badge.svg)](https://github.com/Philip1575/Sylabus-Web-App/actions/workflows/ci.yml)

Drag and drop your course syllabi (PDF or Word) and get:

1. **A dashboard** of every exam and due date across your courses, in date order.
2. **Two separate `.ics` files** you can import into Google Calendar:
   * *Class dates and exams*
   * *Assignments* (optional: skip it if you don't want the clutter)
3. **Busy-week warnings** on the dashboard: weeks with 3+ deadlines or 2+ exams across all courses.
4. **A review screen** where you can correct anything the reader got wrong. Grading weights in particular
   are read correctly for about two thirds of the 15 real syllabi we tested (the rest give no percentages
   or use unusual layouts), so checking them is part of the flow.

There is **no AI** in the parsing: it is plain Python (`pdfplumber`, `python-docx`, regular expressions and
`dateparser`). Files are parsed from a temporary file that is deleted right away; nothing is stored on the server.

Course project for OPAN 3244 (Georgetown, Fall 2026). Investigation notebook:
[`investigation/Syllabus_Reader_Investigation.ipynb`](investigation/Syllabus_Reader_Investigation.ipynb).
Architecture: [`docs/data-flow-diagram.png`](docs/data-flow-diagram.png).

## Screenshots

| Upload | Review | Dashboard |
|---|---|---|
| ![Upload](docs/screenshots/landing.png) | ![Review](docs/screenshots/review.png) | ![Dashboard](docs/screenshots/dashboard.png) |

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

## Run locally

Requires Python 3.10+ (3.12 recommended).

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows (PowerShell): .venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt    # use requirements-dev.txt instead if you want to run tests/lint

# 3. Environment variables (optional locally; a random key is used if SECRET_KEY is unset)
cp .env.example .env               # Windows: copy .env.example .env
# edit .env and set SECRET_KEY, e.g. python -c "import secrets; print(secrets.token_hex(32))"

# 4. Start the app
flask --app wsgi run --debug       # http://127.0.0.1:5000
```

`flask run` works without `--app wsgi` too, because the app is also found automatically via `wsgi.py`.

| Variable | Purpose | Default |
|---|---|---|
| `SECRET_KEY` | signs CSRF tokens; **required in production** | random per start |
| `MAX_UPLOAD_MB` | largest single syllabus accepted | `10` |

`.env` is git-ignored; never commit real secrets.

## Test

```bash
python -m pytest --cov=syllabus_reader --cov-report=term-missing
ruff check .        # lint (also runs in CI)
```

Tests are offline and build their sample syllabi in memory. GitHub Actions runs them on every push and pull request.

## Deploy publicly (Render, free)

`render.yaml` is a Render blueprint, so there is almost nothing to configure by hand.

1. Merge the code to `main` on GitHub.
2. Sign up at <https://render.com> with **GitHub** and authorize access to this repository.
3. Click **New +** > **Blueprint**, pick `Sylabus-Web-App`, and click **Connect**.
4. Render reads `render.yaml` and shows one web service, `syllabus-reader`. Click **Apply** (no card needed on the free plan).
5. Wait for the first build (a few minutes). Your URL will be `https://syllabus-reader-xxxx.onrender.com`.

What the blueprint sets: build `pip install -r requirements.txt`, start `gunicorn wsgi:app --workers 2 --timeout 120`,
health check `/healthz`, Python 3.12.7, and a generated `SECRET_KEY`. Pushes to `main` redeploy automatically.

Doing it by hand instead (**New +** > **Web Service**): runtime Python 3, build command
`pip install -r requirements.txt`, start command `gunicorn wsgi:app --workers 2 --timeout 120`, free instance type,
and add an environment variable `SECRET_KEY` set to a long random string.

**Free-tier caveats**

* The service sleeps after ~15 minutes without traffic; the first visit afterward takes about a minute to wake up.
  Open the site before presenting.
* The filesystem is ephemeral, but this app is stateless: uploads are parsed from a temp file that is deleted
  immediately, and results travel in the browser form, so nothing is lost on restart and there is no database or
  disk to configure.
* The `SECRET_KEY` must be the same across workers (the blueprint guarantees this); if it changed between
  requests, the review/dashboard forms would fail CSRF checks.

### Fallback: PythonAnywhere (free)

1. Create a free account at <https://www.pythonanywhere.com> and open a **Bash console**.
2. `git clone https://github.com/Philip1575/Sylabus-Web-App && cd Sylabus-Web-App`
3. `mkvirtualenv --python=python3.12 syllabus && pip install -r requirements.txt`
4. **Web** tab > **Add a new web app** > **Manual configuration** > Python 3.12.
5. Set **Virtualenv** to `/home/<you>/.virtualenvs/syllabus` and **Source code** to the cloned folder.
6. Open the WSGI configuration file and replace its contents with:
   ```python
   import sys
   sys.path.insert(0, "/home/<you>/Sylabus-Web-App")
   import os
   os.environ["SECRET_KEY"] = "paste-a-long-random-string"
   from wsgi import app as application
   ```
7. Click **Reload**. The site is at `https://<you>.pythonanywhere.com`. After later `git pull`s, click Reload again.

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

Built by Philip Szczechowicz with assistance from Claude Code (Anthropic). As the course requires, AI-assisted files cite
the session in a comment at the top of the file.