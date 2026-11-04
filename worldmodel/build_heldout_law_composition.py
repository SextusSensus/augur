from __future__ import annotations
import argparse,json
from pathlib import Path
from src.heldout_law_composition import compile_heldout_law_composition
def main():
 p=argparse.ArgumentParser(description="Compile held-out physical laws without changing compiler source")
 for n in ("gate6-evidence","gate1-evidence","base-gate2-evidence","gate3-policy","policy","base-laws","heldout-laws","bindings","dimension-source","interval-source","output"):p.add_argument(f"--{n}",type=Path,required=True)
 a=p.parse_args();r=compile_heldout_law_composition(a.gate6_evidence,a.gate1_evidence,a.base_gate2_evidence,a.gate3_policy,a.policy,a.base_laws,a.heldout_laws,a.bindings,a.dimension_source,a.interval_source);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["heldout_law_composition_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
