"""Read versioned registry contracts and generate the predicate dictionary."""
from dataclasses import dataclass
from pathlib import Path
import re

from .artifacts import digest, read_json
from .models import AuthorityCatalog, Endpoint, RegistryPins, RuleCatalog
from typing import get_args
from registry_snapshots import REGISTRIES, pinned_registry_path

BANNED_PREDICATES = {
    "relatedTo", "includesClaim", "containsCauseOfAction", "records", "madeBy",
    "partyToInstrument", "consideredIn", "evaluatedIn", "addressedBy",
    "addressesAuthority",
}
OBJECT_TYPES = frozenset(get_args(Endpoint)) - {"LegalRule.condition"}


def _check_hierarchy(parents):
    def visit(name, path):
        if name in path:
            raise ValueError(f"Hierarchy contains a cycle at {name}.")
        if name not in parents:
            raise ValueError(f"Hierarchy references missing member {name}.")
        for parent in parents[name]:
            visit(parent, path | {name})
    for name in parents:
        visit(name, set())


def _parents(entries):
    return {name: [*entry.get("broaderTerms", []), *([entry["broaderTerm"]] if "broaderTerm" in entry else [])]
            for name, entry in entries.items()}


def hierarchy_contains(parents, child, broader):
    pending, visited = [child], set()
    while pending:
        term = pending.pop()
        if term == broader:
            return True
        if term not in visited:
            visited.add(term)
            pending.extend(parents.get(term, []))
    return False


@dataclass(frozen=True)
class Registries:
    pins: RegistryPins
    vocabularies: dict
    predicates: dict
    canonical_nodes: dict

    @property
    def node_vocabularies(self):
        return {
            (kind, field): name for name, group in self.vocabularies.items()
            for use in group.get("appliesTo", [])
            for kind, field in [use.split(".", 1)] if kind in OBJECT_TYPES
        }

    def term_is_a(self, group, value, broader):
        return hierarchy_contains(_parents(self.vocabularies[group]["values"]), value, broader)

    def alias_candidates(self, group, source_wording):
        """Return matching approved aliases with their context requirements."""
        normalized = " ".join(source_wording.split()).casefold()
        return [(term, entry.get("aliasCondition")) for term, entry in self.vocabularies[group]["values"].items()
                if any(" ".join(alias.split()).casefold() == normalized for alias in entry.get("aliases", []))]

    def predicate_is_a(self, actual, broader, source_type, target_type):
        def key(name):
            return name, source_type, target_type
        parents = {k: [key(p) for p in spec.get("broaderPredicates", [])]
                   for k, spec in self.predicates.items() if k[1:] == (source_type, target_type)}
        return actual == broader or hierarchy_contains(parents, key(actual), key(broader))


