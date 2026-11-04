#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from src.feasible_robust_decision_preregistration import compile_preregistration
from src.variable_scene_reasoning_contract import canonical
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate6",type=Path,default=ROOT/"data/round-668-train-only-analytic-prior-evidence.json");p.add_argument("--typed",type=Path,default=ROOT/"data/round-668-typed-materialization-manifest.json");p.add_argument("--prior",type=Path,default=ROOT/"data/round-668-train-only-analytic-prior.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round668_gate7_vector_gated_ensemble_experiment_policy.json");p.add_argument("--train",type=Path,default=ROOT/"data/round668-typed/train_transitions.npz");p.add_argument("--output",type=Path,default=ROOT/"data/round-668-vector-gated-ensemble-preregistration.json");a=p.parse_args();r=compile_preregistration(a.gate6,a.typed,a.prior,a.policy,a.train);a.output.write_bytes(canonical(r));print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
