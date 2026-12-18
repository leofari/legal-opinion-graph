# Predicate dictionary

Relationship registry version `0.2.1`.

Every signature has one canonical direction. Browse from either endpoint.
For a broader query, include its narrower signatures while preserving the stored predicate.

### `addressedIn` · ReasoningStep → Proceeding

Reasoning is advanced or conducted in a proceeding.

### `addresses` · Determination → Assertion

Court evaluates or resolves an asserted proposition.

### `addresses` · Determination → CauseOfAction

Court decides an identifiable question concerning the count.

### `addresses` · Determination → ClaimForRelief

Court decides an identifiable question concerning the claim.

### `addresses` · Determination → Occurrence

Court makes a determination concerning the occurrence.

### `addresses` · Determination → Remedy

Court grants, denies, modifies, or otherwise evaluates the remedy.

### `addressesCondition` · Assertion → LegalRule.condition

Assertion concerns a particular rule condition.

### `addressesCondition` · Determination → LegalRule.condition

Determination concerns a particular rule condition.

### `addressesRule` · Determination → LegalRule

Determination concerns a legal rule.

### `advancedDuring` · Assertion → Proceeding

Assertion is advanced in a proceeding.

### `advancedIn` · Assertion → LegalInstrument

Assertion is advanced or recorded in an instrument.

### `advances` · Actor → ReasoningStep

Actor advances or conducts reasoning.

### `affiliatedWith` · Actor → Actor

The source Actor holds an identified affiliation with the target Actor or institution.

Qualifiers · `role` (optional)

### `affirms` · Assertion → Assertion

Assertion affirms another proposition.

### `affirms` · Determination → Determination

Determination affirms an earlier adjudicative result.

### `allegesDirectionBy` · Assertion → Actor

The Assertion identifies the target Actor as the person who allegedly directed the specified occurrence.

Qualifiers · `occurrence` (required)

### `allegesElementThrough` · Assertion → Occurrence

An attributed allegation identifies the occurrence said to supply the specific claim element addressed by the assertion. This link does not establish judicial adoption.

Broader predicates · concerns  
Narrower predicates · None

### `allegesPerformanceBy` · Assertion → Actor

The Assertion identifies the target Actor as the person who allegedly performed the specified occurrence.

Qualifiers · `occurrence` (required)

### `amends` · LegalInstrument → LegalInstrument

Instrument amends an earlier instrument.

### `appliesRule` · ReasoningStep → LegalRule

Reasoning applies a rule.

### `arisesFrom` · Proceeding → Proceeding

Proceeding originates from another identifiable legal process.

### `assertedAgainst` · CauseOfAction → Actor

Party against whom the count or claim is asserted.

### `assertedAgainst` · ClaimForRelief → Actor

Party against whom the count or claim is asserted.

### `assertedBy` · CauseOfAction → Actor

Party asserts the count or claim.

### `assertedBy` · ClaimForRelief → Actor

Party asserts the count or claim.

### `asserts` · Actor → Assertion

Actor advances an attributed proposition.

### `awardsCostsTo` · Determination → Actor

The determination identifies the actor as a beneficiary of a costs award. Several recipients can share a single award with allocation unspecified.

### `basedOn` · ClaimForRelief → Occurrence

Conduct allegedly supplies a basis for relief.

Qualifiers · `disputedBy` (optional)

### `challenges` · Assertion → Assertion

Assertion contests another proposition.

### `challenges` · LegalInstrument → CauseOfAction

Instrument challenges a particular count or claim.

### `challenges` · LegalInstrument → ClaimForRelief

Instrument challenges a particular count or claim.

### `challenges` · ReasoningStep → Assertion

Reasoning challenges a proposition or argument.

### `challenges` · ReasoningStep → ReasoningStep

Reasoning challenges a proposition or argument.

### `cites` · LegalAuthority → LegalAuthority

Authority cites another authority.

### `citesAuthority` · ReasoningStep → LegalAuthority

The reasoning identifies or invokes the authority, including expressly relying on it.

Broader predicates · None  
Narrower predicates · reliesOnAuthority

### `concerns` · Assertion → Actor

Identifies the subject of the assertion.

### `concerns` · Assertion → CauseOfAction

