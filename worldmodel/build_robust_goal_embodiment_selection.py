from __future__ import annotations

import argparse
from pathlib import Path

from src.robust_goal_embodiment_selection import compile_robust_goal_embodiment_selection
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile Round 656 robust goal-conditioned cross-embodiment action selection")
    parser.add_argument("--gate7-evidence", type=Path, required=True)
    parser.add_argument("--reachable-constraints", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compile_robust_goal_embodiment_selection(args.gate7_evidence, args.reachable_constraints, args.policy)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["robust_goal_embodiment_selection_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
