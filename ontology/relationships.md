# Relationship contract

The [relationship registry](relationships.yaml) owns exact signatures and the [generated predicate dictionary](predicate_dictionary.md) is the browsable reference. A signature is the predicate name plus the source and target types. A name may have several explicit signatures.

## Canonical direction

Every connection has one stored direction for its meaning and endpoint types. “The complaint contained a count” and “the count was pleaded in the complaint” both produce `CauseOfAction → pleadedIn → LegalInstrument` when supported. Graph queries traverse the stored edge in either direction. Store or export a single edge. Earlier reverse names are historical input for review when migrating; they are absent from extraction prompts and output.

A signature can explicitly declare symmetry on a same-type pair. Store the lexically smaller distinct ID first for `contradicts`. A scoped role or ordering can make an apparently reversible relation directional. For example, `correspondsTo` runs from the later pleaded count to the earlier one where their correspondence and ordering are supported. `precedes` records supported event ordering.

## Broader predicates

A narrower predicate can declare a broader predicate with the same endpoints, direction, qualifiers, and scope. A query can include the registered descendants while returning the stored specific predicate. `reliesOnAuthority` is a narrower way of invoking an authority through reasoning under `citesAuthority`. Parentage does not add a stored edge, imply general transitivity between graph nodes, or establish new facts. Check hierarchy cycles and qualifier compatibility at load time. The dictionary lists both directions of the hierarchy as navigation metadata.

## Exact signatures and qualifiers

An edge has an ID, its endpoints, one predicate, typed qualifiers where that signature allows them, and evidence of the relation. Use key-value qualifiers defined in the registry and keep their values within the declared enum, vocabulary, reference type, or TemporalValue. Qualifiers participate in edge identity. Merge evidence across repeated uses of the same signature, endpoints, and qualifier values. A matter-wide role can qualify `participatesIn`. A moving or opposing role targets the particular motion via `participatesInMotion`, whose target must classify as a motion or registered subtype. A role must be supported by the source. Scope cardinality rules apply to the exact signature.

A supported connection outside the registry can yield a case-scoped exact predicate proposal. Vague associations yield no edge. Internal rule conditions are a separately typed target for signatures that explicitly permit them.

## Attribution and judicial adoption

Use an Assertion for a party's allegation. Link its source Actor through `asserts`. For disputed direction or performance, `allegesDirectionBy` and `allegesPerformanceBy` point from the Assertion to the alleged Actor with a required Occurrence reference. This identifies which event the allegation concerns even when a statement discusses several events. A graph query may present a directed or performed allegation together with the originating Assertion and its provenance. Preserve that assertion when presenting the derived view.

Use direct `Actor → directs/performs → Occurrence` when the source expressly identifies the conduct as undisputed or the adjudicator adopts a finding. The edge requires a `basis` and, for an adopted finding, the Determination reference. The semantic verifier checks the evidence and scope of that finding. Generic `involvesActor` describes a specifically evidenced involvement where a more precise active predicate does not apply. It carries no assertion of performance, direction, or liability.

`usesPremise` links a ReasoningStep to an Assertion and records whether the step adopted the premise for its reasoning, assumed it for analysis, or considered it without adoption. A court's response to an issue can be a Determination that `addresses` the identified subject. The reasoning supporting a conclusion can point to it via `supportsConclusion`.

When an opinion identifies the conduct alleged to supply a claim element, make an attributed Assertion for that claim and condition. Use `concerns` to identify the ClaimForRelief, `addressesCondition` for the LegalRule condition, and `allegesElementThrough` for the supporting Occurrence. The party points to the Assertion through `asserts`. This preserves case scope while sharing rule conditions across cases. Omit an element link if the opinion leaves the support unclear. A court finding has its own determinations and evidence.

Stage 2 keeps the attributed Assertion and its ordinary `concerns` links to the conduct and claim. Stage 3 adds `addressesCondition` and `allegesElementThrough` when the specific legal condition and claim scope are clear.

## Pleading, count, claim and disposition

- A count belongs to at most one pleaded instrument version. A pleading can contain many counts. Record the link when identified.
- A separately articulated basis for relief can be represented with or without an identified count. Each ClaimForRelief has at most one parent count in this baseline. Each count can contain multiple claims.
- A claim can have many `basedOn` edges. Use these for conduct alleged to supply the basis for relief. Preserve the stated joint or alternative structure in `basisMode` when the source establishes it. Use an attributed Assertion and its evidence for disputed characterization. Conduct discussed only as evidence can be linked from the relevant Assertion or ReasoningStep.
- Attach the general prayer for relief to the instrument with `requestedIn`. Use `seeks` only for claims or counts to which the request is explicitly scoped. Preserve the requested amount on Remedy and the awarded amount on the scoped Determination.
- Distinguish a trial ruling from its appellate treatment. Use specific disposition edges such as `affirms` or `reverses`. Separately supported branches can point to their overall disposition through `partOfDisposition`.
- For appellate results with explicit roles, `partOfDisposition` points from a component to the overall result of the same appeal. Use `madeIn` on both determinations. Use `affirms` and `reverses` to target an earlier adjudicative result.
- When review concerns specific allegations within a claim, keep each identifiable challenged passage as an attributed Assertion with its own evidence. Link the ruling to the relevant assertions with `addresses`. Use separate claims when the source supports independently asserted bases for relief under a shared count.
- Use `reviewsOrder` from a Determination to the specific LegalInstrument under review, including jurisdictional dismissals. Use `awardsCostsTo` from a costs Determination to each identified beneficiary. The same award can point to several beneficiaries with allocation unspecified.
