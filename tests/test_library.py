"""Regression checks for local PDF storage, independent of the browser."""
from pathlib import Path
import sys
import tempfile
import unittest

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
from library import Library, PDF_READER_AVAILABLE


class LibraryTest(unittest.TestCase):
    def test_import_is_persistent_and_deduplicated(self):
        pdf = (Path(__file__).parent / "fixtures" / "embedded-text.pdf").read_bytes()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            library = Library(directory)
            item_id, created = library.add("../Example.pdf", pdf)
            self.assertTrue(created)
            self.assertEqual(library.add("Another name.pdf", pdf), (item_id, False))

            reopened = Library(directory)
            self.assertEqual(reopened.pdf(item_id), pdf)
            self.assertEqual([item["filename"] for item in reopened.list()], ["Example.pdf"])
            preview = reopened.text(item_id)
            if PDF_READER_AVAILABLE:
                self.assertEqual(preview["status"], "available")
                self.assertIn("Embedded text fixture", preview["text"])
            else:
                self.assertEqual(preview, {"status": "reader_unavailable", "text": ""})

    def test_invalid_input_creates_no_library_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            library = Library(Path(temporary))
            with self.assertRaisesRegex(ValueError, "PDF header"):
                library.add("Not a document.pdf", b"<html></html>")
            self.assertEqual(library.list(), [])
            self.assertIsNone(library.pdf("nonexistent"))
            self.assertIsNone(library.text("nonexistent"))


if __name__ == "__main__":
    unittest.main()
