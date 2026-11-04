from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.physical_relation_operator_registry import evaluate_physical_relation_operators


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate2", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    result = evaluate_physical_relation_operators(arguments.gate2, arguments.policy, arguments.benchmark)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["physical_relation_operator_registry_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
