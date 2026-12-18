"""Regression checks for the pilot review package and note persistence."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pilot_review import PilotReviews


class PilotReviewTest(unittest.TestCase):
    def test_notes_pin_to_candidate_and_append(self):
        with TemporaryDirectory() as folder:
            item_id = "a" * 64
            pilot = Path(folder) / "pilots" / item_id
            pilot.mkdir(parents=True)
            report = {"artifact": {"digest": "original"}, "findings": [{"id": "issue"}]}
            (pilot / "review.json").write_text(json.dumps(report))
            store = PilotReviews(folder)
            self.assertEqual(store.package(item_id)["notes"], [])
            event = {"candidateDigest": "original", "findingId": "issue", "disposition": "agree",
                     "note": "Checked the cited page."}
            self.assertEqual(len(store.add(item_id, event)), 1)
            self.assertEqual(len(store.add(item_id, {**event, "disposition": "change"})), 2)
            self.assertEqual(PilotReviews(folder).package(item_id)["notes"][0]["note"], event["note"])
            with self.assertRaises(ValueError):
                store.add(item_id, {**event, "findingId": "unknown"})
            with self.assertRaises(RuntimeError):
                store.add(item_id, {**event, "candidateDigest": "bad"})
            report["artifact"]["digest"] = "revised"
            (pilot / "review.json").write_text(json.dumps(report))
            self.assertEqual(store.package(item_id)["notes"], [])
            self.assertIsNone(store.output(item_id, "notes.sqlite3"))


if __name__ == "__main__":
    unittest.main()
