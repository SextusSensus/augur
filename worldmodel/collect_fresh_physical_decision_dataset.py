#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.fresh_physical_decision_collection import collect_fresh_physical_decision_dataset
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate2",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-seed-role-evidence.json");p.add_argument("--roles",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-seed-role-commitment.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round667_gate3_structured_collection_policy.json");p.add_argument("--dataset",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-trajectories.npz");p.add_argument("--manifest",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-dataset-manifest.json");a=p.parse_args();r=collect_fresh_physical_decision_dataset(a.gate2,a.roles,a.policy,a.dataset,a.manifest);print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
