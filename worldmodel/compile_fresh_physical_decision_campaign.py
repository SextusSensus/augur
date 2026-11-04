#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PYROOT=ROOT if (ROOT/"src").is_dir() else ROOT.parent/"share/worldmodel/python";sys.path.insert(0,str(PYROOT))
from src.fresh_physical_decision_campaign import compile_fresh_physical_decision_campaign
def main():
 p=argparse.ArgumentParser();p.add_argument("--seal",type=Path,default=ROOT/"data/round-666-completion-seal-evidence.json");p.add_argument("--blind",type=Path,default=ROOT/"data/round-666-fresh-panda-blind-evaluation-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round667_gate1_new_campaign_hypothesis_policy.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-667-fresh-physical-decision-campaign.json");a=p.parse_args();r=compile_fresh_physical_decision_campaign(a.seal,a.blind,a.policy);a.output.write_bytes(canonical(r));print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":
 from src.variable_scene_reasoning_contract import canonical
 raise SystemExit(main())
