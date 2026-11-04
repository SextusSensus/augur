from __future__ import annotations
import argparse,json
from pathlib import Path
from src.history_conditioned_value_cross_validation import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--authorization",type=Path,default=ROOT/"data/round-669-value-cross-validation-authorization-evidence.json");p.add_argument("--gate3",type=Path,default=ROOT/"data/round-669-train-only-decision-dataset-evidence.json");p.add_argument("--prereg",type=Path,default=ROOT/"specs/round669_gate4_train_only_value_cross_validation_preregistration.json");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-669-train-only-decision-dataset.npz");p.add_argument("--checkpoint-dir",type=Path,default=ROOT/"data/round669-value-checkpoints");p.add_argument("--predictions",type=Path,default=ROOT/"data/round-669-train-only-value-oof-predictions.npz");p.add_argument("--output",type=Path,default=ROOT/"data/round-669-train-only-value-cross-validation.json");a=p.parse_args();print(json.dumps(execute(authorization_path=a.authorization,gate3_path=a.gate3,prereg_path=a.prereg,dataset_path=a.dataset,checkpoint_dir=a.checkpoint_dir,predictions_path=a.predictions,output_path=a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
