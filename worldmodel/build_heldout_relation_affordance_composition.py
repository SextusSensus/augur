from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.heldout_relation_affordance_composition import compose_heldout_relations_and_affordances


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate5", type=Path, required=True)
    parser.add_argument("--heldout-scenes", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--base-benchmark", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    result = compose_heldout_relations_and_affordances(arguments.gate5, arguments.heldout_scenes, arguments.policy, arguments.base_benchmark)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["heldout_relation_affordance_composition_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
