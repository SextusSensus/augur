#!/usr/bin/env python3
from pathlib import Path
from src.body_conditioned_validation_selection import build_validation_selection_package

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    result = build_validation_selection_package(root / "packages/round-633-body-conditioned-initial-checkpoint", root / "packages/round-633-body-conditioned-validation-selection")
    print(result["selection_id"])
