#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
INSTALLED_PYTHON=Path(__file__).resolve().parent.parent/"share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.multibody_actuator_action_injection import compile_multibody_actuator_action
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--predecessor",type=Path,required=True);p.add_argument("--scene",type=Path,required=True);p.add_argument("--action",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();v=compile_multibody_actuator_action(a.predecessor,a.scene,a.action);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
