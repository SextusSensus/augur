#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multibody_contact_frame_jacobian import compile_multibody_contact_jacobian
def main()->int:
 p=argparse.ArgumentParser();names=("gate3","gate2","gate1","predecessor","mesh","scene","candidate_query","event_query","jacobian_query","output")
 for n in names:p.add_argument("--"+n.replace("_","-"),dest=n,type=Path,required=True)
 a=p.parse_args();v=compile_multibody_contact_jacobian(a.gate3,a.gate2,a.gate1,a.predecessor,a.mesh,a.scene,a.candidate_query,a.event_query,a.jacobian_query);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
