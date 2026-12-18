"""Read-only graph views over structurally verified records."""
from dataclasses import dataclass

from .models import Edge, Evidence


@dataclass(frozen=True)
class AllegedConduct:
    assertion_id: str
    actor_id: str
    occurrence_id: str
    predicate: str
    asserted_by: tuple[str, ...]
    evidence: tuple[Evidence, ...]


def query_predicate(edges, registry, endpoints, predicate):
    """Match a registered predicate and its descendants, retaining the stored edge."""
    for edge in edges:
        source, target = endpoints[edge.source], endpoints[edge.target]
        if (predicate, source, target) in registry.predicates and registry.predicate_is_a(
            edge.predicate, predicate, source, target
        ):
            yield edge


def alleged_conduct(edges: list[Edge]):
    """Show alleged conduct with its assertion, alleged actor, event and evidence."""
    speakers = {}
    for edge in edges:
        if edge.predicate == "asserts":
            speakers.setdefault(edge.target, []).append(edge.source)
    for edge in edges:
        if edge.predicate in {"allegesDirectionBy", "allegesPerformanceBy"}:
            yield AllegedConduct(
                assertion_id=edge.source, actor_id=edge.target,
                occurrence_id=edge.qualifiers["occurrence"], predicate=edge.predicate,
                asserted_by=tuple(sorted(set(speakers.get(edge.source, [])))),
                evidence=tuple(edge.provenance),
            )
