#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.nonlocal_contact_solver_convergence_audit import compile_solver_convergence_audit
def main()->int:
 p=argparse.ArgumentParser()
 for name in ["gate2","gate3","gate4","gate5","gate6","mesh","sweep","jacobian-query","coulomb-query","transition-query","audit-query"]:p.add_argument("--"+name,type=Path,required=True)
 p.add_argument("--output",type=Path,required=True);a=p.parse_args();value=compile_solver_convergence_audit(a.gate2,a.gate3,a.gate4,a.gate5,a.gate6,a.mesh,a.sweep,a.jacobian_query,a.coulomb_query,a.transition_query,a.audit_query);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(value,indent=2,sort_keys=True)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
