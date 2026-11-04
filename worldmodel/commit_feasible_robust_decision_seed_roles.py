#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from src.feasible_robust_decision_seed_roles import commit
from src.variable_scene_reasoning_contract import canonical
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate2",type=Path,default=ROOT/"data/round-668-train-only-decision-feasibility-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round668_gate3_seed_role_commitment.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-668-seed-role-commitment.json");a=p.parse_args();r=commit(a.gate2,a.policy);a.output.write_bytes(canonical(r));print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
