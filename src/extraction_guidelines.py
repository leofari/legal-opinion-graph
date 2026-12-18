"""Reviewed, case-linked extraction guidance and reproducible stage snapshots."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

STAGES = {"stage2", "stage3"}


def stable_json(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


class Guidelines:
    def __init__(self, data_dir):
        self.path = Path(data_dir) / "extraction-guidelines.sqlite3"

    def _connection(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def _entries(self):
        if not self.path.is_file():
            return []
        with closing(self._connection()) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'guidelines'").fetchone() is None:
                return []
            return [dict(row) for row in db.execute("SELECT * FROM guidelines ORDER BY createdAt, id")]

    def propose(self, data, case_key, report):
        fields = {}
        for key, label, limit in (("appliesWhen", "scope", 500), ("instruction", "instruction", 1500)):
            value = data.get(key)
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
                raise ValueError(f"Enter the guideline’s {label} in {limit} characters or fewer.")
            fields[key] = value.strip()
        stage = data.get("stage")
        if stage not in ("stage2", "stage3", "both"):
            raise ValueError("Choose an extraction stage.")
        if data.get("candidateDigest") != report["artifact"]["digest"]:
            raise RuntimeError("The candidate changed. Reload the review before saving.")
        finding = next((item for item in report["findings"] if item["id"] == data.get("findingId")), None)
        if finding is None:
            raise ValueError("Choose a finding from this review.")
        with closing(self._connection()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS guidelines (
                id TEXT PRIMARY KEY, stage TEXT NOT NULL, appliesWhen TEXT NOT NULL, instruction TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'proposed', caseKey TEXT NOT NULL, caseTitle TEXT NOT NULL,
                candidateDigest TEXT NOT NULL, findingId TEXT NOT NULL, findingTitle TEXT NOT NULL,
                createdAt TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, approvedAt TEXT, retiredAt TEXT,
                UNIQUE(stage, appliesWhen, instruction, caseKey, candidateDigest, findingId)
            )""")
            db.execute("""
                INSERT INTO guidelines (id, stage, appliesWhen, instruction, caseKey, caseTitle,
                                        candidateDigest, findingId, findingTitle)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(stage, appliesWhen, instruction, caseKey, candidateDigest, findingId) DO NOTHING
            """, ("guideline:" + uuid4().hex, stage, fields["appliesWhen"], fields["instruction"], case_key,
                  report["title"], data["candidateDigest"], finding["id"], finding["title"]))
        return self.listing()

    def change_status(self, identifier, action):
        transitions = {"approve": ("proposed", "approved"), "retire": ("approved", "superseded")}
        if not isinstance(identifier, str) or not isinstance(action, str) or action not in transitions:
            raise ValueError("Choose a guideline and supported action.")
        if not self.path.is_file():
            raise LookupError("Guideline not found.")
        previous, status = transitions[action]
        column = "approvedAt" if action == "approve" else "retiredAt"
        with closing(self._connection()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            entry = db.execute("SELECT status FROM guidelines WHERE id = ?", (identifier,)).fetchone()
            if entry is None:
                raise LookupError("Guideline not found.")
            if entry["status"] == status:
                return self.listing()
            if entry["status"] != previous:
                raise RuntimeError("The guideline has changed. Refresh to see its current status.")
            db.execute(f"UPDATE guidelines SET status = ?, {column} = CURRENT_TIMESTAMP WHERE id = ?",
                       (status, identifier))
        return self.listing()

    @staticmethod
    def _snapshot(entries, stage):
        if stage not in STAGES:
            raise ValueError("Choose Stage 2 or Stage 3.")
        instructions = []
        for entry in entries:
            if entry["status"] == "approved" and entry["stage"] in ("both", stage):
                instructions.append({
                    "id": entry["id"], "appliesWhen": entry["appliesWhen"], "instruction": entry["instruction"],
                    "source": {key: entry[key] for key in ("caseKey", "candidateDigest", "findingId")},
                })
        content = {"schemaVersion": "1", "stage": stage, "instructions": instructions}
        return {**content, "digest": sha256(stable_json(content)).hexdigest()}

    def snapshot(self, stage):
        return self._snapshot(self._entries(), stage)

    def listing(self):
        entries = self._entries()
        return {"entries": entries, "snapshots": {stage: self._snapshot(entries, stage) for stage in sorted(STAGES)}}
