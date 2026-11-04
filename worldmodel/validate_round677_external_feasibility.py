from __future__ import annotations

import argparse
import json

from src.round677_external_feasibility_response import Round677FeasibilityResponseError, load_and_validate


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a structured Round 677 laboratory feasibility response.")
    parser.add_argument("response")
    args = parser.parse_args()
    try:
        value = load_and_validate(args.response)
    except Round677FeasibilityResponseError as exc:
        print(json.dumps({"accepted": False, "reason": str(exc), "external_evidence_accepted": False, "dispatch_authorized": False}, indent=2))
        return 2
    print(json.dumps({
        "accepted": True,
        "status": "structurally_feasible_pending_reply_authenticity_and_target_declaration",
        "feasibility_response_id": value["feasibility_response_id"],
        "organization": value["responder"]["organization"],
        "robot": value["robot"]["stable_identity"],
        "external_evidence_accepted": False,
        "dispatch_authorized": False,
        "next_gate": "independently verify the source reply, then complete the Round 677 target declaration",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
