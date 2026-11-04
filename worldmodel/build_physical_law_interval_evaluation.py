from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.physical_law_interval_evaluator import compile_interval_evaluation


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate a dimension-certified physical-law DAG over closed intervals")
    parser.add_argument("--gate2-evidence", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--laws", type=Path, required=True)
    parser.add_argument("--bindings", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    result = compile_interval_evaluation(arguments.gate2_evidence, arguments.policy, arguments.laws, arguments.bindings)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(result["interval_evaluation_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
