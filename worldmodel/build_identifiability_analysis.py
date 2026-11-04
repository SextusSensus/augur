from __future__ import annotations

import argparse
from pathlib import Path

from src.identifiability_analysis import analyze_identifiability
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze Round 658 interval-regressor identifiability")
    parser.add_argument("--gate3-evidence", type=Path, required=True)
    parser.add_argument("--residual-certificate", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = analyze_identifiability(args.gate3_evidence, args.residual_certificate, args.policy)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["identifiability_analysis_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
