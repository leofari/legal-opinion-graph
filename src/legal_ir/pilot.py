"""Offline opinion ingestion and replay of saved Stage 2 and Stage 3 outputs."""
import argparse
import importlib.metadata
from io import BytesIO
import json
from pathlib import Path
import re
import sys

from extraction_guidelines import Guidelines, stable_json

from .artifacts import canonical_bytes, digest, pin, read_artifact, read_json, store_artifact
from .models import Artifact, PageSpan, SourceVersion
from .provenance import validate_source
from .registries import load_registries
from .verify import Verification


def write_once(path, data):
    """Allow identical replays while leaving previous bytes intact."""
    path = Path(path)
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ValueError(f"{path.name} already contains different bytes. Use a new run directory.") from None


def prepare(pdf, case, directory, source_url, guidelines_data_dir=None):
    from pypdf import PdfReader

    if not re.fullmatch(r"[a-z][a-z0-9_]*", case):
        raise ValueError("Use a lower-case case key.")
    payload = pdf.read_bytes()
    reader = PdfReader(BytesIO(payload))
    if reader.is_encrypted:
        raise ValueError("Unlock the PDF before preparation.")
    labels = reader.page_labels
    pages = []
    parts = []
    position = 0
    for i, page in enumerate(reader.pages):
        if i:
            parts.append("\n\n")
            position += 2
        page_text = page.extract_text().strip()
        parts.append(page_text)
        pages.append(PageSpan(physicalPage=i + 1, label=labels[i], start=position, end=position + len(page_text)))
        position += len(page_text)
    text = "".join(parts)
    if not text.strip():
        raise ValueError("This rendition has no embedded text. Prepare a verified OCR rendition first.")
    pdf_hash, text_hash = digest(payload), digest(text.encode())
    source = SourceVersion(
        opinionId=f"opinion:{case}", renditionId=f"pdf:{pdf_hash}",
        pdfDigest=pdf_hash, textVersionId=f"text:{text_hash}",
        textDigest=text_hash, pages=pages,
    )
    validate_source(source, text, payload)
    directory.mkdir(parents=True, exist_ok=True)
    write_once(directory / "opinion.pdf", payload)
    write_once(directory / "source.txt", text.encode())
    write_once(directory / "source.json", canonical_bytes(source))
    metadata = {
        "sourceUrl": source_url, "extractor": "pypdf",
        "extractorVersion": importlib.metadata.version("pypdf"),
        "normalization": "Strip outer whitespace per page, then join pages with two LF characters.",
        "emptyPhysicalPages": [p.physicalPage for p in pages if p.start == p.end],
    }
    write_once(directory / "ingestion.json", (json.dumps(metadata, indent=2) + "\n").encode())
    context = directory / "extraction-guidelines.json"
    if guidelines_data_dir is not None and not context.exists():
        snapshots = Guidelines(guidelines_data_dir).listing()["snapshots"]
        write_once(context, stable_json(snapshots))
    return source


def structural(directory, name, artifact, registry, text, pdf, ancestors=(), for_acceptance=False):
    report = Verification(artifact, registry, text, ancestors, pdf_bytes=pdf, for_acceptance=for_acceptance).run()
    write_once(directory / f"{name}.json", canonical_bytes(report))
    return report


def require_valid(report):
    errors = [finding for finding in report.findings if finding.severity == "error"]
    if errors:
        raise ValueError("Structural verification failed: " + ", ".join(f"{item.check} at {item.targetIds}" for item in errors))


def run(directory, registry, stage2_file, stage3_file, revision):
    source = SourceVersion.model_validate(read_json(directory / "source.json"))
    text = (directory / "source.txt").read_bytes().decode("utf-8")
    pdf = (directory / "opinion.pdf").read_bytes()
    validate_source(source, text, pdf)
    stage2, stage3 = read_artifact(stage2_file), read_artifact(stage3_file)
    if (stage2.kind, stage3.kind) != ("stage2", "stage3") or stage2.source != source or stage3.source != source:
        raise ValueError("Supply the Stage 2 and Stage 3 artifacts pinned to the prepared source.")
    require_valid(structural(directory, "stage2-structural", stage2, registry, text, pdf))
    require_valid(structural(directory, "stage3-structural", stage3, registry, text, pdf, (stage2,)))
    candidate = Artifact(
        artifactId=f"candidate:{stage2.caseId}:{revision}", kind="candidate", caseId=stage2.caseId,
        createdAt=stage3.createdAt, source=source, registryPins=registry.pins,
        promptRevision="lossless-reconciliation-0.1", parent=pin(stage3),
        nodes=stage2.nodes + stage3.nodes, edges=stage2.edges + stage3.edges,
        sourceReferences=stage2.sourceReferences + stage3.sourceReferences,
        decisions=stage2.decisions + stage3.decisions, proposals=stage2.proposals + stage3.proposals,
    )
    require_valid(structural(directory, "candidate-structural", candidate, registry, text, pdf, (stage2, stage3)))
    structural(directory, "candidate-acceptance", candidate, registry, text, pdf, (stage2, stage3), for_acceptance=True)
    for name, artifact in (("stage2", stage2), ("stage3", stage3), ("candidate", candidate)):
        store_artifact(directory / "revisions", artifact)
        write_once(directory / f"{name}.json", canonical_bytes(artifact))
    return candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_args = commands.add_parser("prepare")
    prepare_args.add_argument("--pdf", type=Path, required=True)
    prepare_args.add_argument("--case", required=True)
    prepare_args.add_argument("--source-url", required=True)
    prepare_args.add_argument("--out", type=Path, required=True)
    prepare_args.add_argument("--guidelines-data-dir", type=Path,
                              default=Path(__file__).resolve().parents[2] / ".local-data",
                              help="Local workbench data directory for the approved extraction guidance.")
    run_args = commands.add_parser("run")
    run_args.add_argument("--stage2", type=Path, required=True)
    run_args.add_argument("--stage3", type=Path, required=True)
    run_args.add_argument("--out", type=Path, required=True)
    run_args.add_argument("--revision", default="first")
    run_args.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            source = prepare(args.pdf, args.case, args.out, args.source_url, args.guidelines_data_dir)
            print(f"Prepared {len(source.pages)} pages at {args.out}")
        else:
            pins = read_artifact(args.stage2).registryPins
            candidate = run(args.out, load_registries(args.root, pins), args.stage2, args.stage3, args.revision)
            print(f"{candidate.artifactId}: {len(candidate.nodes)} objects, {len(candidate.edges)} edges")
    except (OSError, ValueError, ImportError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
