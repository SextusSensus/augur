#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
INSTALLED_PYTHON=Path(__file__).resolve().parent.parent/"share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.per_action_continuous_reachable_sets import compile_per_action_continuous_reachable_sets
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate2",type=Path,required=True);p.add_argument("--interventions",type=Path,required=True);p.add_argument("--gate8",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_per_action_continuous_reachable_sets(a.gate2,a.interventions,a.gate8,a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
