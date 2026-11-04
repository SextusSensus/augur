#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
INSTALLED_PYTHON=Path(__file__).resolve().parent.parent/"share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.multidepth_continuous_reachable_set import compile_multidepth_continuous_reachable_set
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate7",type=Path,required=True);p.add_argument("--partition",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_multidepth_continuous_reachable_set(a.gate7,a.partition,a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n");return 0
if __name__=="__main__":raise SystemExit(main())
