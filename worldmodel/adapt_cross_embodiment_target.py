#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.cross_embodiment_target_adaptation import adapt_cross_embodiment_target
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the one authorized Round 661 DROID target adaptation")
    parser.add_argument("--gate6-certificate", type=Path, default=Path("data/round-661-cross-embodiment-source-training-zero-shot-certificate.json"))
    parser.add_argument("--gate6-evidence", type=Path, default=Path("data/round-661-cross-embodiment-source-training-zero-shot-evidence.json"))
    parser.add_argument("--policy", type=Path, default=Path("specs/round661_gate5_cross_embodiment_evaluation_policy.json"))
    parser.add_argument("--bundle-root", type=Path, default=Path("data/round-661-shared-typed-transition-tensors"))
    parser.add_argument("--source-checkpoint-root", type=Path, default=Path("build/round661-checkpoints"))
    parser.add_argument("--checkpoint-root", type=Path, default=Path("build/round661-checkpoints"))
    parser.add_argument("--output", type=Path, default=Path("data/round-661-cross-embodiment-target-adaptation-certificate.json"))
    args = parser.parse_args()
    result = adapt_cross_embodiment_target(args.gate6_certificate, args.gate6_evidence, args.policy, args.bundle_root, args.source_checkpoint_root, args.checkpoint_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
