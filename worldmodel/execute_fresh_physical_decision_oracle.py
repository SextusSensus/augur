#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.fresh_physical_decision_oracle import execute_fresh_physical_decision_oracle
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate13",type=Path,default=ROOT/"data/round-667-decision-oracle-authorization-evidence.json");p.add_argument("--gate12",type=Path,default=ROOT/"data/round-667-prediction-blind-evaluation-evidence.json");p.add_argument("--selections",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-selections.json");p.add_argument("--inputs",type=Path,default=ROOT/"data/round667-typed/decision_inputs.npz");p.add_argument("--prereg",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-preregistration.json");p.add_argument("--outcomes",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-outcomes.npz");p.add_argument("--output",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-oracle.json");a=p.parse_args();r=execute_fresh_physical_decision_oracle(a.gate13,a.gate12,a.selections,a.inputs,a.prereg,a.outcomes,a.output);print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
