#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multibody_contact_lifecycle_audit import compile_multibody_contact_lifecycle
def main()->int:
 p=argparse.ArgumentParser();names=("gate7","gate6","gate5","gate4","gate3","gate2","gate1","predecessor","mesh","scene","candidate_query","event_query","jacobian_query","delassus_query","response_query","transition_query","lifecycle_query","output")
 for n in names:p.add_argument("--"+n.replace("_","-"),dest=n,type=Path,required=True)
 a=p.parse_args();v=compile_multibody_contact_lifecycle(*[getattr(a,n) for n in names[:-1]]);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
