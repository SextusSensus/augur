#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from src.feasible_robust_prediction_blind_evaluation import evaluate
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate12",type=Path,default=ROOT/"data/round-668-prediction-blind-authorization-evidence.json");p.add_argument("--gate11",type=Path,default=ROOT/"data/round-668-preoutcome-selection-evidence.json");p.add_argument("--training",type=Path,default=ROOT/"data/round-668-vector-gated-ensemble-training-calibration.json");p.add_argument("--prereg",type=Path,default=ROOT/"data/round-668-vector-gated-ensemble-preregistration.json");p.add_argument("--prior",type=Path,default=ROOT/"data/round-668-train-only-analytic-prior.json");p.add_argument("--typed",type=Path,default=ROOT/"data/round-668-typed-materialization-manifest.json");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-668-feasible-robust-decision-trajectories.npz");p.add_argument("--models-dir",type=Path,default=ROOT/"data/round668-checkpoints");p.add_argument("--output",type=Path,default=ROOT/"data/round-668-robust-prediction-blind-evaluation.json");a=p.parse_args();r=evaluate(a.gate12,a.gate11,a.training,a.prereg,a.prior,a.typed,a.dataset,a.models_dir,a.output);print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
