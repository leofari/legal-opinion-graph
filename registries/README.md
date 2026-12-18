# Canonical rule and authority registries

`legal_rules/catalog.json` and `legal_authorities/catalog.json` begin empty at 0.2.0. Each catalog release is an immutable set of records. Publish a new version for changes and retain previous versions with their digests. See the [registry schema references](../schemas/README.md).

## Rule identity

A rule revision has a stable `rule:<key>` identity, a positive revision, and a record ID with the revision suffix. Record the rule's function, scope, jurisdiction, consequences and source-supported conditions. Keep new formulations and exact source anchors in their originating case even when the wording maps to an existing rule. A canonical rule can also cite reviewed formulations.

Condition keys are local and persistent. A bare list does not imply conjunction, alternatives, or a scoring rule. Encode a supported condition group explicitly and attach evidence. A match proposal can include an explicit provisional-to-canonical condition map. Keep the entire rule provisional where identity or historical applicability is unclear.

## Authority identity

An authority revision represents the identified decision, enactment, provision, regulation, or other registered kind in its relevant historical scope. Compare jurisdiction, issuing body, docket or canonical source identification, provision, decision date or effective period, and the actual source. Record citation variants with the literal text and relevant system or pinpoint where supported. Normalize aliases for retrieval. Review the source and historical version before identifying the canonical item.

Use the typed relationships for authority support, establishment, interpretation, modification and displacement where evidenced. Keep `citesAuthority` and `reliesOnAuthority` distinct in case-level reasoning. Evidence for a case's use of a rule or authority remains in that case.

## Lifecycle

1. Collect case-scoped candidates with their formulations, citation variants, supporting passages, possible matches and competing interpretations.
2. Review whether the entry matches a pinned existing revision or identifies a new item. Resolve condition mappings and historical scope along with the match.
3. When approving a new item or revision, allocate its stable identity, record the decision and foreign references, check for existing dependents, and publish a new catalog release. A change to meaning or scope may require an explicit replacement or split with distinct identities. Preserve the previous revision.
4. Review affected cases separately. Their historical references stay pinned to the versions they used. Reconciliation against a new registry release creates a new reviewed revision or run with an explicit migration record.
