#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from src.feasible_robust_decision_collection import collect
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate3",type=Path,default=ROOT/"data/round-668-seed-role-commitment-evidence.json");p.add_argument("--roles",type=Path,default=ROOT/"data/round-668-seed-role-commitment.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round668_gate4_structured_collection_policy.json");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-668-feasible-robust-decision-trajectories.npz");p.add_argument("--manifest",type=Path,default=ROOT/"data/round-668-feasible-robust-decision-dataset-manifest.json");a=p.parse_args();r=collect(a.gate3,a.roles,a.policy,a.dataset,a.manifest);print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
