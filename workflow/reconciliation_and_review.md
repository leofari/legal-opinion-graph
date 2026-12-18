# Reconciliation and review

The workflow can complete extraction of an opinion before the researcher resolves its review queue.

1. **Prepare the opinion.** Register the case, PDF rendition, immutable text, and physical page map. Record versions and digests. Preview text in the workbench is a reading aid. Use the pinned extraction text for evidence coordinates.
2. **Run Stage 2.** Preserve its first usable case structure, exact source observations, material decision records, and proposed extensions. Verify shape and relationship use. Keep any raw failed attempts and repair findings separately.
3. **Run Stage 3.** Pin the exact Stage 2 attempt and source version. Add analysis records, refer to earlier IDs, use structurally eligible extensions, and propose Stage 2 corrections. Keep new fact objects and dependents identifiable. A Stage 3-only rerun gets a new ID and can reuse the same Stage 2 pin.
4. **Reconcile into a complete candidate.** Preserve both stage artifacts. Carry supported local additions and unresolved decisions forward. Merge duplicate evidence only when the records and scope match. Retain mappings for case identities and rule conditions. A correction to meaning, classification, or claim boundaries creates a new candidate revision. Never discard dependent references silently after a split or retirement.
5. **Verify.** Python checks the candidate against pinned artifacts, accepted registries, and its proposals. Independent semantic review inspects the source and candidate, then reviews judgment calls and extensions. Pin both reports to the inspected candidate and retain their distinct outcomes.
6. **Review and accept.** Inspect the selected interpretation, alternatives, evidence and dependencies. Decide on case changes, finding dispositions, and registry promotion separately. Record acceptance against a specific candidate digest after required validation and human approval.

## Revision and acceptance policy

A candidate submitted for acceptance must pass structural verification against the pinned accepted baseline, resolve all evidence anchors used by its retained records, and have its material semantic findings resolved. The reviewer can record a justified waiver for a limited finding when it does not compromise a material outcome, claim scope, actor attribution, or legal meaning. A pending term or predicate used by the candidate requires promotion to an accepted registry and a recorded migration, or a supported revision of the record. Independent assessments, review dispositions, IR revision states, and job states have separate fields.

Archive the prior registry files before publishing new versions. A candidate that changes registries pins its immediate reviewed candidate parent and records the parent registry pins and rationale in `registryMigration`. The verifier looks up archived registry versions by their pinned digests so earlier attempts remain reproducible.

A local correction can be rechecked with a targeted semantic review when its dependencies and context are bounded. Changes to a claim's basis or legal outcome, an adopted premise, a shared legal identity, or a disposition branch require review of affected reasoning and conclusions and may require a fresh full review. Preserve previous reports. Semantic check results do not approve the candidate on their own.

## Long opinions and retries

Begin with the full opinion when available to the current extraction context. If it must be segmented, retain page order, headings, and separate opinion voices. Preserve their source anchors and reconcile references across segments before claiming whole-opinion coverage. Test that mode on opinions requiring cross-section references before using it to judge extraction quality. Each attempt owns its IDs. Record partial failures and retry scope, and pin the same parent when retrying analysis alone.

## Review surfaces

Keep the source passage beside the affected object, edge, or field. Show the selected interpretation and alternatives, the exact revisions involved, the checker that raised the finding, and dependent records. For a split, merge, or rule replacement, review the dependency set before applying it. Keep accepted graph views and provisional case views identifiable in exports.

See [proposals and verification](proposals_and_verification.md) for the record shapes and [identifiers](../ontology/identifiers.md) for lineage.
