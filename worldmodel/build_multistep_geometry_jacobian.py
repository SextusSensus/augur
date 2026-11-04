#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

INSTALLED_PYTHON = Path(__file__).resolve().parent.parent / "share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():
    sys.path.insert(0, str(INSTALLED_PYTHON))

from src.multistep_geometry_jacobian_relinearization import compile_multistep_geometry_jacobian


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("seal", "gate1", "gate2", "rollout-contract", "belief-input", "policy", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    result = compile_multistep_geometry_jacobian(args.seal, args.gate1, args.gate2, args.rollout_contract, args.belief_input, args.policy)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
