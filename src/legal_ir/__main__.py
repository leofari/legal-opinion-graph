"""Generate architecture files and verify saved artifacts without an API."""
import argparse
from pathlib import Path
import sys

from .artifacts import canonical_bytes, read_artifact, store_artifact
from .models import Artifact, AuthorityCatalog, ReviewDecision, RuleCatalog, VerificationReport
from .registries import load_registries, predicate_dictionary
from .verify import Verification

SCHEMAS = {
    "artifact": Artifact, "verification_report": VerificationReport,
    "review_decision": ReviewDecision, "legal_rule_catalog": RuleCatalog,
    "legal_authority_catalog": AuthorityCatalog,
}


def generate(root, registry):
    import json

    for name, model in SCHEMAS.items():
        path = root / "schemas" / f"{name}.schema.json"
        schema = {"$schema": "https://json-schema.org/draft/2020-12/schema", **model.model_json_schema()}
        path.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (root / "ontology/predicate_dictionary.md").write_text(predicate_dictionary(registry), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    default_root = Path(__file__).resolve().parents[2]
    parser.add_argument("--root", type=Path, default=default_root)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("generate", help="Regenerate JSON Schemas and the predicate dictionary.")
    verify = commands.add_parser("verify", help="Verify a case artifact and emit a structural report.")
    verify.add_argument("artifact", type=Path)
    verify.add_argument("--text", type=Path, required=True)
    verify.add_argument("--pdf", type=Path)
    verify.add_argument("--ancestor", type=Path, action="append", default=[])
    verify.add_argument("--for-acceptance", action="store_true")
    verify.add_argument("--store-in", type=Path, help="Retain the verified artifact in create-only storage.")
    args = parser.parse_args(argv)
    try:
        if args.command == "generate":
            generate(args.root, load_registries(args.root))
            return 0
        artifact = read_artifact(args.artifact)
        ancestors = [read_artifact(path) for path in args.ancestor]
        registry = load_registries(args.root, artifact.registryPins)
        for pins in {ancestor.registryPins for ancestor in ancestors} - {artifact.registryPins}:
            load_registries(args.root, pins)
        pdf = args.pdf.read_bytes() if args.pdf else None
        report = Verification(artifact, registry, args.text.read_bytes().decode("utf-8"),
                              ancestors, pdf, args.for_acceptance).run()
        sys.stdout.buffer.write(canonical_bytes(report))
        if any(finding.severity == "error" for finding in report.findings):
            return 1
        if args.store_in:
            store_artifact(args.store_in, artifact)
    except (KeyError, OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
