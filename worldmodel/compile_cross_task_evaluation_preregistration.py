from __future__ import annotations

import argparse
from pathlib import Path

from src.cross_task_evaluation_preregistration import compile_cross_task_evaluation_preregistration
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Freeze cross-task metrics, calibration, baselines, and adaptation before inference.")
    parser.add_argument("--gate4-evidence", type=Path, required=True)
    parser.add_argument("--tensorization-certificate", type=Path, required=True)
    parser.add_argument("--role-certificate", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--state-only-checkpoint", type=Path, required=True)
    parser.add_argument("--round659-objective", type=Path, required=True)
    parser.add_argument("--bundle-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compile_cross_task_evaluation_preregistration(args.gate4_evidence, args.tensorization_certificate, args.role_certificate, args.policy, args.package_root, args.state_only_checkpoint, args.round659_objective, args.bundle_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
