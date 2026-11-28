"""Configuration read from environment variables (a local .env file in development)."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


class Config:
    """Flask settings. SECRET_KEY must be set in production (see .env.example)."""

    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)  # random per-process fallback for dev
    MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "10"))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024 * 5  # whole request: up to ~5 files
