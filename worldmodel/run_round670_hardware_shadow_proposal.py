from __future__ import annotations
import argparse,json
from pathlib import Path
from src.hardware_shadow_proposal import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("input",type=Path,nargs="?",default=ROOT/"data/round-670-canonical-hardware-shadow-input.json");p.add_argument("--gate2",type=Path,default=ROOT/"data/round-670-hardware-telemetry-contract-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round670_gate3_nondispatching_shadow_proposal_policy.json");p.add_argument("--calibration",type=Path,default=ROOT/"data/round-669-calibrated-planning-gate.json");p.add_argument("--preregistration",type=Path,default=ROOT/"specs/round669_gate6_final_ensemble_calibration_and_protected_evaluation_preregistration.json");p.add_argument("--constraints",type=Path,default=ROOT/"specs/round669_gate3_train_only_decision_dataset_policy.json");p.add_argument("--checkpoints",type=Path,default=ROOT/"data/round669-final-checkpoints");p.add_argument("--output",type=Path,default=ROOT/"data/round-670-hardware-shadow-proposal.json");a=p.parse_args();print(json.dumps(execute(a.gate2,a.policy,a.input,a.calibration,a.preregistration,a.constraints,a.checkpoints,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
