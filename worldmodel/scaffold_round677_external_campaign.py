from __future__ import annotations

import argparse
import json

from src.round677_external_campaign_scaffold import Round677CampaignScaffoldError, scaffold
from src.round677_external_target_declaration import Round677TargetDeclarationError


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a no-code, nondispatching Round 677 external campaign workspace.")
    parser.add_argument("declaration")
    parser.add_argument("output_directory")
    args = parser.parse_args()
    try:
        receipt = scaffold(args.declaration, args.output_directory)
    except (Round677CampaignScaffoldError, Round677TargetDeclarationError, OSError) as exc:
        print(json.dumps({"created": False, "reason": str(exc), "external_evidence_accepted": False, "dispatch_authorized": False}, indent=2))
        return 2
    print(json.dumps({"created": True, **receipt}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
