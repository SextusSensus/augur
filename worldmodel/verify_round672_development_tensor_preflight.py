from __future__ import annotations

import json
from pathlib import Path

from experiments.round672_development_tensor_preflight_harness import verify
from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent


def main() -> int:
    evidence = verify(ROOT)
    path = ROOT / "data/round-672-development-tensor-preflight-evidence.json"
    path.write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
