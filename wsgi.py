"""Entry point for gunicorn / Render: `gunicorn wsgi:app`."""
from syllabus_reader import create_app

app = create_app()
