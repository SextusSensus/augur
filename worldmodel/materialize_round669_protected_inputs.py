from __future__ import annotations
import argparse,json
from pathlib import Path
from src.protected_decision_inputs import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--training-evidence",type=Path,default=ROOT/"data/round-669-final-history-value-ensemble-training-evidence.json");p.add_argument("--commitment",type=Path,default=ROOT/"data/round-669-protected-role-commitment.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round669_gate6_final_ensemble_calibration_and_protected_evaluation_preregistration.json");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-669-protected-decision-inputs.npz");p.add_argument("--output",type=Path,default=ROOT/"data/round-669-protected-decision-inputs.json");a=p.parse_args();print(json.dumps(execute(a.training_evidence,a.commitment,a.policy,a.dataset,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
