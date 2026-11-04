from __future__ import annotations

import json
from pathlib import Path

from src.round672_rollout_training_semantics import audit
from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent


def main() -> int:
    result = audit(ROOT, ROOT / "specs/round672_gate6_rollout_training_semantics.json")
    (ROOT / "data/round-672-rollout-training-semantics.json").write_bytes(canonical(result))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
