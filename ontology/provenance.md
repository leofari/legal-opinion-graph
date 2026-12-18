# Provenance and source references

Each case artifact has an opinion ID, PDF rendition ID and digest, and text version ID and digest. Store immutable UTF-8 text. The page map relates half-open text spans to the physical one-based PDF page and optional printed label. Preserve the exact newline and normalization convention of the text version. OCR or text corrections create a new text version.

## SourceReference

A SourceReference is a reusable evidence record outside the 12 fundamental object types. It stores `id`, `textVersionId`, verbatim `quote`, and an anchor status. A resolved anchor carries zero-based, half-open Unicode code-point offsets `[start, end)`. The substring must equal the quote exactly. A reference spanning several pages resolves against all overlapping page spans. Printed labels are metadata and physical page numbers come from the page map.

If the quote occurs several times and its occurrence is unverified, record an ambiguous anchor. If exact search cannot locate it, record an unresolved anchor. Both states carry the reported passage and omit offsets. Recovery searches can find candidate exact matches for review. A correction creates a new artifact and a verified anchor; the earlier representation remains available.

## Evidence attachment

An attachment identifies a qualified `sourceRefId`, how the source supports the claim (`explicit`, `inferred`, `uncertain`), how the claim represents the wording (`verbatim`, `paraphrased`), and an optional JSON Pointer relative to the owning record. The same passage can support a node, an edge, an object field, a rule formulation, a condition, or a decision. Put edge evidence on the edge. Use a pointer when evidence specifically supports a field and keep the evidence of who made a statement or finding traceable.

Rule catalogs pin each evidence location to its source version. A quoted outside authority still uses the current opinion's anchor when that opinion is the only source consulted. Record whether the current court is quoting, reporting, assuming, or adopting the proposition. Dates within the case, a source version's identity, and times of extraction or review represent distinct facts.
