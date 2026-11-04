#!/usr/bin/env python3
from pathlib import Path
from src.body_conditioned_evaluation_lifecycle import build_lifecycle_package
if __name__ == "__main__":
    root=Path(__file__).resolve().parent
    result=build_lifecycle_package(root/"packages/round-633-body-conditioned-validation-selection",root/"packages/round-633-body-conditioned-initial-checkpoint",root/"packages/round-633-body-conditioned-evaluation-lifecycle")
    print(result["finalized"]["state_id"])
