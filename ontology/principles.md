# Legal Opinion IR principles

Ontology version 0.2.

The IR captures what a legal opinion reports, attributes, evaluates, and decides. Keep a cited passage for each substantive record and relationship. Preserve the difference between a source's account and the historical truth of the events it describes. An allegation, an assumption for analysis, and an adopted finding can concern the same event and support different graph queries.

## The 12 fundamental types

Stage 2 builds the case structure: Actor, Occurrence, Assertion, CauseOfAction, ClaimForRelief, Remedy, Proceeding, and LegalInstrument. Stage 3 adds legal analysis: LegalRule, LegalAuthority, ReasoningStep, and Determination. A ProceduralAction is a subtype of Occurrence. A rule condition, evidence anchor, proposal, and decision record each has its own transport shape outside those 12 types.

Represent the pleaded count, each separately asserted basis for relief, and the relief requested as distinct objects where the opinion supports them. Distinguish legal instruments from actions involving those instruments. A legal authority is an identifiable source of law. A rule is the proposition supported or articulated by that source. Reasoning applies or evaluates propositions. A determination records an adjudicator's adopted result.

## Source fidelity

- Require evidence of the relationship itself. The presence of its endpoints in a passage is insufficient.
- Preserve reporting voice, party attribution, adjudicator, proceeding, and material timing. A reported conclusion by a lower court remains attributed to that court unless the deciding court adopts it. A failure to prove a proposition establishes the stated burden result.
- Scope a determination to the claim, count, motion, issue, or remedy actually addressed. Preserve material disagreements, alternative grounds, and branches of a disposition. Keep unattributed or missing facts appropriately unresolved.
- Choose the most specific supported classification. Use the vocabulary rules for missing classifications and the proposal rules for supported concepts beyond the registry.
- Create stable records for distinctions that matter to the opinion. Preserve several source uses for the same thing. When identity or granularity is genuinely ambiguous, record the selected interpretation and the source-supported alternatives.

## Contract ownership

| Contract | Source of truth |
|---|---|
| Object meaning, boundaries, and identity | [Object specifications](objects/) |
| Shared value types | [Property types](property_types.md) |
| Accepted classes, aliases, and classification hierarchy | [Vocabulary registry](vocabularies.yaml) and [usage rules](vocabularies.md) |
| Accepted predicate signatures, directions, and qualifiers | [Relationship registry](relationships.yaml) and [usage rules](relationships.md) |
| Evidence, source and attachment conventions | [Provenance](provenance.md) |
| Namespaces, versions, and lineage | [Identifiers](identifiers.md) |
| Decisions, proposals, and verifier output | [Proposals and verification](../workflow/proposals_and_verification.md) |
| Python types and generated transport schemas | [Schema reference](../schemas/README.md) |

## Processing and approval

Provisional output and reviewed output serve different purposes. Each extraction stage makes evidence-grounded selections so the next stage can proceed. Record significant judgment calls with alternatives and evidence. Structurally valid case-scoped extensions can support that work across stages. Shared registry changes, case acceptance, and waivers require recorded human decisions. Every substantive correction creates a new candidate revision with lineage back to the source, extraction attempts, and review decisions.
