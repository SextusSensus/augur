from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.round678_protected_open_authorization import build_outcome_custody


def main() -> None:
    parser = argparse.ArgumentParser(description="Custodian-only commitment of still-hidden Round 678 outcomes.")
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--input-manifest", type=Path, required=True)
    parser.add_argument("--choice-freeze", type=Path, required=True)
    parser.add_argument("--protected-outcome-path", required=True, help="Path relative to package root.")
    parser.add_argument("--custodian-identity", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    record = build_outcome_custody(args.package_root, args.input_manifest, args.choice_freeze, protected_outcome_path=args.protected_outcome_path, custodian_identity=args.custodian_identity)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2); stream.write("\n")
    print(json.dumps({"outcome_custody_id": record["outcome_custody_id"], "open_count": 0, "output": str(args.output)}, indent=2))


if __name__ == "__main__": main()
