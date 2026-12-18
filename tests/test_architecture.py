"""Regression tests for the approved artifact and graph contracts."""
from dataclasses import replace
from importlib.util import find_spec
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
if not find_spec("pydantic"):
    raise unittest.SkipTest("Install requirements-architecture.txt for the architecture tests.")

from pydantic import ValidationError

from legal_ir.__main__ import SCHEMAS
from legal_ir.artifacts import canonical_bytes, digest, pin, read_artifact, store_artifact
from legal_ir.graph import alleged_conduct, query_predicate
from legal_ir.live import ExtractionDelta, canonicalize_symmetric_edges, extraction_schema, normalize_calendar_bounds, source_reference
from legal_ir.models import ChangeProposal, Edge, Proceeding, SourceReference, SourceVersion, TemporalValue
from legal_ir.provenance import resolve_reference, validate_source
from legal_ir.registries import load_registries, predicate_dictionary
from legal_ir.verify import DISPOSITION_CONTRACT, STAGE2_TYPES, Verification

FIXTURES = ROOT / "tests/fixtures/architecture"


class ArchitectureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (FIXTURES / "source.txt").read_text()
        cls.stage2, cls.stage3, cls.candidate = (
            read_artifact(FIXTURES / f"{name}.json") for name in ("stage2", "stage3", "candidate")
        )
        cls.registry = load_registries(ROOT, cls.candidate.registryPins)

    def verify(self, artifact, *ancestors, for_acceptance=False):
        return Verification(artifact, self.registry, self.text, ancestors,
                            for_acceptance=for_acceptance).run().findings

    def test_all_stages_can_use_reviewable_extensions(self):
        for artifact, ancestors in ((self.stage2, ()), (self.stage3, (self.stage2,)),
                                    (self.candidate, (self.stage2, self.stage3))):
            with self.subTest(kind=artifact.kind):
                findings = self.verify(artifact, *ancestors)
                self.assertEqual({(f.check, f.severity) for f in findings}, {("pending_extension", "review")})
                self.assertEqual(len(findings), 3)
        self.assertEqual(len(self.registry.canonical_nodes), 0)
        self.assertNotIn("access_interruption", self.registry.vocabularies["occurrenceType"]["values"])
        self.assertNotIn(("describesOccurrence", "LegalInstrument", "Occurrence"), self.registry.predicates)

    def test_acceptance_mode_blocks_pending_uses(self):
        findings = self.verify(self.candidate, self.stage2, self.stage3, for_acceptance=True)
        self.assertEqual({(f.check, f.severity) for f in findings}, {("pending_extension", "error")})

    def test_stage3_pins_exact_stage2_content(self):
        altered_parent = self.stage2.model_copy(update={"promptRevision": "altered"})
        self.assertIn("parent_pin", {f.check for f in self.verify(self.stage3, altered_parent)})

    def test_candidate_registry_migration_requires_explicit_parent_pins(self):
        published = replace(self.registry, pins=self.registry.pins.model_copy(
            update={"vocabularies": "test-reviewed-registry"},
        ))
        parent = self.candidate
        changed = parent.model_copy(update={
            "artifactId": "candidate:example:migrated", "parent": pin(parent), "registryPins": published.pins,
        })
        history = (self.stage2, self.stage3, parent)
        def findings(candidate):
            return Verification(candidate, published, self.text, history).run().findings

        self.assertIn("registry_migration", {finding.check for finding in findings(changed)})
        migration = parent.registryPins.model_dump()
        accepted = type(parent).model_validate({
            **changed.model_dump(), "registryMigration": {
                "fromPins": migration, "reviewedCandidateDigest": pin(parent).digest,
                "rationale": "Apply the reviewed registry update.",
            },
        })
        self.assertEqual({finding.check for finding in findings(accepted)}, {"pending_extension"})

    def test_stage3_additions_need_explicit_proposal(self):
        node = self.stage2.nodes[0].model_copy(update={"id": self.stage3.artifactId + "/object:new_document"})
        changed = self.stage3.model_copy(update={"nodes": [*self.stage3.nodes, node]})
        self.assertIn("stage_scope", {f.check for f in self.verify(changed, self.stage2)})

    def test_stage2_keeps_allegation_context_until_stage3(self):
        context = next(e for e in self.stage2.edges if e.predicate == "concerns")
        current = self.stage2.model_copy(update={"promptRevision": DISPOSITION_CONTRACT + "test"})
        self.assertFalse(any(f.severity == "error" for f in self.verify(current)))
        premature = context.model_copy(update={"predicate": "allegesElementThrough"})
        changed = current.model_copy(update={"edges": [e for e in current.edges if e != context] + [premature]})
        self.assertIn("stage2_element_link", {f.check for f in self.verify(changed)})

    def test_model_page_hint_can_relocate_a_unique_literal_quote(self):
        pages = ("The first page.", "A distinct\npassage here.", "A separate passage.")
        text = "\n\n".join(pages)
        offsets = [0, len(pages[0]) + 2, len(pages[0]) + len(pages[1]) + 4]
        source = SimpleNamespace(textVersionId="test", pages=[
            SimpleNamespace(physicalPage=i, start=start, end=start + len(page))
            for i, (start, page) in enumerate(zip(offsets, pages), start=1)
        ])
        fixed = source_reference({"id": "ref", "page": 1, "quote": "distinct passage"}, source, text)
        self.assertEqual(fixed["status"], "resolved")
        self.assertEqual(text[fixed["start"]:fixed["end"]], "distinct\npassage")
        ambiguous = source_reference({"id": "ref", "page": 1, "quote": "passage"}, source, text)
        self.assertEqual(ambiguous["status"], "ambiguous")
        self.assertNotIn("start", ambiguous)
        missing = source_reference({"id": "ref", "page": 1, "quote": "distinct section"}, source, text)
        self.assertEqual(missing["status"], "unresolved")
        self.assertEqual(source_reference({"id": "ref", "quote": "distinct passage"}, source, text),
                         fixed)

    def test_transport_schema_and_lossless_calendar_ranges(self):
        schema = ExtractionDelta.model_json_schema()
        fields = {"nodes", "edges", "sourceReferences", "decisions", "proposals"}
        self.assertEqual(set(schema["required"]), fields)
        self.assertEqual(set(schema["$defs"]["QuoteInput"]["required"]), {"id", "quote"})
        months = {"literal": "June and July 2021", "precision": "month",
                  "start": "2021-06-01", "end": "2021-07-31"}
        year = {"literal": "2018", "precision": "year",
                "start": "2018-01-01", "end": "2018-12-31"}
        partial = {"literal": "part of July", "precision": "month",
                   "start": "2021-07-10", "end": "2021-07-31"}
        self.assertEqual(normalize_calendar_bounds([months, year, partial]), 2)
        self.assertEqual((months["start"], months["end"]), ("2021-06", "2021-07"))
        self.assertEqual((year["start"], year["end"]), ("2018", "2018"))
        self.assertEqual(partial["start"], "2021-07-10")

    def test_stage_schema_delegates_authorities_and_rules_to_stage3(self):
        schema = extraction_schema("stage2")
        self.assertEqual(set(schema["properties"]["nodes"]["items"]["discriminator"]["mapping"]), STAGE2_TYPES)
        self.assertNotIn("LegalAuthority", schema["$defs"])
        self.assertIn("LegalAuthority", extraction_schema("stage3")["$defs"])

    def test_only_unqualified_declared_symmetric_edges_are_sorted(self):
        edge = {"source": "b", "target": "a", "predicate": "contradicts"}
        directional = {**edge, "predicate": "concerns"}
        scoped = {**edge, "provenance": [{"field": "/source"}]}
        delta = {"nodes": [{"id": key, "type": "Assertion"} for key in ("a", "b")],
                 "edges": [edge, directional, scoped]}
        self.assertEqual(canonicalize_symmetric_edges(delta, None, self.registry), 1)
        self.assertEqual((edge["source"], edge["target"]), ("a", "b"))
        self.assertEqual(directional["source"], "b")
        self.assertEqual(scoped["source"], "b")

    def test_appellate_components_need_one_overall_in_the_same_proceeding(self):
        appeal = Proceeding(id=self.stage2.artifactId + "/object:appeal", proceedingType="appeal",
                            description="The appeal", provenance=self.stage2.nodes[0].provenance)
        other = appeal.model_copy(update={"id": self.stage2.artifactId + "/object:other_appeal"})
        stage2 = self.stage2.model_copy(update={"nodes": [*self.stage2.nodes, appeal, other]})
        affirmance, reversal = [
            n.model_copy(update={"dispositionRole": "component"})
            for n in self.stage3.nodes if getattr(n, "outcome", None) in {"affirmed", "reversed"}
        ]
        overall = affirmance.model_copy(update={"id": self.stage3.artifactId + "/object:overall",
                                                "dispositionRole": "overall", "outcome": None})

        def edge(key, predicate, source, target):
            return Edge(id=self.stage3.artifactId + "/edge:" + key, predicate=predicate,
                        source=source.id, target=target.id, provenance=affirmance.provenance)

        edges = [*self.stage3.edges, edge("overall_appeal", "madeIn", overall, appeal),
                 edge("affirmance_appeal", "madeIn", affirmance, appeal),
                 edge("reversal_appeal", "madeIn", reversal, appeal),
                 edge("affirmance_component", "partOfDisposition", affirmance, overall),
                 edge("reversal_component", "partOfDisposition", reversal, overall)]
        nodes = [n for n in self.stage3.nodes if n.id not in {affirmance.id, reversal.id}]
        stage3 = self.stage3.model_copy(update={"parent": pin(stage2), "edges": edges,
                                                "nodes": [*nodes, affirmance, reversal, overall],
                                                "promptRevision": DISPOSITION_CONTRACT + "test"})
        self.assertFalse(any(f.severity == "error" for f in self.verify(stage3, stage2)))
        wrong_proceeding = stage3.model_copy(update={"edges": [
            e.model_copy(update={"target": other.id}) if e.id.endswith("/edge:reversal_appeal") else e
            for e in edges
        ]})
        self.assertIn("disposition_parent", {f.check for f in self.verify(wrong_proceeding, stage2)})
        without_scope = stage3.model_copy(update={"edges": [e for e in edges if e.predicate != "affirms"]})
        self.assertIn("disposition_scope", {f.check for f in self.verify(without_scope, stage2)})
        legacy_role = affirmance.model_copy(update={"dispositionRole": None})
        missing_role = stage3.model_copy(update={"nodes": [*nodes, legacy_role, reversal, overall]})
        self.assertIn("disposition_role", {f.check for f in self.verify(missing_role, stage2)})

    def test_missing_or_competing_extensions_do_not_admit_records(self):
        changed = self.stage2.model_copy(update={"proposals": []})
        self.assertTrue({"unknown_term", "unknown_signature"} <= {f.check for f in self.verify(changed)})
        first = self.stage2.proposals[0]
        competitors = [first.model_copy(update={"id": self.stage2.artifactId + f"/proposal:duplicate_{i}"}) for i in range(2)]
        changed = self.stage2.model_copy(update={"proposals": [*self.stage2.proposals, *competitors]})
        self.assertTrue({"duplicate_extension", "unknown_term"} <= {f.check for f in self.verify(changed)})

    def test_reverse_generic_and_unqualified_direct_edges_are_rejected(self):
        edge = next(e for e in self.stage2.edges if e.predicate == "pleadedIn")
        reversed_edge = edge.model_copy(update={"source": edge.target, "target": edge.source})
        generic = edge.model_copy(update={"id": self.stage2.artifactId + "/edge:generic", "predicate": "relatedTo"})
        alleged = next(e for e in self.stage2.edges if e.predicate == "allegesDirectionBy")
        direct = alleged.model_copy(update={"id": self.stage2.artifactId + "/edge:direct", "predicate": "directs",
                                            "source": alleged.target, "target": alleged.qualifiers["occurrence"],
                                            "qualifiers": {}})
        changed = self.stage2.model_copy(update={"edges": [e for e in self.stage2.edges if e != edge] +
                                                          [reversed_edge, generic, direct]})
        self.assertTrue({"unknown_signature", "missing_qualifier"} <= {f.check for f in self.verify(changed)})

    def test_pleading_scope_and_mixed_disposition(self):
        nodes = {node.id.split(":")[-1]: node for node in self.candidate.nodes}
        incoming = [(e.source, e.target) for e in self.candidate.edges if e.predicate == "partOf"]
        self.assertIn((nodes["claim_a"].id, nodes["count"].id), incoming)
        self.assertIn((nodes["claim_b"].id, nodes["count"].id), incoming)
        self.assertEqual(nodes["claim_a"].basisMode, "joint")
        self.assertEqual(sum(e.predicate == "basedOn" and e.source == nodes["claim_a"].id for e in self.candidate.edges), 2)
        self.assertEqual(nodes["amended"].amendmentStatus, "amended")
        self.assertEqual(nodes["amended"].instrumentType, "cross_complaint")
        self.assertEqual(nodes["prayer"].requestedAmount.amount, "25000")
        self.assertEqual(nodes["award"].awardedAmount.amount, "5000")
        self.assertFalse(any(e.target == nodes["prayer"].id for e in self.candidate.edges))
        [reversal] = [e for e in self.candidate.edges if e.predicate == "reverses"]
        self.assertEqual(reversal.target, nodes["dismissal"].id)
        [dismissal] = [e for e in self.candidate.edges if e.source == reversal.target and e.predicate == "addresses"]
        self.assertEqual(dismissal.target, nodes["claim_b"].id)

    def test_allegation_view_preserves_attribution(self):
        [row] = list(alleged_conduct(self.candidate.edges))
        self.assertTrue(row.occurrence_id.endswith(":lockout"))
        self.assertTrue(row.actor_id.endswith(":northwind"))
        self.assertTrue(row.assertion_id.endswith(":direction"))
        self.assertTrue(row.asserted_by[0].endswith(":rivera"))
        self.assertFalse(any(e.predicate == "directs" for e in self.candidate.edges))
        [premise] = [e for e in self.stage3.edges if e.predicate == "usesPremise"]
        self.assertEqual(premise.qualifiers["mode"], "assumed_for_analysis")

    def test_broader_queries_retain_the_specific_edge(self):
        edge = self.stage3.edges[0].model_copy(update={"predicate": "reliesOnAuthority"})
        endpoints = {edge.source: "ReasoningStep", edge.target: "LegalAuthority"}
        self.assertEqual(list(query_predicate([edge], self.registry, endpoints, "citesAuthority")), [edge])
        alias, condition = self.registry.alias_candidates("proceduralRole", "  CROSS-PLAINTIFF  ")[0]
        self.assertEqual(alias, "cross_complainant")
        self.assertTrue(condition)

    def test_stale_proposal_checks_exact_target_digest(self):
        prior = self.stage2.nodes[0]
        proposal = ChangeProposal(
            id=self.candidate.artifactId + "/proposal:review_title", kind="change_record", operation="update",
            targetIds=[prior.id], base=pin(self.stage2), expectedDigests={prior.id: digest(canonical_bytes(prior))},
            rationale="Review a supported title", evidence=prior.provenance,
        )
        unchanged = self.candidate.model_copy(update={"proposals": [*self.candidate.proposals, proposal]})
        self.assertNotIn("stale_proposal", {f.check for f in self.verify(unchanged, self.stage2, self.stage3)})
        replacement = prior.model_copy(update={"title": "Revised title"})
        changed = unchanged.model_copy(update={"nodes": [replacement, *unchanged.nodes[1:]]})
        self.assertIn("stale_proposal", {f.check for f in self.verify(changed, self.stage2, self.stage3)})

    def test_evidence_resolves_unicode_physical_pages_and_ambiguity(self):
        text = "🙂 repeated\nrepeated"
        source = SourceVersion(opinionId="opinion:test", renditionId="rendition:test", pdfDigest=digest(b"pdf"),
                               textVersionId="text:test", textDigest=digest(text.encode()),
                               pages=[{"physicalPage": 1, "label": "iv", "start": 0, "end": 11},
                                      {"physicalPage": 2, "label": "1", "start": 11, "end": len(text)}])
        validate_source(source, text, b"pdf")
        ambiguous = SourceReference(id="source:test", textVersionId="text:test", quote="repeated", status="ambiguous")
        self.assertEqual(resolve_reference(ambiguous, source, text).status, "ambiguous")
        resolved = SourceReference(id="source:test", textVersionId="text:test", quote="repeated\nrep",
                                    status="resolved", start=2, end=14)
        self.assertEqual(resolve_reference(resolved, source, text).physical_pages, (1, 2))
        with self.assertRaises(ValueError):
            resolve_reference(resolved.model_copy(update={"start": 3}), source, text)

    def test_invalid_normalized_dates_are_rejected(self):
        with self.assertRaises(ValidationError):
            TemporalValue(literal="February 30", precision="day", start="2026-02-30")

    def test_create_only_artifact_storage(self):
        with TemporaryDirectory() as directory:
            target = store_artifact(directory, self.stage2)
            self.assertEqual(target, store_artifact(directory, self.stage2))
            with self.assertRaises(ValueError):
                store_artifact(directory, self.stage2.model_copy(update={"promptRevision": "new"}))
            self.assertEqual(pin(read_artifact(target)), pin(self.stage2))

    def test_generated_docs_and_schemas_match_contract(self):
        self.assertEqual((ROOT / "ontology/predicate_dictionary.md").read_text(), predicate_dictionary(load_registries(ROOT)))
        for name, model in SCHEMAS.items():
            content = json.loads((ROOT / "schemas" / f"{name}.schema.json").read_text())
            content.pop("$schema")
            self.assertEqual(content, model.model_json_schema(), name)


if __name__ == "__main__":
    unittest.main()
