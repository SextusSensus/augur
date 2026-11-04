#!/usr/bin/env python3
"""Compile a platform-owned recurrent physical-state architecture package."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.builtin_physical_recurrent_architecture import build_architecture

ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "examples/round640_builtin_architecture/architecture.json")
    parser.add_argument("--round639-seal", type=Path, default=ROOT / "data/round-639-packaging-regression-seal-evidence.json")
    parser.add_argument("--objective", type=Path, default=ROOT / "packages/round-639-failure-directed-revision-objective/revision_objective.json")
    parser.add_argument("--adapter", type=Path, default=ROOT / "packages/round-639-revision-backend-adapter/revision_backend_adapter.json")
    parser.add_argument("--output", type=Path, default=ROOT / "packages/round-640-builtin-physical-recurrent-architecture")
    args = parser.parse_args()
    result = build_architecture(args.source, args.round639_seal, args.objective, args.adapter, args.output)
    print(json.dumps({
        "status": "pass",
        "builtin_architecture_id": result["architecture"]["builtin_architecture_id"],
        "total_trainable_parameters": result["architecture"]["parameter_inventory"]["total_trainable_parameters"],
        "user_callback_count": result["architecture"]["user_callback_count"],
        "actual_training_executed": result["architecture"]["actual_training_executed"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
