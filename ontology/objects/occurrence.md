# Occurrence — object specification

A distinct act, event, or course of conduct reported in the opinion. Tie its boundaries to what the opinion distinguishes, including actor, act, time, place, or target where supported. Repeated references to one incident can share an object. An event description and a proposition about who performed it have separate scopes.

**Fields.** Require `id`, `description`, `occurrenceType`, and `provenance`. Optional `subtype`, `time` and `location` preserve independently supported information.

## ProceduralAction

Set `subtype=procedural_action` for an identifiable act that carries out a procedural step, such as filing a pleading, attempting service, issuing an order, or holding a hearing. Use the applicable occurrence type alongside the subtype. A contract signed during litigation does not acquire this subtype merely from the timing. Use `occursIn` and `involvesInstrument` for specific supported connections. The filing act can be linked to the pleading document and the relevant proceeding. A ruling's adopted result is a separate Determination.

Use `precedes` when the source establishes order. A count or claim's legal basis must be distinguished from background or evidentiary occurrences.

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
