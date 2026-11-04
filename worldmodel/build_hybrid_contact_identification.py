from __future__ import annotations

import argparse
from pathlib import Path

from src.hybrid_contact_identification import identify_hybrid_contact_parameters
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Identify Round 658 hybrid contact parameter intervals")
    parser.add_argument("--gate5-evidence", type=Path, required=True)
    parser.add_argument("--smooth-certificate", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = identify_hybrid_contact_parameters(args.gate5_evidence, args.smooth_certificate, args.policy, args.request)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["hybrid_contact_identification_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
