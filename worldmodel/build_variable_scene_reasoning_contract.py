from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.variable_scene_reasoning_contract import compile_variable_scene_reasoning_contract


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--round655-seal", type=Path, required=True)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    result = compile_variable_scene_reasoning_contract(arguments.round655_seal, arguments.contract)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["variable_scene_reasoning_contract_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
