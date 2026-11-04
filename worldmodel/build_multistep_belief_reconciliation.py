#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

INSTALLED_PYTHON = Path(__file__).resolve().parent.parent / "share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():
    sys.path.insert(0, str(INSTALLED_PYTHON))

from src.multistep_belief_reconciliation import compile_multistep_belief_reconciliation


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seal", type=Path, required=True)
    parser.add_argument("--gate1", type=Path, required=True)
    parser.add_argument("--rollout-contract", type=Path, required=True)
    parser.add_argument("--belief-input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compile_multistep_belief_reconciliation(args.seal, args.gate1, args.rollout_contract, args.belief_input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
