# Proceeding — object specification

An identifiable litigation, appeal, arbitration, or administrative matter. Distinguish trial and appellate proceedings and preserve relationships between them. Consolidated identifiers can coexist on a proceeding when supported. Do not infer consolidation from similar parties or docket patterns.

**Fields.** Require `id`, `proceedingType`, `description`, and `provenance`. Optional fields include `title`, `docketIdentifiers`, `startDate`, and `endDate`.

Use scoped participation and adjudicator relationships when established. Moving and opposing roles refer to the particular motion. Connect instruments, procedural acts, reasoning and dispositions to the proceeding actually described.

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
