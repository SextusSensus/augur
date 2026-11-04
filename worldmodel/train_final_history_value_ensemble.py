from __future__ import annotations
import argparse,json
from pathlib import Path
from src.final_history_value_ensemble import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--authorization",type=Path,default=ROOT/"data/round-669-final-training-authorization-evidence.json");p.add_argument("--gate3",type=Path,default=ROOT/"data/round-669-train-only-decision-dataset-evidence.json");p.add_argument("--prereg",type=Path,default=ROOT/"specs/round669_gate6_final_ensemble_calibration_and_protected_evaluation_preregistration.json");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-669-train-only-decision-dataset.npz");p.add_argument("--checkpoint-dir",type=Path,default=ROOT/"data/round669-final-checkpoints");p.add_argument("--output",type=Path,default=ROOT/"data/round-669-final-history-value-ensemble-training.json");a=p.parse_args();print(json.dumps(execute(a.authorization,a.gate3,a.prereg,a.dataset,a.checkpoint_dir,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
