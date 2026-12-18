# LegalRule — object specification

A legal proposition with identifiable meaning, function, scope, and application. Identity depends on substance, jurisdiction, conditions, consequences, and historical applicability. Two opinions can state a rule in different words while using the same canonical identity. Preserve the source formulation and the evidence for its scope.

**Fields.** Require `id`, `description`, nonempty `ruleTypes`, and `provenance`. Optional fields are `conditions`, `conditionGroups`, `consequence`, `scope`, `jurisdiction`, and `formulations`.

## Conditions and registry matching

A rule can have individually identified conditions with stable local keys and supporting evidence where available. A condition reference appends `#condition:<key>` to the exact containing rule revision. An ordered list carries no automatic logical connective. A supported ConditionGroup can identify all required conditions, alternatives, or weighing factors. Record the evidence of that grouping.

A Stage 3 candidate rule can be referenced provisionally. A proposed match should identify the pinned canonical revision, record the evidence for equivalence, and map specific condition keys when relevant. Review substantive changes of scope and applicability independently of wording changes. See the [canonical catalogs](../../registries/README.md).

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
