from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.variable_scene_ingestion import ingest_variable_scenes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate1", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    result = ingest_variable_scenes(arguments.gate1, arguments.policy, arguments.benchmark)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["variable_scene_ingestion_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
