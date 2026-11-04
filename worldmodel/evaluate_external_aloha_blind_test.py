from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.external_aloha_blind_evaluation import evaluate_external_aloha_blind_test
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Open and evaluate the committed Round 659 blind test exactly once.")
    parser.add_argument("--gate7-evidence", type=Path, default=Path("data/round-659-external-aloha-checkpoint-calibration-evidence.json"))
    parser.add_argument("--calibration-certificate", type=Path, default=Path("data/round-659-external-aloha-checkpoint-calibration-certificate.json"))
    parser.add_argument("--training-certificate", type=Path, default=Path("data/round-659-external-aloha-neural-training-certificate.json"))
    parser.add_argument("--objective-certificate", type=Path, default=Path("data/round-659-external-aloha-training-objective-certificate.json"))
    parser.add_argument("--split-certificate", type=Path, default=Path("data/round-659-external-aloha-episode-split-certificate.json"))
    parser.add_argument("--policy", type=Path, default=Path("specs/round659_gate8_blind_test_policy.json"))
    parser.add_argument("--cache-root", type=Path, default=Path("data/external-cache/lerobot-aloha-transfer-cube-scripted-c5467ba"))
    parser.add_argument("--bundle-root", type=Path, default=Path("build/round659-tensors"))
    parser.add_argument("--conditioned-checkpoint", type=Path, default=Path("build/round659-checkpoints/selected-aloha-residual-mlp.safetensors"))
    parser.add_argument("--ablation-checkpoint", type=Path, default=Path("build/round659-checkpoints/selected-aloha-state-only-ablation.safetensors"))
    parser.add_argument("--output", type=Path, default=Path("data/round-659-external-aloha-blind-evaluation-certificate.json"))
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("blind evaluation output already exists; repeat opening is forbidden")
    result = evaluate_external_aloha_blind_test(args.gate7_evidence, args.calibration_certificate, args.training_certificate, args.objective_certificate, args.split_certificate, args.policy, args.cache_root, args.bundle_root, args.conditioned_checkpoint, args.ablation_checkpoint)
    payload = canonical(result)
    if len(payload) > 200000:
        raise ValueError("blind evaluation output exceeds frozen bound")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(payload)
    print(json.dumps(result, indent=2))
    return 0 if result["blind_test_accepted"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
