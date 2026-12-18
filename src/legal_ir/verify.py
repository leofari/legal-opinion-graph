"""Structural verification against pinned registries and case-scoped proposals."""
from collections import Counter, defaultdict
import json

from .artifacts import ARTIFACT_ID, RECORD_ID, canonical_bytes, digest, pin
from .models import ChangeProposal, Determination, Finding, LegalRule, TemporalValue, VerificationReport
from .provenance import pointer_exists, resolve_reference, validate_source
from .registries import BANNED_PREDICATES

STAGE2_TYPES = {"Actor", "Occurrence", "Assertion", "CauseOfAction", "ClaimForRelief",
                "Remedy", "Proceeding", "LegalInstrument"}
DISPOSITION_CONTRACT = "live-disposition-v1-"
DISPOSITION_OUTCOMES = {
    "affirmed", "reversed", "vacated", "remanded", "dismissed",
    "modified", "granted", "denied", "partially_granted",
}


def collections(artifact):
    return {
        "object": artifact.nodes, "edge": artifact.edges, "source": artifact.sourceReferences,
        "decision": artifact.decisions, "proposal": artifact.proposals,
    }


class Verification:
    def __init__(self, artifact, registry, text, ancestors=(), pdf_bytes=None, for_acceptance=False):
        self.artifact = artifact
        self.registry = registry
        self.text = text
        self.ancestors = tuple(ancestors)
        self.active = (*self.ancestors, artifact) if artifact.kind == "stage3" else (artifact,)
        self.pdf_bytes = pdf_bytes
        self.for_acceptance = for_acceptance
        self.findings = []
        self.records = {}
        self.nodes = dict(registry.canonical_nodes)
        self.conditions = {}
        self.references = {}
        self.extensions = {}
        self.extension_conflicts = set()
        self.cardinality = Counter()
        self.edge_identities = set()
        self.anchors = {}

    def report(self, check, message, *targets, severity="error", proposals=(), evidence=()):
        self.findings.append(Finding(
            id=f"{self.artifact.artifactId}/finding:{len(self.findings)+1}", check=check,
            severity=severity, message=message, targetIds=list(targets), proposalIds=list(proposals),
            evidence=list(evidence),
        ))

    def check_lineage(self):
        prior = None
        for manifest in (*self.ancestors, self.artifact):
            if ARTIFACT_ID.fullmatch(manifest.artifactId) is None or not manifest.artifactId.startswith(f"{manifest.kind}:{manifest.caseId}:"):
                self.report("artifact_id", "Artifact ID must encode its kind and case.", manifest.artifactId)
            if prior is None:
                allowed = manifest.kind == "stage2"
            else:
                allowed = (prior.kind, manifest.kind) in {
                    ("stage2", "stage3"), ("stage3", "candidate"), ("candidate", "candidate"),
                } and manifest.parent == pin(prior)
            if not allowed:
                self.report("parent_pin", "Supply the exact parent lineage in order.", manifest.artifactId)
            migration = manifest.registryMigration
            changed = prior is not None and manifest.registryPins != prior.registryPins
            if changed or migration is not None:
                if (not changed or manifest.kind != "candidate" or prior.kind != "candidate"
                        or migration is None or migration.fromPins != prior.registryPins
                        or manifest.parent is None or migration.reviewedCandidateDigest != manifest.parent.digest):
                    self.report("registry_migration", "Registry changes require a candidate migration pinned to the reviewed parent.",
                                manifest.artifactId)
            if manifest is self.artifact and manifest.registryPins != self.registry.pins:
                self.report("registry_pin", "Artifact does not match all supplied registry versions and digests.", manifest.artifactId)
            if manifest.caseId != self.artifact.caseId or manifest.source != self.artifact.source:
                self.report("source_pin", "Lineage refers to a different case or source version.", manifest.artifactId)
            prior = manifest
        try:
            validate_source(self.artifact.source, self.text, self.pdf_bytes)
        except ValueError as error:
            self.report("source_pin", str(error))
        if self.for_acceptance and self.artifact.kind != "candidate":
            self.report("candidate_required", "Acceptance-readiness checks require a complete reconciled candidate.")

    def index(self):
        history = {}
        for manifest in self.ancestors:
            for category, records in collections(manifest).items():
                for record in records:
                    if not self.check_record_id(record.id, category, manifest):
                        continue
                    if manifest.kind == "stage2" and record.id in history:
                        self.report("duplicate_id", "Ancestor contains a repeated record ID.", record.id)
                    history[record.id] = record
        if self.artifact.kind == "stage3":
            self.records.update(history)
        self.history = history
        self.local_ids = set()
        allowed_owners = {a.artifactId for a in (*self.ancestors, self.artifact)}
        for category, records in collections(self.artifact).items():
            for record in records:
                if not self.check_record_id(record.id, category, self.artifact, allowed_owners):
                    continue
                if record.id in self.records:
                    self.report("duplicate_id", "Record ID is already used in this graph.", record.id)
                    continue
                self.local_ids.add(record.id)
                self.records[record.id] = record
        known_nodes = [n for a in self.active for n in a.nodes]
        for node in known_nodes:
            if self.records.get(node.id) is not node:
                continue
            self.nodes[node.id] = node
        for node in self.nodes.values():
            if isinstance(node, LegalRule):
                keys = [item.key for item in node.conditions or []]
                if len(set(keys)) != len(keys):
                    self.report("condition_keys", "Condition keys must be unique within a rule revision.", node.id)
                for key in keys:
                    self.conditions[f"{node.id}#condition:{key}"] = node.id
        for manifest in self.active:
            for reference in manifest.sourceReferences:
                if self.records.get(reference.id) is reference:
                    self.references[reference.id] = reference

    def check_record_id(self, identifier, category, manifest, allowed_owners=None):
        components = RECORD_ID.fullmatch(identifier)
        owner = identifier.partition("/")[0]
        owning_manifests = {manifest.artifactId}
        if manifest.kind == "candidate":
            owning_manifests |= allowed_owners or {a.artifactId for a in self.ancestors}
        if not components or components[4] != category or owner not in owning_manifests:
            self.report("record_id", "Record ID has the wrong owner or record type.", identifier)
            return False
        return True

    def evidence(self, uses, owner):
        data = owner.model_dump(mode="json", exclude_none=True)
        for use in uses:
            if use.sourceRefId not in self.references:
                self.report("missing_evidence", f"Evidence reference {use.sourceRefId} is unavailable.", owner.id)
            if use.field is not None and not pointer_exists(data, use.field):
                self.report("evidence_field",
                            f"Evidence field {use.field} is unavailable on this record. "
                            "Use an existing field on the evidence owner or omit the pointer for record-level evidence.",
                            owner.id)

    def anchor(self):
        for reference in self.references.values():
            try:
                anchor = resolve_reference(reference, self.artifact.source, self.text)
                self.anchors[reference.id] = anchor
                if reference.status != "resolved":
                    self.report("anchor_review", f"Stored anchor is {reference.status}. Exact search returned {anchor.status}.",
                                reference.id, severity="error" if self.for_acceptance else "review")
            except ValueError as error:
                self.report("invalid_anchor", str(error), reference.id)

    def proposals(self):
        available = [item for a in self.active for item in a.proposals
                     if self.records.get(item.id) is item]
        for proposal in available:
            before = len(self.findings)
            self.evidence(proposal.evidence, proposal)
            if any(not self.resolves(item) for item in proposal.dependencies):
                self.report("proposal_dependency", "Proposal has an unavailable dependency.", proposal.id)
            if isinstance(proposal, ChangeProposal):
                self.record_change(proposal)
                continue
            if proposal.kind == "add_term":
                term = proposal.term
                key = "term", term.vocabulary, term.value
                group = self.registry.vocabularies.get(term.vocabulary)
                valid = (term.vocabulary in self.registry.node_vocabularies.values() and group is not None
                         and term.value not in {"unknown", "other"} and term.value not in group["values"]
                         and len(set(term.broaderTerms)) == len(term.broaderTerms)
                         and set(term.broaderTerms) <= group["values"].keys())
            else:
                spec = proposal.signature
                key = "predicate", spec.name, spec.source, spec.target
                valid = (spec.name not in BANNED_PREDICATES and spec.source != "LegalRule.condition"
                         and spec.target != "LegalRule.condition" and key[1:] not in self.registry.predicates
                         and not any(name == spec.name and source == spec.target and target == spec.source
                                     for name, source, target in self.registry.predicates))
            if not valid:
                message = "Extension conflicts with the baseline or exceeds the allowed proposal scope."
                if proposal.kind == "add_term" and group and term.value in group["values"]:
                    message = f"{term.value} is already registered in {term.vocabulary}. Remove the duplicate proposal and retain the registered value where it fits."
                self.report("invalid_extension", message, proposal.id)
            if key in self.extensions:
                earlier = self.extensions.pop(key)
                self.extension_conflicts.add(key)
                self.report("duplicate_extension", "Competing proposals declare the same extension.", proposal.id, earlier.id)
            elif key in self.extension_conflicts:
                self.report("duplicate_extension", "Competing proposals declare the same extension.", proposal.id)
            if len(self.findings) == before and key not in self.extension_conflicts:
                self.extensions[key] = proposal

    def record_change(self, proposal):
        if proposal.operation == "add":
            if proposal.base is not None and proposal.base not in [pin(a) for a in self.ancestors]:
                self.report("proposal_base", "Addition proposal pins an unavailable ancestor.", proposal.id)
            if any(target not in self.records for target in proposal.targetIds):
                self.report("unknown_proposal_target", "An addition must carry resolvable provisional records.", proposal.id)
            return
        if proposal.base is None or proposal.base not in [pin(a) for a in self.ancestors]:
            self.report("proposal_base", "A correction must pin its exact base artifact.", proposal.id)
        if set(proposal.expectedDigests) != set(proposal.targetIds):
            self.report("proposal_digest", "Each correction target needs an expected record digest.", proposal.id)
        for target, expected in proposal.expectedDigests.items():
            current = self.records.get(target)
            if current is None or digest(canonical_bytes(current)) != expected:
                self.report("stale_proposal", "Proposal target changed or is absent in this revision.", proposal.id, target, severity="review")
        for replacement in proposal.replacementIds or []:
            if not self.resolves(replacement):
                self.report("unknown_replacement", "Proposed replacement does not resolve.", proposal.id, replacement)
        for old, new in (proposal.conditionMap or {}).items():
            if old not in self.conditions or new not in self.conditions:
                self.report("condition_mapping", "Both sides of a condition mapping must resolve.", proposal.id, old, new)

    def resolves(self, identifier):
        return identifier in self.records or identifier in self.nodes or identifier in self.conditions

    def extension_use(self, key, target):
        proposal = self.extensions.get(key)
        if proposal is None:
            return False
        self.report("pending_extension", "Conforms to a case-scoped proposal. The baseline does not authorize this use.",
                    target, proposals=(proposal.id,), severity="error" if self.for_acceptance else "review")
        return True

    def check_node(self, node, vocabularies):
        self.evidence(node.provenance, node)
        for (kind, field), group in vocabularies.items():
            if kind != node.type:
                continue
            raw = getattr(node, field, None)
            values = raw if isinstance(raw, list) else [raw] if raw else []
            if len(set(values)) != len(values) or ("unknown" in values and len(values) > 1):
                self.report("classification_set", f"Invalid values for {field}.", node.id)
            for value in dict.fromkeys(values):
                if value not in self.registry.vocabularies[group]["values"] and not self.extension_use(("term", group, value), node.id):
                    options = ", ".join(sorted(self.registry.vocabularies[group]["values"]))
                    self.report("unknown_term",
                                f"Unregistered term {value} in {group}. Registered values: {options}. "
                                "Use a fitting registered term or supply a supported case-scoped proposal.", node.id)
        if isinstance(node, LegalRule):
            keys = {condition.key for condition in node.conditions or []}
            formulation_keys = [formulation.key for formulation in node.formulations or []]
            if len(formulation_keys) != len(set(formulation_keys)):
                self.report("formulation_keys", "Formulation keys must be unique within a rule.", node.id)
            for group in node.conditionGroups or []:
                if not set(group.conditionKeys) <= keys or len(group.conditionKeys) != len(set(group.conditionKeys)):
                    self.report("condition_group", "Group must refer to distinct conditions under this rule.", node.id)
            for item in [*(node.conditions or []), *(node.conditionGroups or []), *(node.formulations or [])]:
                self.evidence(item.provenance or [], node)

    def endpoint(self, identifier):
        if identifier in self.conditions:
            return "LegalRule.condition"
        node = self.nodes.get(identifier)
        return node.type if node else None

    def check_edge(self, edge):
        self.evidence(edge.provenance, edge)
        source, target = self.endpoint(edge.source), self.endpoint(edge.target)
        if source is None or target is None:
            self.report("dangling_edge", "Both relationship endpoints must resolve to typed records.", edge.id)
            return
        key = edge.predicate, source, target
        spec = self.registry.predicates.get(key)
        if spec is None:
            if not self.extension_use(("predicate", *key), edge.id):
                compatible = sorted(name for name, left, right in self.registry.predicates
                                    if (left, right) == (source, target))
                hint = (" Registered predicates for these endpoint types: " + ", ".join(compatible) +
                        ". Use one only if it expresses the supported relationship.") if compatible else (
                            " No registered predicate connects these endpoint types in this direction.")
                self.report("unknown_signature", f"Unregistered signature {source} → {edge.predicate} → {target}." + hint,
                            edge.id)
            spec = {}
        if spec.get("symmetric") and edge.source >= edge.target:
            self.report("symmetric_order", "A symmetric edge requires distinct endpoints in lexical order.", edge.id)
        fields = spec.get("qualifiers", {})
        if edge.qualifiers.keys() - fields.keys():
            self.report("qualifier_field", "Edge contains a qualifier outside its exact signature.", edge.id)
        for name, rule in fields.items():
            value = edge.qualifiers.get(name)
            required_when = rule.get("requiredWhen")
            meets_condition = required_when and all(edge.qualifiers.get(k) == v for k, v in required_when.items())
            if value is None:
                if rule["required"] or meets_condition:
                    self.report("missing_qualifier", f"Required qualifier {name} is absent.", edge.id)
                continue
            kind = rule["type"]
            valid = ((kind == "temporal" and isinstance(value, TemporalValue))
                     or (kind == "reference" and isinstance(value, str) and self.endpoint(value) == rule["endpoint"])
                     or (kind in {"enum", "vocabulary"} and isinstance(value, str) and value in rule["values"]))
            if not valid or (required_when and not meets_condition):
                self.report("invalid_qualifier", f"Qualifier {name} is invalid for this edge.", edge.id)
        checks = [spec["targetClassification"]] if "targetClassification" in spec else []
        for name, variants in spec.get("targetClassificationByQualifier", {}).items():
            value = edge.qualifiers.get(name)
            if isinstance(value, str) and value in variants:
                checks.append(variants[value])
        for rule in checks:
            node = self.nodes[edge.target]
            value = getattr(node, rule["field"], None)
            vocabulary = self.registry.node_vocabularies[node.type, rule["field"]]
            if value is None or not self.registry.term_is_a(vocabulary, value, rule["value"]):
                self.report("edge_context", "Target classification is incompatible with the edge or role.", edge.id)
        identity = (key, edge.source, edge.target, json.dumps(edge.model_dump(mode="json")["qualifiers"], sort_keys=True))
        if identity in self.edge_identities:
            self.report("duplicate_edge", "Merge evidence for the same edge and qualifiers.", edge.id)
        self.edge_identities.add(identity)
        if spec.get("maxTargets") is not None:
            counter = (key, edge.source)
            self.cardinality[counter] += 1
            if self.cardinality[counter] > spec["maxTargets"]:
                self.report("cardinality", "Relationship exceeds its allowed target count.", edge.id)

    def stage_contract(self):
        if self.artifact.kind == "stage2":
            for node in self.artifact.nodes:
                if node.type not in STAGE2_TYPES:
                    self.report("stage_scope", "Stage 2 may emit only the eight case-structure types.", node.id)
            if self.artifact.promptRevision.startswith(DISPOSITION_CONTRACT):
                for edge in self.artifact.edges:
                    if edge.predicate in {"allegesElementThrough", "addressesCondition"}:
                        self.report("stage2_element_link",
                                    "Keep the attributed allegation and its claim and conduct links. Add element links in Stage 3.",
                                    edge.id)
        elif self.artifact.kind == "stage3":
            additions = {target for proposal in self.artifact.proposals
                         if isinstance(proposal, ChangeProposal) and proposal.operation == "add"
                         for target in proposal.targetIds}
            for node in self.artifact.nodes:
                if node.type in STAGE2_TYPES and node.id not in additions:
                    self.report("stage_scope", "New Stage 2 objects in Stage 3 require an addition proposal.", node.id)

    def run(self):
        self.check_lineage()
        self.index()
        self.anchor()
        self.proposals()
        self.stage_contract()
        vocabularies = self.registry.node_vocabularies
        for node in self.nodes.values():
            if node.id in self.records:
                self.check_node(node, vocabularies)
        for manifest in self.active:
            for edge in manifest.edges:
                if self.records.get(edge.id) is edge:
                    self.check_edge(edge)
            for decision in manifest.decisions:
                if self.records.get(decision.id) is not decision:
                    continue
                if any(not self.resolves(target) for target in decision.targetIds):
                    self.report("decision_target", "Decision target does not resolve.", decision.id)
                for alternative in [decision.selected, *decision.alternatives]:
                    self.evidence([*alternative.supportingEvidence, *alternative.conflictingEvidence], decision)
        edges = [edge for artifact in self.active for edge in artifact.edges if self.records.get(edge.id) is edge]
        self.check_element_allegations(edges)
        self.check_dispositions(edges)
        return VerificationReport(artifact=pin(self.artifact), verifier="python", findings=self.findings)

    def check_element_allegations(self, edges):
        for source in {edge.source for edge in edges if edge.predicate == "allegesElementThrough"}:
            outgoing = [edge for edge in edges if edge.source == source]
            claims = {edge.target for edge in outgoing if edge.predicate == "concerns"
                      and self.endpoint(edge.target) == "ClaimForRelief"}
            conditions = {edge.target for edge in outgoing if edge.predicate == "addressesCondition"}
            if (len(claims) != 1 or len(conditions) != 1
                    or not any(edge.predicate == "asserts" and edge.target == source for edge in edges)):
                self.report("element_allegation_scope",
                            "Element support requires attribution, one case claim, and one rule condition.",
                            source)

    def check_dispositions(self, edges):
        strict = any(a.promptRevision.startswith(DISPOSITION_CONTRACT)
                     for a in (*self.ancestors, self.artifact))
        determinations = {n.id: n for n in self.nodes.values() if isinstance(n, Determination)}
        outgoing = defaultdict(list)
        for edge in edges:
            if edge.source in determinations:
                outgoing[edge.source].append(edge)
        proceedings = {key: {e.target for e in outgoing[key]
                             if e.predicate == "madeIn" and self.endpoint(e.target) == "Proceeding"}
                       for key in determinations}
        overalls = {}
        for key, node in determinations.items():
            tagged = "appellate_disposition" in node.determinationTypes
            role = node.dispositionRole
            if role is None:
                if strict and tagged:
                    self.report("disposition_role", "Assign an overall or component role to an operative appellate result. Remove the appellate-disposition tag from findings.", key)
                continue
            if not tagged:
                self.report("disposition_role", "A disposition role requires the appellate_disposition type.", key)
            if len(proceedings[key]) != 1:
                self.report("disposition_proceeding", "An appellate disposition must be made in exactly one proceeding.", key)
            if node.outcome not in DISPOSITION_OUTCOMES and (node.outcome is not None or role == "component"):
                self.report("disposition_outcome", "Use an operative disposition outcome. An overall result may omit it when the components have different outcomes.", key)
            parents = [e.target for e in outgoing[key] if e.predicate == "partOfDisposition"]
            if role == "component":
                parent = determinations.get(parents[0]) if len(parents) == 1 else None
                if parent is None or parent.dispositionRole != "overall" or proceedings[key] != proceedings[parent.id]:
                    self.report("disposition_parent", "A component must link to one overall disposition in the same proceeding.", key)
                if not any(
                    (e.predicate in {"affirms", "reverses"} and e.target in determinations)
                    or (e.predicate in {"reviewsOrder", "rulesOn"} and self.endpoint(e.target) == "LegalInstrument")
                    or (e.predicate == "addresses" and self.endpoint(e.target) in
                        {"Assertion", "CauseOfAction", "ClaimForRelief", "Remedy"})
                    for e in outgoing[key]
                ):
                    self.report("disposition_scope", "A component must identify the specific order, ruling, request, claim, remedy, or allegation it disposes of.", key)
            else:
                if parents:
                    self.report("disposition_parent", "An overall appellate disposition cannot be a component of another disposition.", key)
                for proceeding in proceedings[key]:
                    if proceeding in overalls:
                        self.report("disposition_duplicate", "Use one overall disposition per appeal and components for separately resolved branches.", key, overalls[proceeding])
                    overalls[proceeding] = key
                if node.outcome is None:
                    outcomes = {determinations[e.source].outcome for e in edges
                                if e.predicate == "partOfDisposition" and e.target == key
                                and e.source in determinations
                                and determinations[e.source].dispositionRole == "component"}
                    if len(outcomes & DISPOSITION_OUTCOMES) < 2:
                        self.report("disposition_outcome", "An overall disposition without an outcome needs components with different operative outcomes.", key)
            for edge in outgoing[key]:
                if edge.predicate in {"affirms", "reverses"}:
                    expected = {"affirms": "affirmed", "reverses": "reversed"}[edge.predicate]
                    if edge.target not in determinations or edge.target == key or node.outcome != expected:
                        self.report("disposition_target", "The edge must point to a distinct adjudicative result and agree with the disposition outcome.", edge.id)
                    elif proceedings[key] & proceedings[edge.target]:
                        self.report("disposition_target", "An appellate affirmance or reversal must target an earlier ruling outside this appeal.", edge.id)
