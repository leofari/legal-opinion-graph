# Identity, versions, and lineage

Identity is specific to a record kind and scope. Repeated mentions can refer to the same object. Merge only where the sources support identity. Similar wording, the same name, an overlapping set of occurrences, or a normalized citation can surface a candidate for review.

## Source and case IDs

The case owns its case key. The opinion, PDF rendition, and text version have distinct stable identifiers. The rendition pins the PDF digest. Each text version pins UTF-8 text bytes and the physical page mapping. A fresh scan, corrected PDF, OCR result, or revised normalization receives a new appropriate version and new anchors. [Provenance](provenance.md) defines the evidence contract.

## Attempt and revision IDs

An artifact has the format `stage2:<case-key>:<attempt-key>`, `stage3:<case-key>:<attempt-key>`, or `candidate:<case-key>:<revision-key>`. A Stage 3 attempt pins the exact Stage 2 artifact by ID and digest. A first complete candidate pins Stage 3. Later complete candidates pin the preceding candidate. Keep ancestor artifacts available in order. An extraction retry creates a new attempt ID. An identical storage retry of an already written artifact is safe and returns its existing file. Content changes require a new ID.

Case records use `<artifact-id>/<kind>:<key>` for `object`, `edge`, `source`, `decision`, and `proposal`. A new Stage 3 record belongs to its attempt namespace and can reference Stage 2 IDs through the pinned parent. Reconciled candidates retain identities from that lineage where continuity is supported. New records belong to their candidate revision. Merge or split operations record the affected IDs, replacement IDs, evidence, and downstream review. Keep history available for audits and avoid reusing retired identities.

## Shared registry identity

Canonical rule and authority revisions use `rule:<key>@<revision>` and `authority:<key>@<revision>`. The unversioned prefix identifies the stable catalog item. Graph references resolve the explicit revision within the pinned catalog version. A rule condition is `<rule-record-id>#condition:<key>` for either a provisional or canonical rule. Ordering and wording changes alone do not change a condition key. A substantive replacement receives a new key or scope as appropriate. Preserve condition maps and consumer dependencies across revisions.

## Content pins

Manifests record case, source, exact dependency, schema revision, prompt revision, optional model, and versions and SHA-256 digests for both ontology registries and both canonical catalogs. Artifact pins hash normalized JSON from the validated model. Source and registry pins hash file bytes. Preserve originals and exact source and schema versions to make past results reproducible.
