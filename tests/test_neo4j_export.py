"""Verify Neo4j transport preserves the candidate's graph and pins."""
from copy import deepcopy
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from neo4j_export import REGISTRIES, bundle, digest, pinned_registry, project


class Neo4jExportTest(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT / "tests/fixtures/architecture/candidate.json").read_bytes()
        self.artifact = json.loads(self.raw)
        self.registries = {key: pinned_registry(ROOT, self.artifact["registryPins"], key)[1]
                           for key in REGISTRIES}

    def test_original_artifact_case_edges_and_predicate_hierarchy(self):
        payload = bundle(ROOT, self.raw)
        self.assertEqual(payload, bundle(ROOT, self.raw))
        with ZipFile(BytesIO(payload)) as archive:
            self.assertEqual(archive.read("candidate.json"), self.raw)
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest["candidateDigest"], digest(self.raw))
            nodes = {row["graphId"]: row for row in csv.DictReader(StringIO(archive.read("nodes.csv").decode()))}
            edges = list(csv.DictReader(StringIO(archive.read("relationships.csv").decode())))
            self.assertEqual(manifest["counts"]["neo4jRelationships"], len(edges))
            case_edges = {}
            hierarchy = []
            for row in edges:
                self.assertIn(row["source"], nodes)
                self.assertIn(row["target"], nodes)
                props = json.loads(row["propertiesJson"])
                if props.get("origin") == "case":
                    case_edges[props["irId"]] = row, props
                if row["type"] == "NARROWER_THAN":
                    hierarchy.append((json.loads(nodes[row["source"]]["propertiesJson"])["predicate"],
                                      json.loads(nodes[row["target"]]["propertiesJson"])["predicate"]))
            self.assertEqual(len(case_edges), len(self.artifact["edges"]))
            for edge in self.artifact["edges"]:
                row, props = case_edges[edge["id"]]
                self.assertEqual(row["type"], edge["predicate"])
                self.assertTrue(row["source"].endswith("|" + edge["source"]))
                self.assertTrue(row["target"].endswith("|" + edge["target"]))
                self.assertEqual(json.loads(props["recordJson"]), edge)
                self.assertTrue(all("SourceReference" in nodes[key]["labels"] for key in props["evidenceGraphIds"]))
            self.assertIn(("reliesOnAuthority", "citesAuthority"), hierarchy)

    def test_canonical_rule_revision_shared_by_distinct_candidate_exports(self):
        registry = deepcopy(self.registries)
        candidate = deepcopy(self.artifact)
        reasoning = next(record for record in candidate["nodes"] if record["type"] == "ReasoningStep")
        canonical = {"id": "rule:retaliation@1", "type": "LegalRule", "description": "Example catalog rule",
                     "ruleTypes": ["element_test"], "provenance": reasoning["provenance"]}
        refs = [{"reference": ref, "document": candidate["source"]} for ref in candidate["sourceReferences"]]
        registry["legalRules"]["records"] = [{"id": "rule:retaliation", "revision": 1, "rule": canonical, "evidence": refs}]
        candidate["edges"].append({
            "id": "test:canonical_edge", "predicate": "appliesRule",
            "source": reasoning["id"], "target": canonical["id"], "provenance": reasoning["provenance"],
        })
        first = project(candidate, "first", registry)
        second = project(candidate, "second", registry)
        key = "canonical:rule:retaliation@1"
        self.assertEqual(first.nodes[key], second.nodes[key])
        self.assertIn("CanonicalRule", first.nodes[key]["labels"])
        self.assertEqual(first.edges["candidate:first|test:canonical_edge"]["target"], key)
        self.assertEqual(second.edges["candidate:second|test:canonical_edge"]["target"], key)

    def test_export_refuses_missing_registry_pin(self):
        self.artifact["registryPins"]["relationshipsDigest"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "pinned relationships registry"):
            bundle(ROOT, json.dumps(self.artifact).encode())

    def test_only_explicit_disposition_roles_get_query_labels(self):
        revised = deepcopy(self.artifact)
        determinations = [n for n in revised["nodes"] if n["type"] == "Determination"]
        determinations[0]["dispositionRole"] = "overall"
        determinations[1]["dispositionRole"] = "component"
        graph = project(revised, "roles", self.registries)
        rows = [graph.nodes[f"candidate:roles|{n['id']}"] for n in determinations]
        self.assertIn("OverallDisposition", rows[0]["labels"])
        self.assertIn("DispositionComponent", rows[1]["labels"])
        self.assertEqual(rows[1]["properties"]["dispositionRole"], "component")
        for row in rows[2:]:
            self.assertTrue({"OverallDisposition", "DispositionComponent"}.isdisjoint(row["labels"]))
