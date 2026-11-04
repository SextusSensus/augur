#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYROOT = ROOT if (ROOT / "src").is_dir() else ROOT.parent / "share/worldmodel/python"
sys.path.insert(0, str(PYROOT))

from src.fresh_panda_training_calibration import train_and_calibrate_fresh_panda


def main() -> int:
    parser = argparse.ArgumentParser(description="Train and calibrate the fresh Round 666 Panda campaign")
    parser.add_argument("--gate4", type=Path, default=ROOT / "data/round-666-training-calibration-execution-preregistration-evidence.json")
    parser.add_argument("--gate3", type=Path, default=ROOT / "data/round-666-fresh-panda-campaign-role-assembly-evidence.json")
    parser.add_argument("--campaign-roles", type=Path, default=ROOT / "data/round-666-fresh-panda-campaign-role-manifest.json")
    parser.add_argument("--prereg", type=Path, default=ROOT / "data/round-665-panda-push-hybrid-preregistration.json")
    parser.add_argument("--prior", type=Path, default=ROOT / "data/round-665-panda-push-analytic-prior.json")
    parser.add_argument("--train", type=Path, default=ROOT / "data/round665-panda-push-typed/train_transitions.npz")
    parser.add_argument("--retained-dataset", type=Path, default=ROOT / "data/round-665-panda-push-trajectories.npz")
    parser.add_argument("--old-roles", type=Path, default=ROOT / "data/round-665-panda-push-episode-role-commitment.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/round666-panda-push-models")
    parser.add_argument("--output", type=Path, default=ROOT / "data/round-666-fresh-panda-training-calibration.json")
    args = parser.parse_args()
    result = train_and_calibrate_fresh_panda(
        args.gate4,
        args.gate3,
        args.campaign_roles,
        args.prereg,
        args.prior,
        args.train,
        args.retained_dataset,
        args.old_roles,
        args.output_dir,
        args.output,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
