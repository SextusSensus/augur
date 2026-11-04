from __future__ import annotations
import argparse,json
from pathlib import Path
from src.calibrated_planning_gate import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--authorization",type=Path,default=ROOT/"data/round-669-planning-calibration-authorization-evidence.json");p.add_argument("--calibration-evidence",type=Path,default=ROOT/"data/round-669-protected-calibration-oracle-evidence.json");p.add_argument("--inputs",type=Path,default=ROOT/"data/round-669-protected-decision-inputs.npz");p.add_argument("--outcomes",type=Path,default=ROOT/"data/round-669-calibration-outcomes.npz");p.add_argument("--train-dataset",type=Path,default=ROOT/"data/round-669-train-only-decision-dataset.npz");p.add_argument("--checkpoint-dir",type=Path,default=ROOT/"data/round669-final-checkpoints");p.add_argument("--prereg",type=Path,default=ROOT/"specs/round669_gate6_final_ensemble_calibration_and_protected_evaluation_preregistration.json");p.add_argument("--constraints",type=Path,default=ROOT/"specs/round669_gate3_train_only_decision_dataset_policy.json");p.add_argument("--predictions",type=Path,default=ROOT/"data/round-669-protected-preoutcome-predictions-and-choices.npz");p.add_argument("--output",type=Path,default=ROOT/"data/round-669-calibrated-planning-gate.json");a=p.parse_args();print(json.dumps(execute(a.authorization,a.calibration_evidence,a.inputs,a.outcomes,a.train_dataset,a.checkpoint_dir,a.prereg,a.constraints,a.predictions,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
