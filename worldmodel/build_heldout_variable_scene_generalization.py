from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.heldout_variable_scene_generalization import evaluate_heldout_scene_generalization


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate4", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--base-benchmark", type=Path, required=True)
    parser.add_argument("--heldout-scenes", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    result = evaluate_heldout_scene_generalization(arguments.gate4, arguments.policy, arguments.base_benchmark, arguments.heldout_scenes)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["heldout_variable_scene_generalization_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
