from __future__ import annotations

import argparse
from pathlib import Path

from src.dynamic_calibrated_law_lifecycle import run_dynamic_calibrated_law_lifecycle
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Round 658 zero-code calibrated-law lifecycle")
    names = (
        "gate8-evidence", "gate7-evidence", "heldout-certificate", "smooth-certificate",
        "contact-certificate", "gate8-policy", "policy", "sequence",
        "round657-gate1-evidence", "round657-gate2-evidence", "round657-gate2-policy",
        "round657-gate3-policy", "law-set", "base-bindings", "output",
    )
    for name in names:
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    result = run_dynamic_calibrated_law_lifecycle(
        args.gate8_evidence, args.gate7_evidence, args.heldout_certificate,
        args.smooth_certificate, args.contact_certificate, args.gate8_policy,
        args.policy, args.sequence, args.round657_gate1_evidence,
        args.round657_gate2_evidence, args.round657_gate2_policy,
        args.round657_gate3_policy, args.law_set, args.base_bindings,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["dynamic_calibrated_law_lifecycle_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
