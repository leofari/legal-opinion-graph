"""Versioned transport records for the Legal Opinion IR architecture."""
from datetime import datetime
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(min_length=1, strip_whitespace=False)]
Key = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$")]
Digest = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]
Predicate = Annotated[str, StringConstraints(pattern=r"^[a-z][a-zA-Z0-9]*$")]
Endpoint = Literal[
    "Actor", "Occurrence", "Assertion", "CauseOfAction", "ClaimForRelief", "Remedy",
    "Proceeding", "LegalInstrument", "LegalRule", "LegalAuthority", "ReasoningStep",
    "Determination", "LegalRule.condition",
]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class TemporalValue(Record):
    literal: Text
    precision: Literal["year", "month", "day", "instant", "text"]
    start: str | None = None
    end: str | None = None
    approximate: bool = False

    @model_validator(mode="after")
    def check_calendar(self):
        formats = {"year": ("%Y", r"\d{4}"), "month": ("%Y-%m", r"\d{4}-\d{2}"),
                   "day": ("%Y-%m-%d", r"\d{4}-\d{2}-\d{2}")}
        if self.precision == "text":
            if self.start is not None or self.end is not None:
                raise ValueError("Text precision cannot claim calendar bounds.")
            return self
        if self.start is None and self.end is None:
            raise ValueError("A normalized temporal value requires a bound.")
        dates = []
        for bound in (self.start, self.end):
            if bound is None:
                continue
            if self.precision == "instant":
                date = datetime.fromisoformat(bound)
                if not re.match(r"^\d{4}-\d{2}-\d{2}T", bound) or date.utcoffset() is None:
                    raise ValueError("An instant must include a time and offset.")
            else:
                fmt, pattern = formats[self.precision]
                if not re.fullmatch(pattern, bound):
                    raise ValueError(f"Invalid {self.precision} calendar bound.")
                date = datetime.strptime(bound, fmt)
            dates.append(date)
        if len(dates) == 2 and dates[0] > dates[1]:
            raise ValueError("Start follows end.")
        return self


class Money(Record):
    amount: Annotated[str, StringConstraints(pattern=r"^(0|[1-9][0-9]*)(\.[0-9]+)?$")]
    currency: Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")] | None = None
    literal: Text | None = None


class Jurisdiction(Record):
    label: Text
    code: Text | None = None


class Location(Record):
    label: Text
    jurisdiction: Jurisdiction | None = None


class DocketIdentifier(Record):
    value: Text
    tribunal: Text | None = None


class InstrumentDate(Record):
    role: Literal["dated", "signed", "filed", "issued", "served", "effective"]
    value: TemporalValue


class PageSpan(Record):
    physicalPage: Annotated[StrictInt, Field(ge=1)]
    label: Text | None = None
    start: Annotated[StrictInt, Field(ge=0)]
    end: Annotated[StrictInt, Field(ge=0)]

    @model_validator(mode="after")
    def check_span(self):
        if self.end < self.start:
            raise ValueError("Page end precedes start.")
        return self


class SourceVersion(Record):
    opinionId: Text
    renditionId: Text
    pdfDigest: Digest
    textVersionId: Text
    textDigest: Digest
    pages: list[PageSpan] = Field(default_factory=list)


class SourceReference(Record):
    id: Text
    textVersionId: Text
    quote: Text
    status: Literal["resolved", "unresolved", "ambiguous"]
    start: Annotated[StrictInt, Field(ge=0)] | None = None
    end: Annotated[StrictInt, Field(ge=0)] | None = None

    @model_validator(mode="after")
    def check_location(self):
        if self.status == "resolved":
            if self.start is None or self.end is None or self.end <= self.start:
                raise ValueError("A resolved passage needs nonempty half-open offsets.")
        elif self.start is not None or self.end is not None:
            raise ValueError("Only resolved passages carry offsets.")
        return self


class Evidence(Record):
    sourceRefId: Text
    sourceSupport: Literal["explicit", "inferred", "uncertain"]
    representation: Literal["verbatim", "paraphrased"]
    field: Annotated[str, StringConstraints(pattern=r"^/")] | None = None


Provenance = Annotated[list[Evidence], Field(min_length=1)]
Terms = Annotated[list[Text], Field(min_length=1)]


class ObjectRecord(Record):
    id: Text
    provenance: Provenance


class Actor(ObjectRecord):
    type: Literal["Actor"] = "Actor"
    displayLabel: Text
    actorType: Text
    name: Text | None = None
    aliases: Terms | None = None
    description: Text | None = None


