# Shared property types

The transport shapes below are defined in `src/legal_ir/models.py` and emitted in the JSON Schemas. Omit an absent optional property in stored JSON. A required field needs a supported value, evidence-grounded provisional term, or the vocabulary's explicit missing classification where allowed.

| Shape | Stored values and meaning |
|---|---|
| TemporalValue | `literal` records the source wording. `precision` distinguishes year, month, day, instant, or text-only information. Normalized `start` and `end` preserve the stated precision and can be one-sided for open ranges. `approximate` preserves qualification. Use a time zone offset for instants. |
| InstrumentDate | Wraps a TemporalValue with the semantic date role, such as filing, issuance, service, or effective date. |
| Money | Decimal string `amount`, optional three-letter `currency` when supported, and optional source `literal`. Use separate requested and awarded fields on their respective objects. Preserve an unparseable or qualified expression in description and evidence. |
| Jurisdiction | Source-supported `label` and optional system-specific `code` if known. |
| Location | Source-supported `label` and optional jurisdiction. |
| DocketIdentifier | Literal `value` and optional `tribunal`. A consolidated proceeding may have several identifiers. |
| CitationAlias | Source `literal`, optional `citationSystem` and `pinpoint`. A pinpoint describes the reference in context. |
| Formulation | Stable local `key`, supported `wording`, optional `scope`, and required evidence. Preserve the wording actually reported in this opinion. |
| Evidence | A qualified reusable source reference plus support mode, representation mode, and an optional JSON Pointer relative to the owning record. |

A source calendar value can be approximate or described narratively. Processing timestamps are separate timezone-qualified metadata. Multiple `basedOn` edges attach occurrences to one claim. Use `basisMode=joint` or `alternative` when that interpretation is stated or adequately evidenced.
