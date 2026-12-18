# Transport schema reference

The Python contract lives in `src/legal_ir/models.py`. Generate the matching JSON Schema files and the dictionary from the project root with `PYTHONPATH=src python -m legal_ir generate`.

- [Artifact](artifact.schema.json) defines the Stage 2, Stage 3 and complete candidate envelope, all 12 object types, evidence and proposals.
- [Verification report](verification_report.schema.json) and [review decision](review_decision.schema.json) bind findings and human actions to a specific revision.
- [LegalRule catalog](legal_rule_catalog.schema.json) and [LegalAuthority catalog](legal_authority_catalog.schema.json) describe pinned canonical records and evidence.

JSON Schema validates transport shapes. Python also verifies conditional shapes, source digests and offsets, parent pins, registry versions, edge signatures, qualifiers, cardinalities, and eligible case-scoped extensions. The CLI returns code 0 when no structural errors are present, 1 for structural findings at error severity, and 2 for unreadable input or a transport contract failure.

The current registries use the JSON-compatible subset of YAML 1.2. This retains YAML interoperability and lets the local verifier load them without a separate YAML dependency. The dictionary is a generated reading view.
