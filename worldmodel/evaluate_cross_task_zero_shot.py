from __future__ import annotations

import argparse
from pathlib import Path

from src.cross_task_zero_shot_evaluation import evaluate_cross_task_zero_shot
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Open and evaluate the committed ALOHA insertion zero-shot role once.")
    parser.add_argument("--gate6-evidence", type=Path, required=True)
    parser.add_argument("--calibration-certificate", type=Path, required=True)
    parser.add_argument("--preregistration-certificate", type=Path, required=True)
    parser.add_argument("--tensorization-certificate", type=Path, required=True)
    parser.add_argument("--role-certificate", type=Path, required=True)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--state-only-checkpoint", type=Path, required=True)
    parser.add_argument("--round659-objective", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--bundle-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate_cross_task_zero_shot(args.gate6_evidence, args.calibration_certificate, args.preregistration_certificate, args.tensorization_certificate, args.role_certificate, args.package_root, args.state_only_checkpoint, args.round659_objective, args.cache_root, args.bundle_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
