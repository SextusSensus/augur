from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from src.round680_counterfactual_dataset import canonical_id, materialize, sha256


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--episodes-per-task", type=int, default=16)
    parser.add_argument("--decisions-per-episode", type=int, default=8)
    parser.add_argument("--base-seed", type=int, default=680000)
    parser.add_argument("--output-dir", type=Path, default=Path("data/round680-counterfactual-development"))
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output_dir if args.output_dir.is_absolute() else root / args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    arrays, manifest = materialize(root, args.episodes_per_task, args.decisions_per_episode, args.base_seed)
    tensor_path = output / "counterfactual-decision-data.npz"
    np.savez_compressed(tensor_path, **arrays)
    manifest["tensor_artifact"] = str(tensor_path.relative_to(root)).replace("\\", "/")
    manifest["tensor_sha256"] = sha256(tensor_path)
    manifest["array_shapes"] = {key: list(value.shape) for key, value in arrays.items()}
    manifest["manifest_id"] = canonical_id(manifest)
    manifest_path = output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
