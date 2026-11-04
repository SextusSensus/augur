from __future__ import annotations

import json
from pathlib import Path

from experiments.round672_training_runner_zero_step_harness import audit
from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent


def main() -> int:
    result = audit(ROOT, ROOT / "specs/round672_gate6_training_runner_zero_step_preflight.json")
    (ROOT / "data/round-672-training-runner-zero-step-preflight.json").write_bytes(canonical(result))
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
