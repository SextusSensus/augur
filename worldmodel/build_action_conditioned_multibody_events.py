#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
INSTALLED_PYTHON=Path(__file__).resolve().parent.parent/"share/worldmodel/python"
if INSTALLED_PYTHON.is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.action_conditioned_multibody_event_timing import compile_action_conditioned_events
def main()->int:
 p=argparse.ArgumentParser();
 for n in ("gate1","predecessor","mesh","scene","action","query","output"):p.add_argument("--"+n,type=Path,required=True)
 a=p.parse_args();v=compile_action_conditioned_events(a.gate1,a.predecessor,a.mesh,a.scene,a.action,a.query);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
