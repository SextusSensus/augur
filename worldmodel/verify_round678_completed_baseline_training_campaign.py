from __future__ import annotations

import json
from pathlib import Path

from src.round678_training_completion import verify_completed_campaign


ROOT = Path(__file__).resolve().parent


def main() -> None:
    completion = verify_completed_campaign(
        ROOT,
        ROOT / "specs/round678_baseline_training_campaign.json",
        ROOT / "specs/round678_executable_training_runner_seal.json",
        ROOT / "build-round678-comparison/baseline-training-runner-preflight.json",
        ROOT / "train_round678_baseline_run.py",
        architecture_root=ROOT,
    )
    output = ROOT / "build-round678-training/completed-campaign-verification.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(completion, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: completion[key] for key in ("run_count", "all_terminal_checkpoints_strictly_loaded", "completion_id")}, indent=2))


if __name__ == "__main__":
    main()
