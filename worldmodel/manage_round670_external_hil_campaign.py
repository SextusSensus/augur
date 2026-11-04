from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.round670_campaign_operator import inspect


def main() -> int:
    parser = argparse.ArgumentParser(description="Show the first required action in an external Round 670 HIL campaign.")
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = inspect(args.campaign)
    if args.output:
        from src.variable_scene_reasoning_contract import canonical
        args.output.write_bytes(canonical(result))
    print(json.dumps(result, indent=2))
    return 2 if result["status"] == "rejected_preserved" else 0


if __name__ == "__main__":
    raise SystemExit(main())
