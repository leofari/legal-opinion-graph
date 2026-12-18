# Actor — object specification

A person, institution, organization, court, or another specifically classified participant identifiable in the opinion. Identity depends on the entity identified across passages. An unnamed actor may have a descriptive display label. Link an alias when the source supports the same identity.

**Fields.** Require `id`, `displayLabel`, `actorType`, and `provenance`. Supported optional fields are `name`, `aliases`, and `description`.

Use role-qualified relationships for context. An Actor can be an appellant in one proceeding and an opposing party on a different motion. Filing, service and legal representation are distinct. Record disputed performance and direction through the attributed Assertion. A direct conduct edge needs an expressly undisputed account or an adopted finding.

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
