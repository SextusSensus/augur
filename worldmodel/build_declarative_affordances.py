from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.declarative_affordance_compiler import compile_declarative_affordances


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate3", type=Path, required=True)
    parser.add_argument("--relations", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    result = compile_declarative_affordances(arguments.gate3, arguments.relations, arguments.policy, arguments.benchmark)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["declarative_affordance_compilation_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
