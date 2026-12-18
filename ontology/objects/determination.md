# Determination — object specification

An adopted ruling, finding, conclusion, or outcome of an identifiable adjudicator. Identity depends on deciding body, proceeding, issue and scope, and the specific adopted result. Distinguish reported lower-court rulings, the deciding court's determinations, and separate opinions.

**Fields.** Require `id`, nonempty `determinationTypes`, `description`, and `provenance`. `outcome`, `date`, and `awardedAmount` are optional. Use Money for an actual scoped award.

Attach a determination to the claim, pleaded count, motion, rule condition, evidence, or remedy actually resolved. Failure to meet a burden preserves the court's stated result and its scope. Link trial and appellate determinations through the specific appellate disposition. A mixed disposition can have several separately supported components. Keep a stated unaddressed issue separate from an inference that the court silently ruled on it.

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
