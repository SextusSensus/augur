from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.external_droid_source import verify_external_droid_source
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify the pinned Round 661 DROID structured source without visual data."
    )
    parser.add_argument(
        "--predecessor",
        type=Path,
        default=Path("data/round-660-packaging-regression-seal-evidence.json"),
    )
    parser.add_argument(
        "--contract",
        type=Path,
        default=Path("specs/round661_gate1_external_droid_source_contract.json"),
    )
    parser.add_argument(
        "--cache-root",
        type=Path,
        default=Path("data/external-cache/lerobot-droid-100-87301a2"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/round-661-external-droid-source-certificate.json"),
    )
    arguments = parser.parse_args()
    result = verify_external_droid_source(
        arguments.predecessor, arguments.contract, arguments.cache_root
    )
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_bytes(canonical(result))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
