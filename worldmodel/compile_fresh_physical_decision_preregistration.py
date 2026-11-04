#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.fresh_physical_decision_preregistration import compile_fresh_physical_decision_preregistration
from src.variable_scene_reasoning_contract import canonical
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate5",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-analytic-prior-evidence.json");p.add_argument("--typed",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-typed-manifest.json");p.add_argument("--prior",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-analytic-prior.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round667_gate6_gated_hybrid_decision_experiment_policy.json");p.add_argument("--train",type=Path,default=ROOT/"data/round667-typed/train_transitions.npz");p.add_argument("--output",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-preregistration.json");a=p.parse_args();r=compile_fresh_physical_decision_preregistration(a.gate5,a.typed,a.prior,a.policy,a.train);a.output.write_bytes(canonical(r));print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
