"""Read a PDF's embedded text layer for preview."""
import io
import sys

from pypdf import PdfReader


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    remaining = int(sys.argv[1])
    reader = PdfReader(io.BytesIO(sys.stdin.buffer.read()))
    if reader.is_encrypted:
        return 2
    found = False
    for page in reader.pages:
        text = page.extract_text().strip()
        if text:
            if found:
                text = "\n\n" + text
            print(text[:remaining], end="")
            remaining -= len(text)
            found = True
            if remaining <= 0:
                break
    return 0 if found else 3


if __name__ == "__main__":
    sys.exit(main())
