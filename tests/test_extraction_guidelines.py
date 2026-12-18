"""Check that extraction context only uses approved, stage-scoped guidance."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from extraction_guidelines import Guidelines


class GuidelinesTest(unittest.TestCase):
    def test_approval_and_retirement_change_only_applicable_context(self):
        with TemporaryDirectory() as directory:
            store = Guidelines(directory)
            report = {"artifact": {"digest": "new"}, "title": "Ali",
                      "findings": [{"id": "scope", "title": "Appellate scope"}]}
            suggestion = {"findingId": "scope", "candidateDigest": "new", "stage": "stage3",
                          "appliesWhen": "The ruling addresses only part of a claim.",
                          "instruction": "Keep the specific challenged passages visible."}
            empty = store.snapshot("stage3")
            stage2 = store.snapshot("stage2")

            with self.assertRaises(RuntimeError):
                store.propose({**suggestion, "candidateDigest": "stale"}, "ali", report)
            rows = store.propose(suggestion, "ali", report)["entries"]
            self.assertEqual(store.propose(suggestion, "ali", report)["entries"], rows)
            self.assertEqual(store.snapshot("stage3"), empty)
            entry = rows[0]
            store.change_status(entry["id"], "approve")
            approved = store.snapshot("stage3")
            self.assertNotEqual(approved["digest"], empty["digest"])
            self.assertEqual(approved["instructions"][0]["source"]["findingId"], "scope")
            self.assertEqual(store.snapshot("stage2"), stage2)
            self.assertEqual(store.change_status(entry["id"], "approve")["snapshots"]["stage3"], approved)
            store.change_status(entry["id"], "retire")
            self.assertEqual(store.snapshot("stage3"), empty)
            self.assertEqual(store.listing()["entries"][0]["status"], "superseded")
