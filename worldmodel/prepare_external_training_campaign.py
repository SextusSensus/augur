from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
INSTALLED_PYTHON = SCRIPT_DIR.parent / "share" / "worldmodel" / "python"
if (INSTALLED_PYTHON / "src").is_dir():
    sys.path.insert(0, str(INSTALLED_PYTHON))

from src.external_training_campaign_readiness import CampaignError, write_receipt


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile a non-executing external training campaign readiness receipt.")
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = write_receipt(args.campaign, args.output)
    except (CampaignError, OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(receipt, sort_keys=True))
    return 0 if receipt["handoff_ready"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
