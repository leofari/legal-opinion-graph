# LegalAuthority — object specification

An identifiable legal source, including a decision, enactment, provision, regulation, or other registered authority type. Identity follows the source, provision, issuing body, jurisdiction, and historical version where material. A Court's opinion can appear as a source document, as a LegalInstrument in its own case, and as an authority with its own catalog identity.

**Fields.** Require `id`, `authorityType`, `name`, and `provenance`. Optional fields include `citation`, `alternateCitations`, `jurisdiction`, `issuingBody`, `provision`, `date`, `effectivePeriod`, and `description`.

Normalize citation aliases to retrieve candidates. Preserve the literal citation, citation system, and pinpoint where supported. Check source identity and historical applicability before attaching a canonical revision. Capture citation, adoption, distinction, interpretation, and reliance only where the opinion supports that connection. Quote an authority through the current opinion's evidence when that is what was actually consulted.

Use the [predicate dictionary](../predicate_dictionary.md), [vocabulary registry](../vocabularies.yaml), [shared property types](../property_types.md), and [provenance contract](../provenance.md) for executable fields and relationships.
