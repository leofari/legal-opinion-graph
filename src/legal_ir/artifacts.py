"""Canonical artifact digests and create-only local revision storage."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from .models import Artifact, ArtifactPin

ARTIFACT_ID = re.compile(r"(stage2|stage3|candidate):([a-z][a-z0-9_]*):([a-z][a-z0-9_]*)")
RECORD_ID = re.compile(r"(stage2|stage3|candidate):([a-z][a-z0-9_]*):([a-z][a-z0-9_]*)/(object|edge|source|decision|proposal):([a-z][a-z0-9_]*)")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate key: {key}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_unique_object)


def digest(data):
    return sha256(data).hexdigest()


def canonical_bytes(record):
    values = record.model_dump(mode="json", exclude_none=True)
    return (json.dumps(values, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def pin(artifact):
    return ArtifactPin(artifactId=artifact.artifactId, digest=digest(canonical_bytes(artifact)))


def read_artifact(path):
    return Artifact.model_validate(read_json(path))


def store_artifact(directory, artifact):
    """Write a revision atomically. An identical retry reuses the original."""
    if not ARTIFACT_ID.fullmatch(artifact.artifactId):
        raise ValueError("Invalid artifact ID.")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / (artifact.artifactId.replace(":", "-") + ".json")
    data = canonical_bytes(artifact)
    with NamedTemporaryFile(dir=directory, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            try:
                os.link(temporary, target)
            except FileExistsError:
                if target.read_bytes() != data:
                    raise ValueError("Artifact ID already holds a different immutable revision.") from None
        finally:
            temporary.unlink(missing_ok=True)
    return target
