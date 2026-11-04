from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.train_only_decision_dataset import execute

ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate2", type=Path, default=ROOT / "data/round-669-train-only-context-identification-evidence.json")
    parser.add_argument("--policy-evidence", type=Path, default=ROOT / "data/round-669-train-only-decision-dataset-policy-evidence.json")
    parser.add_argument("--policy", type=Path, default=ROOT / "specs/round669_gate3_train_only_decision_dataset_policy.json")
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/round-669-train-only-decision-dataset.npz")
    parser.add_argument("--output", type=Path, default=ROOT / "data/round-669-train-only-decision-dataset.json")
    args = parser.parse_args()
    print(json.dumps(execute(gate2_path=args.gate2, policy_evidence_path=args.policy_evidence, policy_path=args.policy, dataset_path=args.dataset, result_path=args.output), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
