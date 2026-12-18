#!/usr/bin/env python3
"""Check model files against the pinned manifest, configs/models.yaml. Reads only, never downloads."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from scripts import checkpoints
from scripts.checkpoints import ModelError

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=checkpoints.MODELS)
    parser.add_argument("--dir", type=Path, help="default: the folder in the manifest")
    parser.add_argument("--hash", action="store_true", help="also verify SHA-256")
    args = parser.parse_args()
    model = checkpoints.MODELS[args.model]
    folder = args.dir or checkpoints.folder(args.model)
    bad = 0
    for name, entry in model["files"].items():
        try:
            checkpoints.verify(folder / name, entry, hashes=args.hash)
        except ModelError as error:
            bad += 1
            print(f"{'MISSING  ' if error.code == 'missing_model' else 'MISMATCH '} {name}")
    print(f"{model['repo']}@{model['revision'][:12]}  license: {model['license']}")
    print(f"{bad} problems" if bad else f"OK  {len(model['files'])} files, {'SHA-256' if args.hash else 'sizes only'}")
    sys.exit(bool(bad))
