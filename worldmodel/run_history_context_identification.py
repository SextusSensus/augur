from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.history_context_identification import execute

ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bridge", type=Path, default=ROOT / "simulators/pybullet_mechanism_bridge.py")
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/round-669-train-only-context-identification.npz")
    parser.add_argument("--output", type=Path, default=ROOT / "data/round-669-train-only-context-identification.json")
    parser.add_argument("--episodes-per-regime", type=int, default=40)
    parser.add_argument("--seed-start", type=int, default=669100)
    args = parser.parse_args()
    print(json.dumps(execute(bridge=args.bridge, dataset_path=args.dataset, result_path=args.output, episodes_per_regime=args.episodes_per_regime, seed_start=args.seed_start), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
