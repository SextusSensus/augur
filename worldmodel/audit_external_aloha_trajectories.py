from __future__ import annotations

import argparse
from pathlib import Path

from src.external_aloha_trajectory_audit import audit_external_aloha_trajectories
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit pinned external ALOHA state/action trajectories")
    parser.add_argument("--gate1-evidence", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit_external_aloha_trajectories(args.gate1_evidence, args.policy, args.cache_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["aloha_trajectory_audit_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
