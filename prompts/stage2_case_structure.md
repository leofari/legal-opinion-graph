# Stage 2: Case structure extraction

Use the [shared extraction contract](extraction_contract.md), the pinned artifact schema, and the Stage 2 input manifest. Identify the factual and procedural structure material to the issues the opinion discusses.

Emit Actors, Occurrences, Assertions, CausesOfAction, ClaimsForRelief, Remedies, Proceedings and LegalInstruments, plus typed relationships and evidence.

- Preserve the sequence of procedural acts, proceedings, operative pleading versions, and material motions. Keep the document, procedural event, and later judicial result distinct. Represent the supported procedural act as an Occurrence subtype.
- Identify counts within their pleading versions and the asserted bases for relief within counts where known. Preserve the grouping of acts for each claim when supported. Include material allegations, denials and factual context. Use the actionable-basis link only when the opinion supports it.
- Represent separately asserted bases for relief as separate claims under the same count. Represent separately described acts within a single claim when the source groups them as one basis.
- Record the scope of requests for relief and any amount or currency the source specifies. A general prayer belongs to the pleading. Track party roles in the proceeding or on the specific motion.
- Keep disputed actor responsibility in attributed Assertions with the identified occurrences. Include supported details relevant to opposing accounts.
- Preserve the party's attributed allegation with `asserts`, and use `concerns` to connect it to the conduct and to the supported ClaimForRelief when known. Record an express argument about a claim element in the assertion text. Stage 3 supplies `addressesCondition` and `allegesElementThrough` after the specific rule condition is available.
- Leave judicial analysis and adopted determinations to Stage 3. Represent the relevant procedural acts, motions and orders as factual structure.
- Alongside the provisional result, emit source references, material decision records, and exact proposals for supported but unregistered classifications or connections.

Use `kind=stage2`. The run manifest supplies case, source, registry pins, prompt revision and attempt namespace.
