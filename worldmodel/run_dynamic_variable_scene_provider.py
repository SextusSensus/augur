from __future__ import annotations

import argparse
from pathlib import Path

from src.dynamic_variable_scene_provider import compile_dynamic_variable_scene_provider
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Round 656 zero-code dynamic variable-scene provider")
    parser.add_argument("--gate8-evidence", type=Path, required=True)
    parser.add_argument("--gate8-selection", type=Path, required=True)
    parser.add_argument("--base-scenes", type=Path, required=True)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compile_dynamic_variable_scene_provider(args.gate8_evidence, args.gate8_selection, args.base_scenes, args.benchmark, args.policy, args.request)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["dynamic_variable_scene_provider_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
