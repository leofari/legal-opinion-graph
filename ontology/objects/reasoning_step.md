# ReasoningStep — object specification

A context-specific step in the opinion's or a reported participant's reasoning. Identify material premises, authorities, rules and conditions, and the issue or conclusion the step addresses. Preserve temporal and procedural context where it changes the meaning.

**Fields.** Require `id`, `description`, and `provenance`. Optional `reasoningTypes` characterize supported modes of discussion.

When using an Assertion as a premise, record whether the step adopted it for the reasoning, assumed it for analysis, or considered it without adoption. A discussed Occurrence can be recorded as the subject. Keep authority citation, reliance, and distinction clear. A step can support a Determination through `supportsConclusion`. Preserve separate grounds or opinions when the source distinguishes them.

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
