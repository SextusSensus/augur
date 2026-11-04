#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from src.feasible_robust_decision_oracle import execute
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate14",type=Path,default=ROOT/"data/round-668-decision-oracle-authorization-evidence.json");p.add_argument("--gate13",type=Path,default=ROOT/"data/round-668-prediction-blind-evaluation-evidence.json");p.add_argument("--selections",type=Path,default=ROOT/"data/round-668-outcome-blind-decision-selections.json");p.add_argument("--inputs",type=Path,default=ROOT/"data/round668-typed/decision_inputs.npz");p.add_argument("--prereg",type=Path,default=ROOT/"data/round-668-vector-gated-ensemble-preregistration.json");p.add_argument("--outcomes",type=Path,default=ROOT/"data/round-668-feasible-robust-decision-outcomes.npz");p.add_argument("--output",type=Path,default=ROOT/"data/round-668-feasible-robust-decision-oracle.json");a=p.parse_args();r=execute(a.gate14,a.gate13,a.selections,a.inputs,a.prereg,a.outcomes,a.output);print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
