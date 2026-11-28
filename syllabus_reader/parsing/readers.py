"""Turn an uploaded syllabus file (PDF or DOCX) into plain text.

Rule-based only: pdfplumber for PDFs, python-docx for Word files. No AI.

AI assistance: written with help from Claude Code (Anthropic),
https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC
"""
from pathlib import Path

import docx
import pdfplumber

SUPPORTED_SUFFIXES = {".pdf", ".docx"}


class UnsupportedFileError(ValueError):
    """Raised when a file is not a PDF or DOCX, or cannot be read."""


def read_text(path):
    """Return all text in a PDF or DOCX file (tables are flattened to ' | ' rows)."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise UnsupportedFileError(f"Unsupported file type: {suffix or 'none'}")
    try:
        return _read_pdf(path) if suffix == ".pdf" else _read_docx(path)
    except UnsupportedFileError:
        raise
    except Exception as exc:  # corrupt / encrypted / not really a PDF or DOCX
        raise UnsupportedFileError(f"Could not read {path.name}") from exc


def _read_pdf(path):
    with pdfplumber.open(path) as pdf:
        return "\n".join((page.extract_text() or "") for page in pdf.pages)


def _read_docx(path):
    document = docx.Document(path)
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(parts)
