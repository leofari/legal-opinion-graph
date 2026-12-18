# Proposals, decisions, and verification

These records let extraction continue through material interpretation choices. They remain attached to the exact artifacts they affected. See the [transport schemas](../schemas/README.md).

| Record | Required substance |
|---|---|
| ExtractionDecision | A material question, affected IDs, selected interpretation, plausible alternatives actually considered, supporting or conflicting evidence for each where available, and a short rationale. |
| VocabularyProposal | Registered classification field's vocabulary, specific proposed value and definition, existing broader terms if supported, dependencies, evidence, and rationale. |
| PredicateProposal | Predicate name, exact source and target types, specific definition, dependencies, evidence, and rationale. |
| ChangeProposal | A proposed add, update, retirement, merge, split, or registry match. Name affected IDs, proposed replacement records where applicable, evidence, rationale, dependencies, and any explicit rule-condition mapping. |
| VerificationReport | Exact artifact ID and digest, verifier kind, and findings with check names, severity, affected records, dependent proposals and evidence. |
| ReviewDecision | Exact artifact pin, target, accept/reject/revise/defer disposition, reviewer, rationale and review timestamp. |

Choose the interpretation best supported by the opinion when a choice is needed. Report alternatives that plausibly change classification, attribution, identity, linkage or legal scope. Preserve the uncertainty in the decision record. Where a connection itself lacks sufficient support, omit that edge or preserve an unresolved proposal if there is a concrete supported interpretation to verify. A judgment call does not supply missing evidence.

## Contract for provisional extensions

Only an additional term in an existing object classification vocabulary, or an exact predicate pairing existing fundamental object types, can extend a case's provisional schema automatically. Each addition needs evidence and a resolvable scope. A pending extension cannot replace an accepted definition, change qualifiers, introduce a wildcard, add a rule-condition target, or alter a fundamental type or the object schema. Such changes require a separate registry or schema release. Conflicting proposals for the same key leave that key unresolved.

Python first checks shape, lineage, references, and evidence. It then checks against the pinned accepted registries and against eligible proposed extensions in the case. A record conforming to an extension receives a finding that names the proposal. That finding is reviewable and the structurally usable stage can proceed. The accepted registries remain separately versioned. Structural errors require repair or exclusion of affected records with dependencies recorded. Independent semantic review tests whether the source supports the apparent meaning, evidence, and choice of representation.

## Staleness and repair

Corrections pin their exact base artifact and each target's expected digest. A subsequent artifact can bring forward the decision when the target and assumptions still hold. A missing or changed target produces a stale finding. Use a new proposal and pin for a rebased change. Keep the original and why it was superseded. Recheck changed dependents when applying a review decision. The checked-in verifier detects conflicts and stale targets. Applying review operations and storing approvals are separate services in the implementation handoff.
