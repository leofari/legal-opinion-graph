# Vocabulary contract

The [versioned vocabulary registry](vocabularies.yaml) defines the accepted terms, field applicability, aliases, and hierarchy. Definitions and enumerated lists are maintained there. Occurrence subtype and instrument amendment status are independent classification dimensions.

## Classifying a record

- Choose the most specific registered value supported by the source. A multi-valued field can carry several independently supported classifications. Keep list values unique.
- Use `unknown` on required vocabularies that provide it when the source cannot establish which value applies. It is exclusive within a classification list. Omit an optional field when the source leaves its value unstated. Empty classification lists are outside the transport contract.
- When the source establishes a specific meaning outside an approved classification, propose a named term with a definition and evidence. A valid proposal can be used in that case's provisional artifact. A generic fallback term has no place in the accepted classification vocabulary.
- Keep uncertainty distinct from what a term means. An Assertion's polarity belongs to the proposition. The evidence attachment describes how directly the source supports the representation. A decision record captures close classification calls and competing interpretations.

## Aliases and hierarchy

An alias suggests the same canonical value. Matching may normalize case and whitespace for lookup; apply an alias only when its declared context is satisfied. Save materially significant source wording in the supported description, evidence, or decision record. A broader or narrower term represents a different degree of specificity. Querying a parent can include registered descendants while retaining the original term on the record. The loader rejects dangling parents and cycles.

For example, `anti_slapp_motion` is a narrower kind of `motion`. An amended cross-complaint keeps `instrumentType=cross_complaint` and uses `amendmentStatus=amended`. Model a predecessor edge only when supported. Procedural and professional roles belong to the specific relationship signature, which can be more restrictive than the full vocabulary.
