from __future__ import annotations
import argparse,json
from pathlib import Path
from src.constraint_jacobian_compiler import compile_constraint_jacobians
def main()->int:
 p=argparse.ArgumentParser(description="Compile equality and inequality residuals, Jacobians, and admissible-set certificates")
 for n in ("gate4-evidence","policy","laws","bindings","request","output"):p.add_argument(f"--{n}",type=Path,required=True)
 a=p.parse_args();r=compile_constraint_jacobians(a.gate4_evidence,a.policy,a.laws,a.bindings,a.request);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["constraint_jacobian_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
