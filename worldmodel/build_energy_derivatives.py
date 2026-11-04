from __future__ import annotations
import argparse,json
from pathlib import Path
from src.energy_derivative_compiler import compile_energy_derivatives

def main()->int:
 parser=argparse.ArgumentParser(description="Compile potential energy into certified force, Hessian, and tangent expressions")
 for name in ("gate3-evidence","policy","laws","bindings","request","output"):parser.add_argument(f"--{name}",type=Path,required=True)
 a=parser.parse_args();result=compile_energy_derivatives(a.gate3_evidence,a.policy,a.laws,a.bindings,a.request);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(result["energy_derivative_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