Assertion concerns the count.

### `concerns` · Assertion → ClaimForRelief

Assertion concerns the claim.

### `concerns` · Assertion → LegalAuthority

An attributed proposition concerns the authority.

### `concerns` · Assertion → LegalInstrument

Identifies the subject of the assertion.

### `concerns` · Assertion → Occurrence

Assertion concerns the occurrence.

Broader predicates · None  
Narrower predicates · allegesElementThrough

### `concerns` · Assertion → Remedy

Assertion concerns the requested remedy.

### `concerns` · ReasoningStep → CauseOfAction

Reasoning addresses the count.

### `concerns` · ReasoningStep → ClaimForRelief

Reasoning addresses the claim.

### `concerns` · ReasoningStep → Occurrence

Occurrence is relevant to an identifiable reasoning step.

### `concerns` · ReasoningStep → Remedy

Reasoning concerns the remedy or its availability.

### `contradicts` · Assertion → Assertion

Propositions are substantively incompatible.

Symmetric. Store the lexically smaller endpoint first.

### `correspondsTo` · CauseOfAction → CauseOfAction

The source-supported count in the later pleading corresponds to the count in the earlier pleading.

### `correspondsToInstrument` · LegalAuthority → LegalInstrument

Authority corresponds to a document represented as a LegalInstrument.

### `denies` · Assertion → Assertion

Assertion expressly denies another proposition.

### `dependsOn` · LegalRule → LegalRule

Rule's operation depends on another rule.

### `directedToward` · Occurrence → Actor

Conduct is directed toward an actor.

### `directs` · Actor → Occurrence

Actor is described as directing or arranging conduct. Use this direct edge only for an expressly undisputed act or an adopted finding.

Qualifiers · `basis` (required), `determination` (required when basis is adopted_finding)

### `distinguishes` · LegalAuthority → LegalAuthority

Authority distinguishes another authority.

### `drawsOn` · ReasoningStep → ReasoningStep

Reasoning draws on another step.

### `employs` · Actor → Actor

Actor employs another actor.

Qualifiers · `period` (optional)

### `establishesRule` · LegalAuthority → LegalRule

Authority establishes or authoritatively articulates a rule.

### `evaluatesCondition` · ReasoningStep → LegalRule.condition

Reasoning evaluates a rule condition.

### `excepts` · LegalRule → LegalRule

Rule creates an exception to another rule.

### `filedIn` · LegalInstrument → Proceeding

Instrument is filed in a proceeding.

### `files` · Actor → LegalInstrument

Actor files a legal instrument.

### `follows` · LegalAuthority → LegalAuthority

Judicial authority expressly follows another authority.

### `governedBy` · CauseOfAction → LegalRule

Rule governs evaluation of the count or claim.

### `governedBy` · ClaimForRelief → LegalRule

Rule governs evaluation of the count or claim.

### `heardBy` · Proceeding → Actor

Court or tribunal hears the proceeding.

### `interprets` · LegalAuthority → LegalAuthority

Authority interprets another legal source.

### `interprets` · LegalRule → LegalRule

Rule clarifies or interprets another rule.

### `interpretsRule` · LegalAuthority → LegalRule

Authority interprets or clarifies a rule.

### `interpretsRule` · ReasoningStep → LegalRule

Reasoning interprets a rule.

### `involvesActor` · Occurrence → Actor

Actor is involved in conduct without a more specific supported role.

### `involvesInstrument` · Occurrence → LegalInstrument

Occurrence concerns the creation, filing, execution, issuance, service, or use of an instrument.

### `issuedIn` · LegalInstrument → Proceeding

Instrument is issued in a proceeding.

### `issues` · Actor → LegalInstrument

Court or authorized actor issues an instrument.

### `limits` · LegalRule → LegalRule

Rule restricts another rule's scope.

### `madeIn` · Determination → Proceeding

Determination is made in a proceeding.

### `makesDetermination` · Actor → Determination

Adjudicator adopts a determination.

### `modifies` · Determination → Determination

Determination modifies an earlier result.

### `modifies` · LegalAuthority → LegalAuthority

Authority modifies another authority.

### `occursIn` · Occurrence → Proceeding

