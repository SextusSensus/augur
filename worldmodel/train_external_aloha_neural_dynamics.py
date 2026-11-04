from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.external_aloha_neural_training import train_external_aloha_neural_dynamics
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Train the frozen Round 659 external ALOHA neural dynamics objective.")
    parser.add_argument("--objective-certificate", type=Path, default=Path("data/round-659-external-aloha-training-objective-certificate.json"))
    parser.add_argument("--objective-evidence", type=Path, default=Path("data/round-659-external-aloha-training-objective-evidence.json"))
    parser.add_argument("--bundle-root", type=Path, default=Path("build/round659-tensors"))
    parser.add_argument("--checkpoint", type=Path, default=Path("build/round659-checkpoints/selected-aloha-residual-mlp.safetensors"))
    parser.add_argument("--output", type=Path, default=Path("data/round-659-external-aloha-neural-training-certificate.json"))
    args = parser.parse_args()
    result = train_external_aloha_neural_dynamics(args.objective_certificate, args.objective_evidence, args.bundle_root, args.checkpoint)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(json.dumps(result, indent=2))
    return 0 if result["calibration_accepted"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
