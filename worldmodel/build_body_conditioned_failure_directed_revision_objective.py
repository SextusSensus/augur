#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from src.body_conditioned_failure_directed_revision_objective import build_revision_objective


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("objective", type=Path)
    parser.add_argument("seal", type=Path)
    parser.add_argument("verdict", type=Path)
    parser.add_argument("long_horizon", type=Path)
    parser.add_argument("uncertainty", type=Path)
    parser.add_argument("counterfactual", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    evidence = {name: getattr(args, name) for name in ("seal", "verdict", "long_horizon", "uncertainty", "counterfactual")}
    result = build_revision_objective(args.objective, evidence, args.output)
    print(result["objective"]["revision_objective_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
