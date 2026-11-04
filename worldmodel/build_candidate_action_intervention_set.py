#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
INSTALLED_PYTHON=Path(__file__).resolve().parent.parent/"share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.candidate_action_intervention_set import build_candidate_action_intervention_set
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate1",type=Path,required=True);p.add_argument("--domain-evidence",type=Path,required=True);p.add_argument("--domain-contract",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=build_candidate_action_intervention_set(a.gate1,a.domain_evidence,a.domain_contract,a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
