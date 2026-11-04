#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.fresh_physical_prediction_blind_evaluation import evaluate_fresh_physical_prediction_blind
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate11",type=Path,default=ROOT/"data/round-667-prediction-blind-authorization-evidence.json");p.add_argument("--gate10",type=Path,default=ROOT/"data/round-667-preoutcome-selection-evidence.json");p.add_argument("--training",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-training-calibration.json");p.add_argument("--prereg",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-preregistration.json");p.add_argument("--prior",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-analytic-prior.json");p.add_argument("--typed",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-typed-manifest.json");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-trajectories.npz");p.add_argument("--models-dir",type=Path,default=ROOT/"data/round667-models");p.add_argument("--output",type=Path,default=ROOT/"data/round-667-fresh-physical-prediction-blind-evaluation.json");a=p.parse_args();r=evaluate_fresh_physical_prediction_blind(a.gate11,a.gate10,a.training,a.prereg,a.prior,a.typed,a.dataset,a.models_dir,a.output);print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