class Occurrence(ObjectRecord):
    type: Literal["Occurrence"] = "Occurrence"
    description: Text
    occurrenceType: Text
    subtype: Text | None = None
    time: TemporalValue | None = None
    location: Location | None = None


class Assertion(ObjectRecord):
    type: Literal["Assertion"] = "Assertion"
    proposition: Text
    assertionTypes: Terms
    polarity: Text | None = None


class CauseOfAction(ObjectRecord):
    type: Literal["CauseOfAction"] = "CauseOfAction"
    label: Text
    legalTheory: Terms | None = None
    countNumber: Text | None = None
    description: Text | None = None


class ClaimForRelief(ObjectRecord):
    type: Literal["ClaimForRelief"] = "ClaimForRelief"
    description: Text
    legalTheory: Terms | None = None
    basisMode: Literal["joint", "alternative"] | None = None


class Remedy(ObjectRecord):
    type: Literal["Remedy"] = "Remedy"
    remedyType: Text
    description: Text
    requestedAmount: Money | None = None


class Proceeding(ObjectRecord):
    type: Literal["Proceeding"] = "Proceeding"
    proceedingType: Text
    description: Text
    title: Text | None = None
    docketIdentifiers: Annotated[list[DocketIdentifier], Field(min_length=1)] | None = None
    startDate: TemporalValue | None = None
    endDate: TemporalValue | None = None


class LegalInstrument(ObjectRecord):
    type: Literal["LegalInstrument"] = "LegalInstrument"
    instrumentType: Text
    description: Text
    title: Text | None = None
    amendmentStatus: Text | None = None
    dates: Annotated[list[InstrumentDate], Field(min_length=1)] | None = None


class Condition(Record):
    key: Key
    description: Text
    provenance: Provenance | None = None


class ConditionGroup(Record):
    relation: Literal["all_required", "alternatives", "weighing_factors"]
    conditionKeys: Annotated[list[Key], Field(min_length=2)]
    provenance: Provenance


class Formulation(Record):
    key: Key
    wording: Text
    scope: Text | None = None
    provenance: Provenance


class LegalRule(ObjectRecord):
    type: Literal["LegalRule"] = "LegalRule"
    description: Text
    ruleTypes: Terms
    conditions: Annotated[list[Condition], Field(min_length=1)] | None = None
    conditionGroups: Annotated[list[ConditionGroup], Field(min_length=1)] | None = None
    consequence: Text | None = None
    scope: Text | None = None
    jurisdiction: Jurisdiction | None = None
    formulations: Annotated[list[Formulation], Field(min_length=1)] | None = None


class CitationAlias(Record):
    literal: Text
    citationSystem: Text | None = None
    pinpoint: Text | None = None


class LegalAuthority(ObjectRecord):
    type: Literal["LegalAuthority"] = "LegalAuthority"
    authorityType: Text
    name: Text
    citation: CitationAlias | None = None
    alternateCitations: Annotated[list[CitationAlias], Field(min_length=1)] | None = None
    jurisdiction: Jurisdiction | None = None
    issuingBody: Text | None = None
    provision: Text | None = None
    date: TemporalValue | None = None
    effectivePeriod: TemporalValue | None = None
    description: Text | None = None


class ReasoningStep(ObjectRecord):
    type: Literal["ReasoningStep"] = "ReasoningStep"
    description: Text
    reasoningTypes: Terms | None = None


class Determination(ObjectRecord):
    type: Literal["Determination"] = "Determination"
    determinationTypes: Terms
    description: Text
    dispositionRole: Literal["overall", "component"] | None = None
    outcome: Text | None = None
    date: TemporalValue | None = None
    awardedAmount: Money | None = None


Node = Annotated[
    Actor | Occurrence | Assertion | CauseOfAction | ClaimForRelief | Remedy | Proceeding |
    LegalInstrument | LegalRule | LegalAuthority | ReasoningStep | Determination,
    Field(discriminator="type"),
]


class Edge(Record):
    id: Text
    predicate: Predicate
    source: Text
    target: Text
    qualifiers: dict[str, Text | TemporalValue] = Field(default_factory=dict)
    provenance: Provenance


class PredicateSpec(Record):
    name: Predicate
    source: Endpoint
    target: Endpoint
    definition: Text


class VocabularySpec(Record):
    vocabulary: Key | Annotated[str, StringConstraints(pattern=r"^[a-z][a-zA-Z0-9]*$")]
    value: Key
    definition: Text
    broaderTerms: list[Key] = Field(default_factory=list)


