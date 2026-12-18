# CauseOfAction — object specification

A formally pleaded count identified within a particular pleading version. Preserve the source's label and number where given. A materially distinct filing may contain a corresponding count. Preserve the link between later and earlier counts only when both the correspondence and order are supported.

**Fields.** Require `id`, `label`, and `provenance`. Optional fields are `legalTheory`, `countNumber`, and `description`.

Link the count with `pleadedIn` to at most one identified version. A count can contain multiple separately asserted bases for relief. Claims point to their identified count with `partOf`. The source can identify the count without identifying the containing version or each alleged basis. Attach party roles, remedies, reasoning, and determinations at the scope actually supported.

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
