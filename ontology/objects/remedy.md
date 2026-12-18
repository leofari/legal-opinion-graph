# Remedy — object specification

Relief requested in the relevant claim, count, or instrument. Identity follows the type of request, its scope, and source-supported terms. A request for damages can refer to several claims or to the pleading as a whole.

**Fields.** Require `id`, `remedyType`, `description`, and `provenance`. `requestedAmount` is optional and uses the Money shape.

Use `requestedIn` for a pleading-wide request. Link a claim or count by `seeks` where the source says the request applies to it. Preserve the request and the court's actual disposition separately. An award amount belongs to the relevant Determination. A motion seeking a procedural ruling remains a LegalInstrument with an identifiable motion result when the opinion makes one.

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
