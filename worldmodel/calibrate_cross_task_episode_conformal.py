from __future__ import annotations

import argparse
from pathlib import Path

from src.cross_task_episode_conformal_calibration import calibrate_cross_task_episode_conformal
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Calibrate frozen cross-task predictions using whole-episode conformal scores.")
    parser.add_argument("--gate5-evidence", type=Path, required=True)
    parser.add_argument("--preregistration-certificate", type=Path, required=True)
    parser.add_argument("--tensorization-certificate", type=Path, required=True)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--bundle-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = calibrate_cross_task_episode_conformal(args.gate5_evidence, args.preregistration_certificate, args.tensorization_certificate, args.package_root, args.bundle_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
