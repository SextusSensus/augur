from __future__ import annotations

import argparse
from pathlib import Path

from src.interval_residual_construction import construct_interval_residuals
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Construct Round 658 interval physical-law residual constraints")
    parser.add_argument("--gate1-evidence", type=Path, required=True)
    parser.add_argument("--gate2-policy", type=Path, required=True)
    parser.add_argument("--gate2-evidence", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = construct_interval_residuals(args.gate1_evidence, args.gate2_policy, args.gate2_evidence, args.policy, args.request)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["interval_residual_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
