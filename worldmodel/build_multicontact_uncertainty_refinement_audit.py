#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multicontact_uncertainty_refinement_audit import compile_multicontact_uncertainty_refinement_audit
def main()->int:
 p=argparse.ArgumentParser();gate_names=("gate1","gate2","gate3","gate4","gate5","gate6","gate7");input_names=("predecessor","mesh","scenario","event-query","jacobian-query","delassus-query","solve-query","transition-query","lifecycle-query")
 for n in gate_names+input_names:p.add_argument("--"+n,type=Path,required=True)
 p.add_argument("--query",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();g={n:getattr(a,n) for n in gate_names};i={n.replace("-","_"):getattr(a,n.replace("-","_")) for n in input_names};v=compile_multicontact_uncertainty_refinement_audit(g,i,a.query);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
