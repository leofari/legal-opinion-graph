"""Export one immutable candidate and its pinned registries as a Neo4j bundle."""
from collections import defaultdict
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import unicodedata
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

REGISTRIES = {
    "relationships": "ontology/relationships.yaml",
    "vocabularies": "ontology/vocabularies.yaml",
    "legalRules": "registries/legal_rules/catalog.json",
    "legalAuthorities": "registries/legal_authorities/catalog.json",
}
SYMBOL = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,85}")
CONDITION = "#condition:"


def json_text(record):
    return json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(data):
    return sha256(data).hexdigest()


def pinned_registry(root, pins, name):
    path = Path(root) / REGISTRIES[name]
    version, expected = pins[name], pins[name + "Digest"]
    if not VERSION.fullmatch(version):
        raise ValueError("The candidate has an invalid registry version.")
    historical = path.parent / "history" / version / path.name
    for candidate in (path, historical):
        if candidate.is_file():
            data = candidate.read_bytes()
            if digest(data) == expected:
                record = json.loads(data)
                if record.get("registryVersion", record.get("version")) == version:
                    return data, record
    raise ValueError(f"The pinned {name} registry ({version}) is unavailable.")


def canonical_records(catalogs):
    for name, wrapper in (("legalRules", "rule"), ("legalAuthorities", "authority")):
        for entry in catalogs[name]["records"]:
            yield name, entry, entry[wrapper]


def catalog_endpoints(root, artifact):
    required = {edge[side].split(CONDITION, 1)[0] for edge in artifact["edges"] for side in ("source", "target")
                if edge[side].startswith(("rule:", "authority:"))}
    if not required:
        return []
    catalogs = {name: pinned_registry(root, artifact["registryPins"], name)[1]
                for name in ("legalRules", "legalAuthorities")}
    return [node for _, _, node in canonical_records(catalogs) if node["id"] in required]


def scalar_properties(record, prefix=""):
    """Expose scalars and simple lists, preserving the source record in JSON too."""
    properties = {}
    for key, value in record.items():
        name = prefix + key[:1].upper() + key[1:] if prefix else key
        if not SYMBOL.fullmatch(name):
            continue
        if isinstance(value, dict):
            properties.update(scalar_properties(value, name))
        elif type(value) in (str, bool, int, float):
            properties[name] = value
        elif isinstance(value, list) and (not value or type(value[0]) in (str, bool, int, float)
                                         and all(type(item) is type(value[0]) for item in value)):
            properties[name] = value
    return properties


def citation_key(literal):
    normalized = unicodedata.normalize("NFKC", literal).casefold()
    return " ".join(re.sub(r"[^\w]+", " ", normalized).split())


def slug(name):
    if not SYMBOL.fullmatch(name):
        raise ValueError(f"Unsupported Neo4j label or property name: {name!r}.")
    return "`" + name + "`"


