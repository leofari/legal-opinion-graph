"""Local review package and append-only researcher notes."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3

CANDIDATES = (
    ("candidate-claims.json", "Claim scope revision", "review-claims.json"),
    ("candidate-researcher.json", "Researcher review revision", "review-researcher.json"),
    ("candidate-reviewed.json", "Source-reviewed candidate", None),
    ("candidate.json", "Initial candidate", None),
)
DOWNLOADS = {
    "stage2.json", "stage3.json", "candidate.json", "candidate-reviewed.json", "review.json",
    "stage2-structural.json", "stage3-structural.json", "candidate-reviewed-structural.json",
    "candidate-reviewed-acceptance.json", "source.json", "ingestion.json",
} | {name for file, _, report in CANDIDATES for name in (
    file, file.removesuffix(".json") + "-structural.json",
    file.removesuffix(".json") + "-acceptance.json", report,
) if name is not None}
DISPOSITIONS = {"agree", "change", "defer"}


class PilotReviews:
    def __init__(self, data_dir):
        self.root = Path(data_dir) / "pilots"

    def available(self, item_id):
        return (self.root / item_id / "review.json").is_file()

    def output(self, item_id, filename):
        candidate = self.root / item_id / filename
        if filename in DOWNLOADS and self.available(item_id) and candidate.is_file():
            return candidate.read_bytes()
        return None

    def candidates(self, item_id):
        path = self.root / item_id
        return [{"file": file, "label": label} for file, label, report in CANDIDATES
                if (path / file).is_file() and (report is None or (path / report).is_file())]

    def package(self, item_id):
        data = next((data for _, _, report in CANDIDATES if report
                     and (data := self.output(item_id, report))), None)
        data = data or self.output(item_id, "review.json")
        if data is None:
            return None
        package = json.loads(data)
        package["notes"] = self.notes(item_id, package["artifact"]["digest"])
        prior_artifacts = package.get("priorArtifacts", [package["priorArtifact"]] if "priorArtifact" in package else [])
        if prior_artifacts:
            package["priorNotes"] = sorted(
                (note for prior in prior_artifacts for note in self.notes(item_id, prior["digest"])),
                key=lambda note: note["recorded_at"],
            )
        return package

    def notes(self, item_id, digest):
        path = self.root / item_id / "notes.sqlite3"
        if not path.is_file():
            return []
        with closing(sqlite3.connect(path)) as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute("""
                SELECT finding_id, disposition, note, recorded_at FROM notes
                WHERE candidate_digest = ? ORDER BY id
            """, (digest,))]

    def add(self, item_id, data):
        report = self.package(item_id)
        if report is None:
            raise LookupError("Pilot review is unavailable for this opinion.")
        if not isinstance(data, dict):
            raise ValueError("Send a review note as an object.")
        if data.get("candidateDigest") != report["artifact"]["digest"]:
            raise RuntimeError("The candidate changed. Reload the review before saving.")
        finding_id = data.get("findingId")
        if finding_id not in [finding["id"] for finding in report["findings"]]:
            raise ValueError("Choose a finding from this review.")
        disposition, note = data.get("disposition"), data.get("note")
        if not isinstance(disposition, str) or disposition not in DISPOSITIONS:
            raise ValueError("Choose agree, change, or defer.")
        if not isinstance(note, str) or len(note.strip()) > 4000 or not note.strip():
            raise ValueError("Enter a review note of up to 4,000 characters.")
        path = self.root / item_id / "notes.sqlite3"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY, candidate_digest TEXT NOT NULL, finding_id TEXT NOT NULL,
                disposition TEXT NOT NULL, note TEXT NOT NULL,
                recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            db.execute("INSERT INTO notes (candidate_digest, finding_id, disposition, note) VALUES (?, ?, ?, ?)",
                       (data["candidateDigest"], finding_id, disposition, note.strip()))
        return self.notes(item_id, data["candidateDigest"])
