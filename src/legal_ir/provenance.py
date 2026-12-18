"""Text-version and Unicode offsets for PDF evidence anchors."""
from dataclasses import dataclass

from .artifacts import digest


@dataclass(frozen=True)
class Anchor:
    status: str
    offsets: tuple[tuple[int, int], ...] = ()
    physical_pages: tuple[int, ...] = ()


def validate_source(source, text, pdf_bytes=None):
    if digest(text.encode("utf-8")) != source.textDigest:
        raise ValueError("Text bytes do not match the pinned text version.")
    if pdf_bytes is not None and digest(pdf_bytes) != source.pdfDigest:
        raise ValueError("PDF bytes do not match the pinned rendition.")
    last_page = last_end = 0
    for page in source.pages:
        if page.physicalPage <= last_page or page.start < last_end or page.end > len(text):
            raise ValueError("Page spans must be ordered, disjoint and within the pinned text.")
        last_page, last_end = page.physicalPage, page.end


def resolve_reference(reference, source, text):
    if reference.textVersionId != source.textVersionId:
        raise ValueError("Passage refers to the wrong text version.")
    if reference.status == "resolved":
        if reference.end > len(text) or text[reference.start:reference.end] != reference.quote:
            raise ValueError("Recorded offsets do not identify the quoted passage in the pinned text.")
        pairs = ((reference.start, reference.end),)
    else:
        hits = []
        offset = text.find(reference.quote)
        while offset != -1:
            hits.append((offset, offset + len(reference.quote)))
            if len(hits) == 2:
                break
            offset = text.find(reference.quote, offset + 1)
        pairs = tuple(hits)
    state = "resolved" if len(pairs) == 1 else "ambiguous" if pairs else "unresolved"
    pages = ()
    if state == "resolved":
        start, end = pairs[0]
        pages = tuple(page.physicalPage for page in source.pages if page.start < end and page.end > start)
    return Anchor(state, pairs, pages)


def pointer_exists(data, pointer):
    """Check a JSON Pointer relative to its evidence-owning record."""
    for part in pointer.split("/")[1:]:
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(data, dict) and part in data:
            data = data[part]
        elif isinstance(data, list) and part.isascii() and part.isdigit() and int(part) < len(data):
            data = data[int(part)]
        else:
            return False
    return True
