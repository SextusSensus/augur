#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

INSTALLED_PYTHON = Path(__file__).resolve().parent.parent / "share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():
    sys.path.insert(0, str(INSTALLED_PYTHON))

from src.environment_contact_guard_reset import compile_environment_contact_guard_reset


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate3", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compile_environment_contact_guard_reset(args.gate3, args.policy)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