def load_registries(root, pins=None):
    root = Path(root)
    paths = {name: root / filename if pins is None else pinned_registry_path(root, pins.model_dump(), name)
             for name, filename in REGISTRIES.items()}
    vocabulary_path, relationship_path = paths["vocabularies"], paths["relationships"]
    rule_path, authority_path = paths["legalRules"], paths["legalAuthorities"]
    vocabulary, relationship = read_json(vocabulary_path), read_json(relationship_path)
    rules = RuleCatalog.model_validate(read_json(rule_path))
    authorities = AuthorityCatalog.model_validate(read_json(authority_path))
    groups = vocabulary["vocabularies"]
    for group in groups.values():
        entries = group["values"]
        if "other" in entries or any(not entry.get("definition") for entry in entries.values()):
            raise ValueError("Vocabulary terms require definitions and exclude generic fallback.")
        _check_hierarchy(_parents(entries))
    predicates = {}
    endpoint_types = set(get_args(Endpoint))
    for name, signatures in relationship["predicates"].items():
        for spec in signatures:
            src, target = spec["source"], spec["target"]
            key = name, src, target
            if (name in BANNED_PREDICATES or key in predicates or src not in OBJECT_TYPES
                    or target not in endpoint_types or (spec.get("symmetric") and src != target)):
                raise ValueError(f"Invalid or duplicate predicate signature: {key}.")
            if not spec.get("definition"):
                raise ValueError(f"Missing predicate definition: {key}.")
            qualifiers = spec.get("qualifiers", {})
            for qualifier in qualifiers.values():
                kind = qualifier["type"]
                if kind == "vocabulary" and not set(qualifier["values"]) <= groups[qualifier["vocabulary"]]["values"].keys():
                    raise ValueError(f"Unknown qualifier vocabulary value: {key}.")
                if kind == "reference" and qualifier["endpoint"] not in endpoint_types:
                    raise ValueError(f"Unknown qualifier endpoint: {key}.")
                if kind not in {"vocabulary", "enum", "reference", "temporal"}:
                    raise ValueError(f"Unsupported qualifier type: {kind}.")
                if not qualifier.get("requiredWhen", {}).keys() <= qualifiers.keys():
                    raise ValueError(f"Conditional qualifier references a missing field: {key}.")
            predicates[key] = spec
    parents = {key: [(parent, *key[1:]) for parent in spec.get("broaderPredicates", [])]
               for key, spec in predicates.items()}
    _check_hierarchy(parents)
    for key, values in parents.items():
        for parent in values:
            constraints = ("qualifiers", "symmetric", "targetClassification", "targetClassificationByQualifier")
            if any(predicates[key].get(field) != predicates[parent].get(field) for field in constraints):
                raise ValueError(f"Broader predicate changes qualifiers, direction or scope: {key}.")
    canonical = {}
    for catalog, prefix, field in ((rules, "rule", "rule"), (authorities, "authority", "authority")):
        for record in catalog.records:
            node = getattr(record, field)
            expected = f"{record.id}@{record.revision}"
            if not re.fullmatch(rf"{prefix}:[a-z][a-z0-9_]*", record.id) or expected != node.id or expected in canonical:
                raise ValueError(f"Invalid or duplicate canonical registry record: {node.id}.")
            by_id = {}
            for item in record.evidence:
                reference = item.reference
                if (reference.id in by_id or reference.status != "resolved"
                        or reference.textVersionId != item.document.textVersionId):
                    raise ValueError(f"Invalid catalog evidence location: {reference.id}.")
                by_id[reference.id] = item
            nested = []
            if field == "rule":
                nested = [*(node.conditions or []), *(node.conditionGroups or []), *(node.formulations or [])]
                condition_keys = [condition.key for condition in node.conditions or []]
                formulation_keys = [formulation.key for formulation in node.formulations or []]
                if (len(condition_keys) != len(set(condition_keys)) or len(formulation_keys) != len(set(formulation_keys))
                        or any(not set(group.conditionKeys) <= set(condition_keys) for group in node.conditionGroups or [])):
                    raise ValueError(f"Invalid rule condition or formulation references: {node.id}.")
            for item in [node, *nested]:
                for use in item.provenance or []:
                    evidence = by_id.get(use.sourceRefId)
                    if (evidence is None or use.sourceSupport != evidence.sourceSupport
                            or use.representation != evidence.representation):
                        raise ValueError(f"Catalog provenance does not resolve: {use.sourceRefId}.")
            canonical[expected] = node
    pins = RegistryPins(
        vocabularies=vocabulary["registryVersion"], relationships=relationship["registryVersion"],
        vocabulariesDigest=digest(vocabulary_path.read_bytes()), relationshipsDigest=digest(relationship_path.read_bytes()),
        legalRules=rules.version, legalAuthorities=authorities.version,
        legalRulesDigest=digest(rule_path.read_bytes()), legalAuthoritiesDigest=digest(authority_path.read_bytes()),
    )
    loaded = Registries(pins, groups, predicates, canonical)
    for node in canonical.values():
        for (kind, field), group in loaded.node_vocabularies.items():
            if kind != node.type:
                continue
            raw = getattr(node, field, None)
            values = raw if isinstance(raw, list) else [raw] if raw else []
            if not set(values) <= groups[group]["values"].keys():
                raise ValueError(f"Canonical record uses an unregistered term: {node.id}.{field}.")
    return loaded


def predicate_dictionary(registry):
    """Render each exact signature and navigable hierarchy from the registry."""
    rows = ["# Predicate dictionary", "",
            f"Relationship registry version `{registry.pins.relationships}`.", "",
            "Every signature has one canonical direction. Browse from either endpoint.",
            "For a broader query, include its narrower signatures while preserving the stored predicate.", ""]
    for key, spec in sorted(registry.predicates.items()):
        name, source, target = key
        parents = spec.get("broaderPredicates", [])
        children = [narrower[0] for narrower, entry in registry.predicates.items()
                    if narrower[1:] == key[1:] and name in entry.get("broaderPredicates", [])]
        rows.extend([f"### `{name}` · {source} → {target}", "", spec["definition"].rstrip(".") + ".", ""])
        if spec.get("symmetric"):
            rows.extend(["Symmetric. Store the lexically smaller endpoint first.", ""])
        if parents or children:
            rows.extend([f"Broader predicates · {', '.join(sorted(parents)) or 'None'}  ",
                         f"Narrower predicates · {', '.join(sorted(children)) or 'None'}", ""])
        if spec.get("qualifiers"):
            labels = []
            for qualifier, definition in spec["qualifiers"].items():
                requirement = "required" if definition["required"] else "optional"
                if "requiredWhen" in definition:
                    requirement = "required when " + ", ".join(f"{k} is {v}" for k, v in definition["requiredWhen"].items())
                labels.append(f"`{qualifier}` ({requirement})")
            rows.extend(["Qualifiers · " + ", ".join(labels), ""])
        if spec.get("maxTargets"):
            rows.extend([f"Maximum targets per source · {spec['maxTargets']}", ""])
    return "\n".join(rows)
