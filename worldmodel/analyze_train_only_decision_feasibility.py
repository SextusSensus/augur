#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from src.train_only_decision_feasibility import execute_train_only_feasibility
def main():
 p=argparse.ArgumentParser();p.add_argument("--scenes",type=int,default=64);p.add_argument("--seed-start",type=int,default=668000);p.add_argument("--artifact",type=Path,default=ROOT/"data/round-668-train-only-decision-feasibility.npz");p.add_argument("--output",type=Path,default=ROOT/"data/round-668-train-only-decision-feasibility.json");a=p.parse_args();r=execute_train_only_feasibility(scene_count=a.scenes,seed_start=a.seed_start,output_npz=a.artifact,output_json=a.output);print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
