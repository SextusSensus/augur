#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.shared_typed_transition_tensorization import tensorize_shared_typed_transitions
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Tensorize ALOHA and DROID transitions under one typed nonvisual layout")
    parser.add_argument("--gate3-evidence", type=Path, default=Path("data/round-661-droid-task-role-commitment-evidence.json"))
    parser.add_argument("--gate3-certificate", type=Path, default=Path("data/round-661-droid-task-role-commitment.json"))
    parser.add_argument("--gate1-evidence", type=Path, default=Path("data/round-661-external-droid-source-evidence.json"))
    parser.add_argument("--gate2-policy", type=Path, default=Path("specs/round661_gate2_droid_semantic_trajectory_audit_policy.json"))
    parser.add_argument("--gate3-policy", type=Path, default=Path("specs/round661_gate3_droid_task_role_commitment_policy.json"))
    parser.add_argument("--round659-seal", type=Path, default=Path("data/round-659-packaging-regression-seal-evidence.json"))
    parser.add_argument("--round659-tensor-evidence", type=Path, default=Path("data/round-659-external-aloha-tensorization-evidence.json"))
    parser.add_argument("--round659-split", type=Path, default=Path("data/round-659-external-aloha-episode-split-certificate.json"))
    parser.add_argument("--policy", type=Path, default=Path("specs/round661_gate4_shared_typed_transition_tensorization_policy.json"))
    parser.add_argument("--aloha-cache-root", type=Path, default=Path("data/external-cache/lerobot-aloha-transfer-cube-scripted-c5467ba"))
    parser.add_argument("--droid-cache-root", type=Path, default=Path("data/external-cache/lerobot-droid-100-87301a2"))
    parser.add_argument("--bundle-root", type=Path, default=Path("data/round-661-shared-typed-transition-tensors"))
    parser.add_argument("--output", type=Path, default=Path("data/round-661-shared-typed-transition-tensorization-certificate.json"))
    args = parser.parse_args()
    result = tensorize_shared_typed_transitions(args.gate3_evidence, args.gate3_certificate, args.gate1_evidence, args.gate2_policy, args.gate3_policy, args.round659_seal, args.round659_tensor_evidence, args.round659_split, args.policy, args.aloha_cache_root, args.droid_cache_root, args.bundle_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
