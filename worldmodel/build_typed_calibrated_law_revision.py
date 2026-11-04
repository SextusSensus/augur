from __future__ import annotations

import argparse
from pathlib import Path

from src.typed_calibrated_law_revision import emit_typed_calibrated_law_revision
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Emit a Round 658 validated typed Round 657 parameter revision")
    for name in ("gate7-evidence", "heldout-certificate", "smooth-certificate", "contact-certificate", "policy", "request", "round657-gate1-evidence", "round657-gate2-evidence", "round657-gate2-policy", "round657-gate3-policy", "law-set", "base-bindings", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    result = emit_typed_calibrated_law_revision(args.gate7_evidence, args.heldout_certificate, args.smooth_certificate, args.contact_certificate, args.policy, args.request, args.round657_gate1_evidence, args.round657_gate2_evidence, args.round657_gate2_policy, args.round657_gate3_policy, args.law_set, args.base_bindings)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["typed_calibrated_law_revision_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
