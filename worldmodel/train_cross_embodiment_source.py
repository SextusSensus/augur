#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.cross_embodiment_source_training import train_source_and_calibrate_cross_embodiment
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Train frozen ALOHA source models and open Round 661 DROID calibration once")
    parser.add_argument("--preregistration", type=Path, default=Path("data/round-661-cross-embodiment-evaluation-preregistration-certificate.json"))
    parser.add_argument("--preregistration-evidence", type=Path, default=Path("data/round-661-cross-embodiment-evaluation-preregistration-evidence.json"))
    parser.add_argument("--policy", type=Path, default=Path("specs/round661_gate5_cross_embodiment_evaluation_policy.json"))
    parser.add_argument("--bundle-root", type=Path, default=Path("data/round-661-shared-typed-transition-tensors"))
    parser.add_argument("--role-certificate", type=Path, default=Path("data/round-661-droid-task-role-commitment.json"))
    parser.add_argument("--droid-cache-root", type=Path, default=Path("data/external-cache/lerobot-droid-100-87301a2"))
    parser.add_argument("--checkpoint-root", type=Path, default=Path("build/round661-checkpoints"))
    parser.add_argument("--output", type=Path, default=Path("data/round-661-cross-embodiment-source-training-zero-shot-certificate.json"))
    args = parser.parse_args()
    result = train_source_and_calibrate_cross_embodiment(args.preregistration, args.preregistration_evidence, args.policy, args.bundle_root, args.role_certificate, args.droid_cache_root, args.checkpoint_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
