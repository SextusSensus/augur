from __future__ import annotations

import argparse
from pathlib import Path

from src.feasible_parameter_contraction import contract_feasible_parameters
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Contract the Round 658 feasible smooth-parameter outer set")
    parser.add_argument("--gate4-evidence", type=Path, required=True)
    parser.add_argument("--identifiability-certificate", type=Path, required=True)
    parser.add_argument("--residual-certificate", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = contract_feasible_parameters(args.gate4_evidence, args.identifiability_certificate, args.residual_certificate, args.policy, args.request)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["feasible_parameter_contraction_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
