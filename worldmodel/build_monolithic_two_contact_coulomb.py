#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.monolithic_two_contact_coulomb import compile_monolithic_two_contact_coulomb
def main()->int:
 p=argparse.ArgumentParser()
 for name in ("gate1","gate2","gate3","gate4","predecessor","mesh","scenario","event-query","jacobian-query","delassus-query","solve-query"):p.add_argument("--"+name,type=Path,required=True)
 p.add_argument("--output",type=Path,required=True);a=p.parse_args();v=compile_monolithic_two_contact_coulomb(a.gate1,a.gate2,a.gate3,a.gate4,a.predecessor,a.mesh,a.scenario,a.event_query,a.jacobian_query,a.delassus_query,a.solve_query);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
