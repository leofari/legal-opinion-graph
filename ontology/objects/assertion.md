# Assertion — object specification

A source-attributed proposition, including an allegation, denial, legal contention, or evidentiary contention. Identity includes the speaker or reporting context, the substance asserted, and material differences in scope. Retain meaningful repetition as evidence. Preserve distinct assertions when speakers, meanings, or qualifications differ.

**Fields.** Require `id`, `proposition`, nonempty `assertionTypes`, and `provenance`. `polarity` is optional and describes the proposition's stance.

Use an Actor's `asserts` edge for the supported speaker and scoped instrument or proceeding links where known. A claim about who directed or performed an occurrence uses the applicable allegation edge and occurrence qualifier. Use directed assertion-to-assertion predicates for explicit denials, qualifications, or challenges. Use a symmetric contradiction only when the propositions directly conflict within the same relevant scope. Evidence of a statement supports its attribution. A ReasoningStep can use it as an assumption. An adopted adjudicative result is a Determination.

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
