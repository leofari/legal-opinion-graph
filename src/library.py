"""Storage for the local opinion library, separate from research workflows."""
from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3
import subprocess
import sys

MAX_PDF_BYTES = 32 * 1024 * 1024
MAX_TEXT_CHARS = 400_000


class Library:
    def __init__(self, data_dir):
        data_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.path = data_dir / "library.sqlite3"
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS opinions (
                id TEXT PRIMARY KEY, filename TEXT NOT NULL, size INTEGER NOT NULL,
                imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, pdf BLOB NOT NULL,
                text TEXT NOT NULL, text_status TEXT NOT NULL
            )""")

    def list(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute("""
                SELECT id, filename, size, imported_at, text_status FROM opinions
                ORDER BY imported_at DESC, id
            """)]

    def add(self, filename, pdf):
        if not pdf.startswith(b"%PDF-"):
            raise ValueError("Choose a file with a PDF header.")
        filename = Path(filename.replace("\\", "/")).name.strip()[:240] or "Opinion.pdf"
        item_id = hashlib.sha256(pdf).hexdigest()
        with closing(sqlite3.connect(self.path)) as db:
            existing = db.execute("SELECT 1 FROM opinions WHERE id = ?", (item_id,)).fetchone()
        if existing:
            return item_id, False
        text, status = preview_text(pdf)
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("""
                INSERT OR IGNORE INTO opinions (id, filename, size, pdf, text, text_status)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (item_id, filename, len(pdf), pdf, text, status))
            return item_id, cursor.rowcount == 1

    def pdf(self, item_id):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT pdf FROM opinions WHERE id = ?", (item_id,)).fetchone()
        return row[0] if row else None

    def text(self, item_id):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT text, text_status FROM opinions WHERE id = ?", (item_id,)).fetchone()
        return dict(text=row[0], status=row[1]) if row else None


def preview_text(pdf):
    """Read an optional text layer with a time and output limit."""
    if not PDF_READER_AVAILABLE:
        return "", "reader_unavailable"
    try:
        result = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("pdf_text.py")), str(MAX_TEXT_CHARS)],
            input=pdf, capture_output=True, timeout=12, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "", "unreadable"
    if result.returncode != 0:
        return "", {2: "protected", 3: "empty"}.get(result.returncode, "unreadable")
    content = result.stdout.decode("utf-8")
    return content, "truncated" if len(content) == MAX_TEXT_CHARS else "available"


from importlib.util import find_spec

PDF_READER_AVAILABLE = find_spec("pypdf") is not None
