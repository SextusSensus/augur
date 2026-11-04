#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
INSTALLED_PYTHON=Path(__file__).resolve().parent.parent/"share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.terminal_reachable_cell_constraint_verdicts import compile_terminal_reachable_cell_constraint_verdicts
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate4",type=Path,required=True);p.add_argument("--causal",type=Path,required=True);p.add_argument("--gate3",type=Path,required=True);p.add_argument("--reachable-sets",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_terminal_reachable_cell_constraint_verdicts(a.gate4,a.causal,a.gate3,a.reachable_sets,a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
