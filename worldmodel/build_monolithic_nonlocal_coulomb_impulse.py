#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.monolithic_nonlocal_coulomb_impulse import compile_monolithic_nonlocal_coulomb
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate2",type=Path,required=True);p.add_argument("--gate3",type=Path,required=True);p.add_argument("--gate4",type=Path,required=True);p.add_argument("--mesh",type=Path,required=True);p.add_argument("--sweep",type=Path,required=True);p.add_argument("--jacobian-query",type=Path,required=True);p.add_argument("--solve-query",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();value=compile_monolithic_nonlocal_coulomb(a.gate2,a.gate3,a.gate4,a.mesh,a.sweep,a.jacobian_query,a.solve_query);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(value,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
