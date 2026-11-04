#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.external_droid_task_role_commitment import commit_external_droid_task_roles
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Commit task-grouped DROID data roles without materializing targets")
    parser.add_argument("--gate2-evidence", type=Path, default=Path("data/round-661-droid-semantic-trajectory-audit-evidence.json"))
    parser.add_argument("--gate1-evidence", type=Path, default=Path("data/round-661-external-droid-source-evidence.json"))
    parser.add_argument("--gate2-policy", type=Path, default=Path("specs/round661_gate2_droid_semantic_trajectory_audit_policy.json"))
    parser.add_argument("--policy", type=Path, default=Path("specs/round661_gate3_droid_task_role_commitment_policy.json"))
    parser.add_argument("--cache-root", type=Path, default=Path("data/external-cache/lerobot-droid-100-87301a2"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = commit_external_droid_task_roles(args.gate2_evidence, args.gate1_evidence, args.gate2_policy, args.policy, args.cache_root)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(canonical(result))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
