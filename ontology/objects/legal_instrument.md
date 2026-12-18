# LegalInstrument — object specification

A legal document, such as a pleading, contract, motion, order, judgment, or opinion as a document. Identify versions separately when the source makes a material distinction. Distinguish the document from the procedural act involving it and any adopted decision it records.

**Fields.** Require `id`, `instrumentType`, `description`, and `provenance`. Optional fields are `title`, `amendmentStatus`, and a list of role-tagged `dates`.

An amended cross-complaint uses `instrumentType=cross_complaint` with `amendmentStatus=amended`. An `amends` edge goes from the revision to the identified predecessor. If the predecessor is unknown, retain the amendment status. Counts and general prayers can point to their pleading. An order and its scoped ruling have different review and citation uses.

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