Occurrence takes place within an identified proceeding.

### `overrules` · LegalAuthority → LegalAuthority

Authority overrules an earlier decision.

### `partOf` · ClaimForRelief → CauseOfAction

Claim belongs to a pleaded count.

Maximum targets per source · 1

### `partOf` · LegalAuthority → LegalAuthority

Authority is a component of a broader authority.

### `partOf` · Occurrence → Occurrence

Occurrence is a component of a broader event or course of conduct.

### `partOfDisposition` · Determination → Determination

Narrower determination is part of a broader disposition.

### `participatesIn` · Actor → Proceeding

Actor participates in a proceeding, with contextual role.

Qualifiers · `role` (required)

### `participatesInMotion` · Actor → LegalInstrument

Actor occupies the stated procedural role on the particular motion.

Qualifiers · `role` (required)

### `partyTo` · Actor → LegalInstrument

Actor is a party to an applicable agreement or instrument.

### `performs` · Actor → Occurrence

Actor is described as performing conduct. Use this direct edge only for an expressly undisputed act or an adopted finding.

Qualifiers · `basis` (required), `determination` (required when basis is adopted_finding)

### `pleadedIn` · CauseOfAction → LegalInstrument

Count appears in a pleading.

Maximum targets per source · 1

### `precedes` · Occurrence → Occurrence

First occurrence takes place before the second.

### `presidedOverBy` · Proceeding → Actor

Identifiable adjudicator presides over the proceeding.

### `qualifies` · Assertion → Assertion

Assertion limits or modifies another proposition.

### `qualifies` · LegalRule → LegalRule

Rule qualifies another rule or particular condition.

### `qualifies` · LegalRule → LegalRule.condition

Rule qualifies another rule or particular condition.

### `recordedIn` · Determination → LegalInstrument

Determination is recorded in an instrument.

### `reliesOnAuthority` · ReasoningStep → LegalAuthority

Reasoning substantively relies on an authority.

Broader predicates · citesAuthority  
Narrower predicates · None

### `replaces` · CauseOfAction → CauseOfAction

A later count replaces an earlier pleaded count.

### `represents` · Actor → Actor

Actor acts as legal representative for another actor.

### `requestedIn` · Remedy → LegalInstrument

Relief is requested in an identifiable instrument.

### `requests` · Actor → Remedy

Actor requests identifiable relief.

### `respondsTo` · LegalInstrument → LegalInstrument

Instrument responds formally to another instrument.

### `reverses` · Determination → Determination

Determination reverses an earlier adjudicative result.

### `reviews` · Proceeding → Proceeding

Appellate proceeding reviews a lower proceeding's decision.

### `reviewsOrder` · Determination → LegalInstrument

The determination identifies a specific order as the subject of appellate or other review. The link applies to jurisdictional dispositions as well as merits rulings.

### `rulesOn` · Determination → LegalInstrument

Determination resolves an identifiable motion or procedural request.

### `seeks` · CauseOfAction → Remedy

Count or claim is associated with requested relief.

### `seeks` · ClaimForRelief → Remedy

Count or claim is associated with requested relief.

### `subruleOf` · LegalRule → LegalRule

Rule forms a distinct component of a broader legal framework.

### `supersedes` · LegalAuthority → LegalAuthority

Authority or legal version supersedes another.

### `supersedes` · LegalInstrument → LegalInstrument

Instrument supersedes an earlier instrument.

### `supportedBy` · ClaimForRelief → Assertion

Attributed proposition supports the asserted claim.

### `supports` · Assertion → Assertion

Assertion is advanced in support of another proposition.

### `supports` · Determination → Determination

Adopted conclusion supports another adopted conclusion.

### `supportsConclusion` · ReasoningStep → Assertion

Reasoning supports a proposition or adopted conclusion.

### `supportsConclusion` · ReasoningStep → Determination

Reasoning supports a proposition or adopted conclusion.

### `supportsRule` · LegalAuthority → LegalRule

Authority provides support for a rule.

### `usesPremise` · ReasoningStep → Assertion

Reasoning uses an attributed proposition.

Qualifiers · `mode` (required)

### `vacates` · Determination → Determination

Determination vacates an earlier result.
