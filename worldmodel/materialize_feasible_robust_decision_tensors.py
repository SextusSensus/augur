#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from src.feasible_robust_decision_tensors import materialize
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate4",type=Path,default=ROOT/"data/round-668-structured-collection-evidence.json");p.add_argument("--dataset-manifest",type=Path,default=ROOT/"data/round-668-feasible-robust-decision-dataset-manifest.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round668_gate5_typed_materialization_policy.json");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-668-feasible-robust-decision-trajectories.npz");p.add_argument("--output-dir",type=Path,default=ROOT/"data/round668-typed");p.add_argument("--output",type=Path,default=ROOT/"data/round-668-typed-materialization-manifest.json");a=p.parse_args();r=materialize(a.gate4,a.dataset_manifest,a.policy,a.dataset,a.output_dir,a.output);print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
