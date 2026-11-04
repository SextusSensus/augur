#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.fresh_physical_decision_seed_roles import commit_fresh_physical_decision_seed_roles
from src.variable_scene_reasoning_contract import canonical
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate1",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-campaign-evidence.json");p.add_argument("--campaign",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-campaign.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round667_gate2_seed_role_commitment_policy.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-seed-role-commitment.json");a=p.parse_args();r=commit_fresh_physical_decision_seed_roles(a.gate1,a.campaign,a.policy);a.output.write_bytes(canonical(r));print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
