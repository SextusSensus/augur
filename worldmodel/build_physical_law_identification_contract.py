from __future__ import annotations

import argparse
from pathlib import Path

from src.physical_law_identification_contract import compile_physical_law_identification_contract
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile the Round 658 physical-law identification contract")
    parser.add_argument("--round657-seal", type=Path, required=True)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compile_physical_law_identification_contract(args.round657_seal, args.contract)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["physical_law_identification_contract_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
