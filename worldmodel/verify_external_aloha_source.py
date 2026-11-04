from __future__ import annotations

import argparse
from pathlib import Path

from src.external_aloha_source import verify_external_aloha_source
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify the pinned nonvisual Round 659 ALOHA source")
    parser.add_argument("--predecessor", type=Path, required=True)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = verify_external_aloha_source(args.predecessor, args.contract, args.cache_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["external_aloha_source_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
