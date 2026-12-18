# ClaimForRelief — object specification

A separately articulated basis for relief that matters to the opinion's legal analysis. Several claims can be grouped under one pleaded count. Identify a claim through the pleading context, legal theory where known, alleged injury and actionable acts, and how the opinion treats the basis. Similar facts can support distinct bases and several acts can jointly support one basis.

**Fields.** Require `id`, `description`, and `provenance`. `legalTheory` and `basisMode` are optional. Use a joint or alternative basis mode only when the source supports that interpretation.

A claim can have at most one identified parent count and multiple `basedOn` occurrences. Link conduct only when the opinion supplies evidence that it forms a basis for relief. Mere context or evidence can be represented on the relevant Assertion or ReasoningStep. If characterization is disputed, preserve the attributed proposition and the material alternatives. Apply claim-specific determinations at this level where supported.

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
