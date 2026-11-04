"""Worldmodel local configuration-driven training CLI."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from worldmodel.src.platform import run_training_project


def main() -> int:
    parser = argparse.ArgumentParser(description="Train and package a supported structured worldmodel recipe")
    parser.add_argument("--config", required=True, type=Path, help="JSON training project configuration")
    args = parser.parse_args()
    result = run_training_project(args.config)
    print(json.dumps({"run_id": result.run_id, "package_directory": str(result.package_directory), "training_completed": result.training_completed, "evaluation_completed": result.evaluation_completed, "acceptance_passed": result.acceptance_passed, "simulation_eligible": result.simulation_eligible, "restricted_hardware_eligible": result.restricted_hardware_eligible}, indent=2))
    return 0 if result.acceptance_passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
