#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multicontact_lifecycle_no_zeno_audit import compile_multicontact_lifecycle_no_zeno_audit
def main()->int:
 p=argparse.ArgumentParser()
 for n in ("gate1","gate2","gate3","gate4","gate5","gate6","predecessor","mesh","scenario","event-query","jacobian-query","delassus-query","solve-query","transition-query","lifecycle-query"):p.add_argument("--"+n,type=Path,required=True)
 p.add_argument("--output",type=Path,required=True);a=p.parse_args();v=compile_multicontact_lifecycle_no_zeno_audit(a.gate1,a.gate2,a.gate3,a.gate4,a.gate5,a.gate6,a.predecessor,a.mesh,a.scenario,a.event_query,a.jacobian_query,a.delassus_query,a.solve_query,a.transition_query,a.lifecycle_query);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
