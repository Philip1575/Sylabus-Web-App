"""Syllabus Reader: a no-AI Flask app that turns syllabi into a dashboard and calendar files."""
from flask import Flask
from flask_wtf.csrf import CSRFProtect

from .config import Config

csrf = CSRFProtect()


def create_app(config=None):
    """Application factory. `config` (dict) overrides Config values, e.g. in tests."""
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(config or {})
    csrf.init_app(app)

    from .web import bp
    app.register_blueprint(bp)

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        resp.headers.setdefault("Cache-Control", "no-store")  # uploaded data should never be cached
        return resp

    return app