def literal(value):
    if isinstance(value, dict):
        return "{" + ", ".join(f"{slug(key)}: {literal(item)}" for key, item in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(literal(item) for item in value) + "]"
    return json.dumps(value, ensure_ascii=True, allow_nan=False)


class Projection:
    def __init__(self):
        self.nodes = {}
        self.edges = {}

    def node(self, identifier, labels, record=None, **fields):
        properties = scalar_properties(record or {})
        properties.update(fields, graphId=identifier)
        if record is not None:
            properties["recordJson"] = json_text(record)
        row = {"graphId": identifier, "labels": tuple(labels), "properties": properties}
        if self.nodes.setdefault(identifier, row) != row:
            raise ValueError(f"Conflicting graph records for {identifier}.")
        return identifier

    def edge(self, identifier, source, predicate, target, record=None, **fields):
        if source not in self.nodes or target not in self.nodes:
            raise ValueError(f"Missing endpoint for relationship {identifier}.")
        properties = scalar_properties(record or {})
        properties.update(fields, graphId=identifier)
        if record is not None:
            properties["recordJson"] = json_text(record)
        row = {"graphId": identifier, "source": source, "target": target, "type": predicate, "properties": properties}
        if self.edges.setdefault(identifier, row) != row:
            raise ValueError(f"Conflicting graph relationships for {identifier}.")
        return identifier

    def membership(self, source, predicate, target, **fields):
        self.edge(f"{source}|{predicate}|{target}", source, predicate, target, **fields)

    def reference(self, identifier, reference, source, **fields):
        start, end = reference.get("start"), reference.get("end")
        pages = [page["physicalPage"] for page in source.get("pages", [])
                 if start is not None and end is not None and page["start"] < end and page["end"] > start]
        return self.node(identifier, ["SourceReference"], reference, physicalPages=pages,
                         opinionId=source["opinionId"], renditionId=source["renditionId"],
                         pdfDigest=source["pdfDigest"], **fields)

    def evidence(self, owner, entries, references):
        for index, entry in enumerate(entries):
            target = references[entry["sourceRefId"]]
            self.edge(f"{owner}|evidence:{index}", owner, "HAS_EVIDENCE", target, entry)

    def object(self, identifier, record, references, **scope):
        name = record["type"]
        labels = [name]
        if scope.get("origin") == "canonical":
            labels.append("CanonicalRule" if name == "LegalRule" else "CanonicalAuthority")
        else:
            labels.append("CaseRecord")
        if name == "Determination":
            disposition_label = {"overall": "OverallDisposition", "component": "DispositionComponent"}.get(
                record.get("dispositionRole"))
            if disposition_label:
                labels.append(disposition_label)
        self.node(identifier, labels, record, **scope)
        self.evidence(identifier, record.get("provenance", []), references)
        endpoints = {record["id"]: identifier}
        nested_scope = {key: value for key, value in scope.items() if key in
                        ("origin", "caseId", "candidateDigest", "canonicalId", "canonicalRevision")}
        for condition in record.get("conditions") or []:
            suffix = CONDITION + condition["key"]
            target = self.node(identifier + suffix, ["RuleCondition"], condition,
                               irId=record["id"] + suffix, **nested_scope)
            self.membership(identifier, "HAS_CONDITION", target)
            self.evidence(target, condition.get("provenance") or [], references)
            endpoints[record["id"] + suffix] = target
        for index, group in enumerate(record.get("conditionGroups") or []):
            target = self.node(f"{identifier}|condition-group:{index}", ["RuleConditionGroup"], group, **nested_scope)
            self.membership(identifier, "HAS_CONDITION_GROUP", target)
            self.evidence(target, group["provenance"], references)
            for key in group["conditionKeys"]:
                self.membership(target, "HAS_MEMBER_CONDITION", endpoints[record["id"] + CONDITION + key])
        for form in record.get("formulations") or []:
            target = self.node(identifier + "|formulation:" + form["key"], ["RuleFormulation"], form, **nested_scope)
            self.membership(identifier, "HAS_FORMULATION", target)
            self.evidence(target, form["provenance"], references)
        citations = ([record["citation"]] if record.get("citation") else []) + (record.get("alternateCitations") or [])
        for index, alias in enumerate(citations):
            target = self.node(f"{identifier}|citation:{index}", ["CitationAlias"], alias,
                               normalized=citation_key(alias["literal"]), **nested_scope)
            self.membership(identifier, "HAS_CITATION_ALIAS", target)
        return endpoints


def ancestors(key, signatures):
    pending, seen = [key], set()
    while pending:
        item = pending.pop()
        if item not in seen:
            seen.add(item)
            pending.extend((name, *item[1:]) for name in signatures.get(item, {}).get("broaderPredicates", []))
    return sorted(item[0] for item in seen)


def predicate_graph(graph, registry, snapshot):
    signatures = {(predicate, spec["source"], spec["target"]): spec
                  for predicate, entries in registry["predicates"].items() for spec in entries}
    ids = {}
    for key, spec in signatures.items():
        predicate, source, target = key
        ids[key] = graph.node(snapshot + "|" + "|".join(key), ["PredicateSignature"], spec,
                              predicate=predicate, sourceType=source, targetType=target)
        graph.membership(snapshot, "HAS_SIGNATURE", ids[key])
    for key, spec in signatures.items():
        for parent in spec.get("broaderPredicates", []):
            graph.membership(ids[key], "NARROWER_THAN", ids[(parent, *key[1:])])
    return signatures, ids


def vocabulary_graph(graph, registry, snapshot):
    for group_name, group in registry["vocabularies"].items():
        container = graph.node(snapshot + "|" + group_name, ["VocabularyGroup"], group, name=group_name)
        graph.membership(snapshot, "HAS_VOCABULARY", container)
        terms = {}
        for term, definition in group["values"].items():
            terms[term] = graph.node(container + "|" + term, ["VocabularyTerm"], definition,
                                     term=term, vocabulary=group_name)
            graph.membership(container, "HAS_TERM", terms[term])
        for term, definition in group["values"].items():
            broader = definition.get("broaderTerms", []) + ([definition["broaderTerm"]] if "broaderTerm" in definition else [])
            for parent in broader:
                graph.membership(terms[term], "NARROWER_TERM_THAN", terms[parent])


def endpoint_type(graph, graph_id):
    primary = graph.nodes[graph_id]["labels"][0]
    return "LegalRule.condition" if primary == "RuleCondition" else primary


def native_edge(graph, edge, owner, endpoints, references, signatures, signature_ids, **scope):
    source, target = (endpoints[edge[field]] for field in ("source", "target"))
    actual = edge["predicate"]
    key = actual, endpoint_type(graph, source), endpoint_type(graph, target)
    evidence = [references[entry["sourceRefId"]] for entry in edge["provenance"]]
    signature = {"signatureGraphId": signature_ids[key]} if key in signature_ids else {}
    graph.edge(owner + "|" + edge["id"], source, actual, target, edge, irId=edge["id"],
               evidenceGraphIds=evidence, predicateStatus="registered" if signature else "provisional",
               queryPredicates=ancestors(key, signatures), **signature, **scope)


def catalog_references(graph, evidence, owner):
    return {item["reference"]["id"]: graph.reference(owner + "|" + item["reference"]["id"],
            item["reference"], item["document"], origin="canonical") for item in evidence}


def project(artifact, data_digest, registries):
    graph = Projection()
    pins = artifact["registryPins"]
    case_meta = {"caseId": artifact["caseId"], "candidateDigest": data_digest, "origin": "case"}
    case = graph.node("candidate:" + data_digest, ["CaseRevision"], artifactId=artifact["artifactId"],
                      reviewStatus="candidate", **case_meta)
    snapshots = {}
    for name, registry in registries.items():
        registry_id = f"registry:{name}:{pins[name + 'Digest']}"
        snapshots[name] = graph.node(registry_id, ["RegistrySnapshot"], name=name, version=pins[name],
                                     digest=pins[name + "Digest"])
        graph.membership(case, "PINNED_REGISTRY", registry_id)
    signatures, signature_ids = predicate_graph(graph, registries["relationships"], snapshots["relationships"])
    vocabulary_graph(graph, registries["vocabularies"], snapshots["vocabularies"])
    endpoints = {}
    canon = list(canonical_records(registries))
    for name, entry, record in canon:
        identifier = "canonical:" + record["id"]
        refs = catalog_references(graph, entry["evidence"], identifier)
        endpoints.update(graph.object(identifier, record, refs, origin="canonical",
                                      canonicalId=entry["id"], canonicalRevision=entry["revision"]))
        graph.membership(snapshots[name], "PUBLISHES", identifier)
    for _, entry, record in canon:
        for target in entry.get("replacedBy", []):
            if target in endpoints:
                graph.membership(endpoints[record["id"]], "REPLACED_BY", endpoints[target])
        predecessor = entry.get("supersedes")
        if predecessor in endpoints:
            graph.membership(endpoints[record["id"]], "SUPERSEDES", endpoints[predecessor])
    for name in ("legalRules", "legalAuthorities"):
        for entry in registries[name].get("relationships", []):
            owner = snapshots[name] + "|" + pins["relationshipsDigest"]
            refs = catalog_references(graph, entry["evidence"], owner + "|" + entry["edge"]["id"])
            native_edge(graph, entry["edge"], owner, endpoints, refs, signatures, signature_ids,
                        origin="canonical", registryGraphId=snapshots[name])

    refs = {ref["id"]: graph.reference(case + "|" + ref["id"], ref, artifact["source"], **case_meta)
            for ref in artifact["sourceReferences"]}
    for record in artifact["nodes"]:
        identifier = case + "|" + record["id"]
        endpoints.update(graph.object(identifier, record, refs, **case_meta))
        graph.membership(case, "HAS_RECORD", identifier)
    for edge in artifact["edges"]:
        native_edge(graph, edge, case, endpoints, refs, signatures, signature_ids, **case_meta)
    for proposal in artifact["proposals"]:
        identifier = graph.node(case + "|" + proposal["id"], ["ExtractionProposal"], proposal,
                                reviewStatus="proposed", **case_meta)
        graph.membership(case, "HAS_PROPOSAL", identifier)
        graph.evidence(identifier, proposal["evidence"], refs)
        for predicate, key in (("PROPOSES_CHANGE_TO", "targetIds"), ("PROPOSES_REPLACEMENT", "replacementIds")):
            for target in proposal.get(key) or []:
                if target in endpoints:
                    graph.membership(identifier, predicate, endpoints[target])
    return graph


SCHEMA = """CREATE CONSTRAINT legal_ir_graph_id IF NOT EXISTS FOR (n:IRRecord) REQUIRE n.graphId IS UNIQUE;
CREATE INDEX legal_ir_case_revision IF NOT EXISTS FOR (n:CaseRevision) ON (n.caseId, n.candidateDigest);
CREATE INDEX legal_ir_citation_key IF NOT EXISTS FOR (n:CitationAlias) ON (n.normalized);
CREATE INDEX legal_ir_canonical_rule IF NOT EXISTS FOR (n:CanonicalRule) ON (n.canonicalId, n.canonicalRevision);
CREATE INDEX legal_ir_canonical_authority IF NOT EXISTS FOR (n:CanonicalAuthority) ON (n.canonicalId, n.canonicalRevision);
CREATE INDEX legal_ir_predicate_lookup IF NOT EXISTS FOR (n:PredicateSignature) ON (n.predicate, n.sourceType, n.targetType);
CREATE FULLTEXT INDEX legal_ir_rule_text IF NOT EXISTS FOR (n:LegalRule|RuleCondition|RuleFormulation)
  ON EACH [n.description, n.wording, n.scope, n.consequence];
"""


def import_script(graph):
    statements = [SCHEMA, ":begin"]
    node_groups = defaultdict(list)
    for row in graph.nodes.values():
        node_groups[row["labels"]].append({"id": row["graphId"], "props": row["properties"]})
    edge_groups = defaultdict(list)
    for row in graph.edges.values():
        edge_groups[row["type"]].append({"fromId": row["source"], "toId": row["target"],
                                        "id": row["graphId"], "props": row["properties"]})
    for labels, rows in sorted(node_groups.items()):
        tags = "".join(":" + slug(label) for label in labels)
        for offset in range(0, len(rows), 100):
            statements.append(
                f"UNWIND {literal(rows[offset:offset+100])} AS row\n"
                f"MERGE (n:IRRecord {{graphId: row.id}})\n"
                f"ON CREATE SET n += row.props\nSET n{tags};"
            )
    for predicate, rows in sorted(edge_groups.items()):
        for offset in range(0, len(rows), 100):
            statements.append(
                f"UNWIND {literal(rows[offset:offset+100])} AS row\n"
                "MATCH (s:IRRecord {graphId: row.fromId}), (t:IRRecord {graphId: row.toId})\n"
                f"MERGE (s)-[r:{slug(predicate)} {{graphId: row.id}}]->(t)\n"
                "ON CREATE SET r += row.props;"
            )
    statements.append(":commit")
    return "\n\n".join(statements) + "\n"


def csv_rows(rows, key_fields):
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow([*key_fields, "propertiesJson"])
    for row in rows:
        writer.writerow([*(":".join(("IRRecord", *row[key])) if key == "labels" else row[key] for key in key_fields),
                         json_text(row["properties"])])
    return stream.getvalue()


def bundle(root, artifact_bytes):
    data_digest = digest(artifact_bytes)
    artifact = json.loads(artifact_bytes)
    if artifact.get("kind") != "candidate":
        raise ValueError("Neo4j export requires a reconciled candidate.")
    raw = {}
    registries = {}
    for name in REGISTRIES:
        raw[name], registries[name] = pinned_registry(root, artifact["registryPins"], name)
    projection = project(artifact, data_digest, registries)
    manifest = {
        "exportVersion": 1, "status": "candidate", "caseId": artifact["caseId"],
        "artifactId": artifact["artifactId"], "candidateDigest": data_digest, "registryPins": artifact["registryPins"],
        "counts": {"caseRecords": len(artifact["nodes"]), "caseRelationships": len(artifact["edges"]),
                   "neo4jNodes": len(projection.nodes), "neo4jRelationships": len(projection.edges)},
    }
    files = {
        "manifest.json": json_text(manifest) + "\n", "candidate.json": artifact_bytes,
        "nodes.csv": csv_rows(projection.nodes.values(), ("graphId", "labels")),
        "relationships.csv": csv_rows(projection.edges.values(), ("graphId", "source", "type", "target")),
        "import.cypher": import_script(projection),
        "README.md": (Path(__file__).with_name("neo4j_bundle") / "README.md").read_text(),
        "queries.cypher": (Path(__file__).with_name("neo4j_bundle") / "queries.cypher").read_text(),
    }
    files.update({f"registries/{name}{Path(REGISTRIES[name]).suffix}": content for name, content in raw.items()})
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)
    return buffer.getvalue()
