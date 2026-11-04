#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.external_droid_semantic_trajectory_audit import audit_external_droid_semantic_trajectories
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit pinned DROID semantics and structured trajectories")
    parser.add_argument("--gate1-evidence", type=Path, default=Path("data/round-661-external-droid-source-evidence.json"))
    parser.add_argument("--policy", type=Path, default=Path("specs/round661_gate2_droid_semantic_trajectory_audit_policy.json"))
    parser.add_argument("--cache-root", type=Path, default=Path("data/external-cache/lerobot-droid-100-87301a2"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit_external_droid_semantic_trajectories(args.gate1_evidence, args.policy, args.cache_root)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(canonical(result))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
