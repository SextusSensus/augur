"""Resolve and validate a recursive training project without training."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.recursive_training_recipe import resolve_training_plan


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(resolve_training_plan(args.project), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
