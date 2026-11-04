from __future__ import annotations

import argparse
import json

from src.round677_external_target_declaration import Round677TargetDeclarationError, load_and_validate


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate one no-code Round 677 external target declaration.")
    parser.add_argument("declaration")
    args = parser.parse_args()
    try:
        normalized = load_and_validate(args.declaration)
    except Round677TargetDeclarationError as exc:
        print(json.dumps({"accepted": False, "reason": str(exc), "external_evidence_accepted": False, "dispatch_authorized": False}, indent=2))
        return 2
    print(json.dumps({
        "accepted": True,
        "declaration_id": normalized["declaration_id"],
        "source_mode": normalized["source_mode"],
        "robot": normalized["robot"]["stable_identity"],
        "task": normalized["benchmark"]["task"],
        "external_evidence_accepted": False,
        "dispatch_authorized": False,
        "next_gate": "submit signed input-only telemetry and unopened outcome commitment through the Round 670 intake",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
