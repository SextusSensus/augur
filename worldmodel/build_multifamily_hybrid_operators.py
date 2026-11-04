from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multifamily_hybrid_compiler import compile_multifamily_hybrid
def main():
 p=argparse.ArgumentParser(description="Compile constitutive, contact, actuation, and hybrid guard/reset operators")
 for n in ("gate5-evidence","interval-result","policy","laws","bindings","request","output"):p.add_argument(f"--{n}",type=Path,required=True)
 a=p.parse_args();r=compile_multifamily_hybrid(a.gate5_evidence,a.interval_result,a.policy,a.laws,a.bindings,a.request);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["multifamily_hybrid_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
