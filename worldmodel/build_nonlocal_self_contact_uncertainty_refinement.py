#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.nonlocal_self_contact_uncertainty_refinement import compile_nonlocal_uncertainty_refinement


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("gate2", "gate3", "gate4", "gate5", "gate7", "mesh", "sweep", "jacobian-query", "coulomb-query", "transition-query", "uncertainty-query"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    value = compile_nonlocal_uncertainty_refinement(
        args.gate2, args.gate3, args.gate4, args.gate5, args.gate7,
        args.mesh, args.sweep, args.jacobian_query, args.coulomb_query,
        args.transition_query, args.uncertainty_query,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
