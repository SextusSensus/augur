from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.multitask_whole_task_evaluation import execute


ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--predecessor", type=Path, default=ROOT / "data/round-671-within-domain-protected-evaluation-evidence.json")
    parser.add_argument("--policy", type=Path, default=ROOT / "specs/round671_gate8_whole_task_protected_evaluation_policy.json")
    parser.add_argument("--representation", type=Path, default=ROOT / "specs/round671_gate3_native_shared_representation.json")
    parser.add_argument("--bundle", type=Path, default=ROOT / "data/round671-development-tensors")
    parser.add_argument("--models", type=Path, default=ROOT / "data/round671-multitask-models")
    parser.add_argument("--output", type=Path, default=ROOT / "data/round-671-whole-task-protected-evaluation.json")
    args = parser.parse_args()
    print(json.dumps(execute(ROOT, args.predecessor, args.policy, args.representation, args.bundle, args.models, args.output), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