class ArtifactPin(Record):
    artifactId: Text
    digest: Digest


class ProposalRecord(Record):
    id: Text
    rationale: Text
    evidence: Provenance
    dependencies: list[Text] = Field(default_factory=list)


class VocabularyProposal(ProposalRecord):
    kind: Literal["add_term"]
    term: VocabularySpec


class PredicateProposal(ProposalRecord):
    kind: Literal["add_predicate_pair"]
    signature: PredicateSpec


class ChangeProposal(ProposalRecord):
    kind: Literal["change_record"]
    operation: Literal["add", "update", "retire", "merge", "split", "match_registry"]
    targetIds: Terms
    base: ArtifactPin | None = None
    expectedDigests: dict[Text, Digest] = Field(default_factory=dict)
    replacementIds: Terms | None = None
    conditionMap: dict[Text, Text] | None = None


Proposal = Annotated[VocabularyProposal | PredicateProposal | ChangeProposal, Field(discriminator="kind")]


class Alternative(Record):
    interpretation: Text
    supportingEvidence: list[Evidence] = Field(default_factory=list)
    conflictingEvidence: list[Evidence] = Field(default_factory=list)


class ExtractionDecision(Record):
    id: Text
    question: Text
    targetIds: Terms
    selected: Alternative
    alternatives: Annotated[list[Alternative], Field(min_length=1)]
    rationale: Text


class RegistryPins(Record):
    vocabularies: Text
    relationships: Text
    vocabulariesDigest: Digest
    relationshipsDigest: Digest
    legalRules: Text
    legalAuthorities: Text
    legalRulesDigest: Digest
    legalAuthoritiesDigest: Digest


class RegistryMigration(Record):
    fromPins: RegistryPins
    rationale: Text
    reviewedCandidateDigest: Digest


class Artifact(Record):
    schemaVersion: Literal["0.2"] = "0.2"
    artifactId: Text
    caseId: Key
    kind: Literal["stage2", "stage3", "candidate"]
    createdAt: datetime
    source: SourceVersion
    registryPins: RegistryPins
    registryMigration: RegistryMigration | None = None
    promptRevision: Text
    model: Text | None = None
    modelSettings: dict[str, str | int | float | bool] | None = None
    parent: ArtifactPin | None = None
    nodes: list[Node] = Field(default_factory=list)
    edges: list[Edge] = Field(default_factory=list)
    sourceReferences: list[SourceReference] = Field(default_factory=list)
    decisions: list[ExtractionDecision] = Field(default_factory=list)
    proposals: list[Proposal] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_manifest(self):
        if self.createdAt.utcoffset() is None:
            raise ValueError("createdAt requires a time zone.")
        if (self.parent is None) != (self.kind == "stage2"):
            raise ValueError("Only Stage 2 begins a lineage without a parent.")
        return self


class Finding(Record):
    id: Text
    check: Key
    severity: Literal["error", "review", "info"]
    message: Text
    targetIds: list[Text] = Field(default_factory=list)
    proposalIds: list[Text] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


class VerificationReport(Record):
    artifact: ArtifactPin
    verifier: Literal["python", "independent_semantic"]
    findings: list[Finding]


class ReviewDecision(Record):
    id: Text
    artifact: ArtifactPin
    targetId: Text
    disposition: Literal["accept", "reject", "revise", "defer"]
    reviewer: Text
    rationale: Text
    recordedAt: datetime


class CatalogEvidence(Record):
    document: SourceVersion
    reference: SourceReference
    sourceSupport: Literal["explicit", "inferred", "uncertain"]
    representation: Literal["verbatim", "paraphrased"]


class CanonicalRule(Record):
    id: Text
    revision: Annotated[StrictInt, Field(ge=1)]
    rule: LegalRule
    evidence: Annotated[list[CatalogEvidence], Field(min_length=1)]
    supersedes: Text | None = None
    replacedBy: list[Text] = Field(default_factory=list)


class CanonicalAuthority(Record):
    id: Text
    revision: Annotated[StrictInt, Field(ge=1)]
    authority: LegalAuthority
    evidence: Annotated[list[CatalogEvidence], Field(min_length=1)]
    supersedes: Text | None = None
    replacedBy: list[Text] = Field(default_factory=list)


class RuleCatalog(Record):
    version: Text
    records: list[CanonicalRule]


class AuthorityCatalog(Record):
    version: Text
    records: list[CanonicalAuthority]
