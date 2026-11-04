#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent; PYTHON_ROOT = ROOT if (ROOT / "src").is_dir() else ROOT.parent / "share/worldmodel/python"; sys.path.insert(0, str(PYTHON_ROOT))
from src.external_xarm_typed_transition_tensorization import tensorize_external_xarm_typed_transitions
def main() -> int:
    p = argparse.ArgumentParser(); p.add_argument("--gate3-evidence", type=Path, default=ROOT/"data/round-663-xarm-episode-role-commitment-evidence.json"); p.add_argument("--gate3-certificate", type=Path, default=ROOT/"data/round-663-xarm-episode-role-commitment.json"); p.add_argument("--gate2-evidence", type=Path, default=ROOT/"data/round-663-xarm-semantic-trajectory-audit-evidence.json"); p.add_argument("--gate1-evidence", type=Path, default=ROOT/"data/round-663-external-xarm-source-evidence.json"); p.add_argument("--gate2-policy", type=Path, default=ROOT/"specs/round663_gate2_xarm_semantic_trajectory_audit_policy.json"); p.add_argument("--gate3-policy", type=Path, default=ROOT/"specs/round663_gate3_xarm_episode_role_commitment_policy.json"); p.add_argument("--round661-seal", type=Path, default=ROOT/"data/round-661-packaging-regression-seal-evidence.json"); p.add_argument("--policy", type=Path, default=ROOT/"specs/round663_gate4_xarm_typed_transition_tensorization_policy.json"); p.add_argument("--cache-root", type=Path, default=ROOT/"data/external-cache/lerobot-utokyo-xarm-pick-and-place-da56c23"); p.add_argument("--bundle-root", type=Path, default=ROOT/"build/round663-tensors"); p.add_argument("--output", type=Path); a = p.parse_args()
    result = tensorize_external_xarm_typed_transitions(a.gate3_evidence,a.gate3_certificate,a.gate2_evidence,a.gate1_evidence,a.gate2_policy,a.gate3_policy,a.round661_seal,a.policy,a.cache_root,a.bundle_root); payload=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.write_text(payload,encoding="utf-8")
    else:print(payload,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
