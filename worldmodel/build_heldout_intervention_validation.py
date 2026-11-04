from __future__ import annotations

import argparse
from pathlib import Path

from src.heldout_intervention_validation import validate_heldout_interventions
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Round 658 identified parameter sets on held-out interventions")
    parser.add_argument("--gate6-evidence", type=Path, required=True)
    parser.add_argument("--contact-certificate", type=Path, required=True)
    parser.add_argument("--smooth-certificate", type=Path, required=True)
    parser.add_argument("--residual-certificate", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = validate_heldout_interventions(args.gate6_evidence, args.contact_certificate, args.smooth_certificate, args.residual_certificate, args.policy, args.request)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["heldout_intervention_validation_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
