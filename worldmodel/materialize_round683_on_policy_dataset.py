from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round680_decision_head import sha256
from src.round683_on_policy_dataset import materialize


def main() -> None:
    root = Path(__file__).resolve().parent
    output = root / "data/round683-on-policy-counterfactuals"
    output.mkdir(parents=True, exist_ok=True)
    arrays, manifest = materialize(root)
    tensor_path = output / "counterfactuals.npz"
    np.savez_compressed(tensor_path, **arrays)
    manifest["tensor_sha256"] = sha256(tensor_path)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
