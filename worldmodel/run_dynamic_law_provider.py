from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.dynamic_law_provider import run_dynamic_law_provider


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a fresh zero-code physical-law lifecycle")
    for name in (
        "gate8-evidence", "gate7-evidence", "gate1-evidence", "base-gate2-evidence",
        "gate3-policy", "gate8-policy", "policy", "sequence", "output",
    ):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    result = run_dynamic_law_provider(
        args.gate8_evidence, args.gate7_evidence, args.gate1_evidence,
        args.base_gate2_evidence, args.gate3_policy, args.gate8_policy,
        args.policy, args.sequence,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(result["dynamic_law_provider_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
