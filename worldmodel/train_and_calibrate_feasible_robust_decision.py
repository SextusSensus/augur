#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from src.feasible_robust_decision_training import train_and_calibrate
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate8",type=Path,default=ROOT/"data/round-668-training-execution-authorization-evidence.json");p.add_argument("--gate7",type=Path,default=ROOT/"data/round-668-vector-gated-ensemble-preregistration-evidence.json");p.add_argument("--prereg",type=Path,default=ROOT/"data/round-668-vector-gated-ensemble-preregistration.json");p.add_argument("--typed",type=Path,default=ROOT/"data/round-668-typed-materialization-manifest.json");p.add_argument("--prior",type=Path,default=ROOT/"data/round-668-train-only-analytic-prior.json");p.add_argument("--train",type=Path,default=ROOT/"data/round668-typed/train_transitions.npz");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-668-feasible-robust-decision-trajectories.npz");p.add_argument("--output-dir",type=Path,default=ROOT/"data/round668-checkpoints");p.add_argument("--output",type=Path,default=ROOT/"data/round-668-vector-gated-ensemble-training-calibration.json");a=p.parse_args();r=train_and_calibrate(a.gate8,a.gate7,a.prereg,a.typed,a.prior,a.train,a.dataset,a.output_dir,a.output);print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
