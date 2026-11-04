#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.fresh_physical_decision_training import train_and_calibrate_fresh_physical_decision
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate7",type=Path,default=ROOT/"data/round-667-training-execution-authorization-evidence.json");p.add_argument("--gate6",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-preregistration-evidence.json");p.add_argument("--prereg",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-preregistration.json");p.add_argument("--typed",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-typed-manifest.json");p.add_argument("--prior",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-analytic-prior.json");p.add_argument("--train",type=Path,default=ROOT/"data/round667-typed/train_transitions.npz");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-trajectories.npz");p.add_argument("--output-dir",type=Path,default=ROOT/"data/round667-models");p.add_argument("--output",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-training-calibration.json");a=p.parse_args();r=train_and_calibrate_fresh_physical_decision(a.gate7,a.gate6,a.prereg,a.typed,a.prior,a.train,a.dataset,a.output_dir,a.output);print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
