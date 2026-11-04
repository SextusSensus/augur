from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.variable_scene_reachable_constraints import compile_variable_scene_reachable_constraints
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile Round 656 variable-scene reachable consequences and universal constraints")
    parser.add_argument("--gate6-evidence", type=Path, required=True)
    parser.add_argument("--gate6-result", type=Path, required=True)
    parser.add_argument("--heldout-scenes", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compile_variable_scene_reachable_constraints(args.gate6_evidence, args.gate6_result, args.heldout_scenes, args.policy)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["variable_scene_reachable_constraint_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
