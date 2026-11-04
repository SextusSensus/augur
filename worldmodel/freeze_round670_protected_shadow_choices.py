from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.protected_shadow_choice_freezer import freeze
from src.variable_scene_reasoning_contract import canonical

ROOT=Path(__file__).resolve().parent


def main() -> int:
    parser=argparse.ArgumentParser(description="Freeze all 256 protected shadow choices before HIL outcome release.")
    parser.add_argument("input_batches",type=Path)
    parser.add_argument("--roles",type=Path,required=True)
    parser.add_argument("--generated-at-utc",required=True)
    parser.add_argument("--telemetry-policy",type=Path,default=ROOT/"specs/round670_gate2_hardware_telemetry_contract.json")
    parser.add_argument("--gate2",type=Path,default=ROOT/"data/round-670-hardware-telemetry-contract-evidence.json")
    parser.add_argument("--proposal-policy",type=Path,default=ROOT/"specs/round670_gate3_nondispatching_shadow_proposal_policy.json")
    parser.add_argument("--calibration",type=Path,default=ROOT/"data/round-669-calibrated-planning-gate.json")
    parser.add_argument("--preregistration",type=Path,default=ROOT/"specs/round669_gate6_final_ensemble_calibration_and_protected_evaluation_preregistration.json")
    parser.add_argument("--constraints",type=Path,default=ROOT/"specs/round669_gate3_train_only_decision_dataset_policy.json")
    parser.add_argument("--checkpoints",type=Path,default=ROOT/"data/round669-final-checkpoints")
    parser.add_argument("--gate3",type=Path,default=ROOT/"data/round-670-nondispatching-shadow-proposal-evidence.json")
    parser.add_argument("--supervisor-policy",type=Path,default=ROOT/"specs/round670_gate4_independent_shadow_supervisor_policy.json")
    parser.add_argument("--choices",type=Path,required=True)
    parser.add_argument("--manifest",type=Path,required=True)
    args=parser.parse_args()
    manifest,_=freeze(json.loads(args.roles.read_text()),args.input_batches,json.loads(args.telemetry_policy.read_text()),args.gate2,args.proposal_policy,args.calibration,args.preregistration,args.constraints,args.checkpoints,json.loads(args.gate3.read_text()),json.loads(args.supervisor_policy.read_text()),args.choices,generated_at_utc=args.generated_at_utc)
    args.manifest.parent.mkdir(parents=True,exist_ok=True);args.manifest.write_bytes(canonical(manifest));print(json.dumps(manifest,indent=2));return 0


if __name__=="__main__":raise SystemExit(main())
