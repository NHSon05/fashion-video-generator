"""Pinned model files: read configs/models.yaml and verify files against it. Never downloads."""
import hashlib
import json
import os
from pathlib import Path

import yaml

PROJECT = Path(__file__).resolve().parents[1]
MODELS = yaml.safe_load((PROJECT / "configs/models.yaml").read_text(encoding="utf-8")) or {}


class ModelError(Exception):
    def __init__(self, code, message, path):
        super().__init__(message)
        self.code, self.details = code, {"path": str(path)}


def folder(name):
    return PROJECT / MODELS[name]["dir"]


def sha256(path):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify(path, entry, hashes=True):
    path = Path(path)
    if not entry.get("sha256") or not entry.get("size"):
        raise ModelError("unpinned_model", "has no pinned size and SHA-256", path)
    if not path.is_file():
        raise ModelError("missing_model", "is missing", path)
    if path.stat().st_size != entry["size"] or (hashes and sha256(path) != entry["sha256"]):
        raise ModelError("wrong_model", "does not match its pin", path)


def write_json(path, data):
    """Replace the file in one step, so a crash never leaves half a record."""
    temporary = Path(f"{path}.tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)
