from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.external_aloha_checkpoint_calibration import calibrate_external_aloha_checkpoint
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Freeze and empirically calibrate the selected Round 659 checkpoint.")
    parser.add_argument("--gate6-evidence", type=Path, default=Path("data/round-659-external-aloha-neural-training-evidence.json"))
    parser.add_argument("--training-certificate", type=Path, default=Path("data/round-659-external-aloha-neural-training-certificate.json"))
    parser.add_argument("--objective-certificate", type=Path, default=Path("data/round-659-external-aloha-training-objective-certificate.json"))
    parser.add_argument("--policy", type=Path, default=Path("specs/round659_gate7_checkpoint_calibration_policy.json"))
    parser.add_argument("--bundle-root", type=Path, default=Path("build/round659-tensors"))
    parser.add_argument("--checkpoint", type=Path, default=Path("build/round659-checkpoints/selected-aloha-residual-mlp.safetensors"))
    parser.add_argument("--output", type=Path, default=Path("data/round-659-external-aloha-checkpoint-calibration-certificate.json"))
    args = parser.parse_args()
    result = calibrate_external_aloha_checkpoint(args.gate6_evidence, args.training_certificate, args.objective_certificate, args.policy, args.bundle_root, args.checkpoint)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = canonical(result)
    if len(payload) > 100000:
        raise ValueError("calibration output exceeds frozen bound")
    args.output.write_bytes(payload)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
