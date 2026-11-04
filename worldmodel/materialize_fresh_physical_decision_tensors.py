#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.fresh_physical_decision_tensors import materialize_fresh_physical_decision_tensors
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate3",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-collection-evidence.json");p.add_argument("--dataset-manifest",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-dataset-manifest.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round667_gate4_typed_materialization_policy.json");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-trajectories.npz");p.add_argument("--output-dir",type=Path,default=ROOT/"data/round667-typed");p.add_argument("--output",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-typed-manifest.json");a=p.parse_args();r=materialize_fresh_physical_decision_tensors(a.gate3,a.dataset_manifest,a.policy,a.dataset,a.output_dir,a.output);print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
