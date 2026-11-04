from __future__ import annotations

import json
from pathlib import Path

from experiments.round672_rollout_training_semantics_harness import verify
from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent


def main() -> int:
    result = verify(ROOT)
    (ROOT / "data/round-672-rollout-training-semantics-evidence.json").write_bytes(canonical(result))
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
