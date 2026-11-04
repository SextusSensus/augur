from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round680_decision_features import canonical_id, materialize, sha256


def main() -> None:
    root = Path(__file__).resolve().parent
    source = root / "data/round680-counterfactual-development"
    output = root / "data/round680-decision-head-training"
    output.mkdir(parents=True, exist_ok=True)
    arrays, manifest = materialize(root, source)
    tensor_path = output / "decision-head-features.npz"
    np.savez_compressed(tensor_path, **arrays)
    manifest["tensor_artifact"] = str(tensor_path.relative_to(root)).replace("\\", "/")
    manifest["tensor_sha256"] = sha256(tensor_path)
    manifest["array_shapes"] = {key: list(value.shape) for key, value in arrays.items()}
    manifest["manifest_id"] = canonical_id(manifest)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
