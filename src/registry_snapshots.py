"""Resolve immutable registry files by their recorded version and digest."""
from hashlib import sha256
import json
from pathlib import Path
import re

REGISTRIES = {
    "relationships": "ontology/relationships.yaml",
    "vocabularies": "ontology/vocabularies.yaml",
    "legalRules": "registries/legal_rules/catalog.json",
    "legalAuthorities": "registries/legal_authorities/catalog.json",
}
VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,85}")


def pinned_registry_path(root, pins, name):
    path = Path(root) / REGISTRIES[name]
    version, expected = pins[name], pins[name + "Digest"]
    if not VERSION.fullmatch(version):
        raise ValueError("The candidate has an invalid registry version.")
    historical = path.parent / "history" / version / path.name
    for candidate in (path, historical):
        if candidate.is_file():
            data = candidate.read_bytes()
            if sha256(data).hexdigest() == expected:
                record = json.loads(data)
                if record.get("registryVersion", record.get("version")) == version:
                    return candidate
    raise ValueError(f"The pinned {name} registry ({version}) is unavailable.")
