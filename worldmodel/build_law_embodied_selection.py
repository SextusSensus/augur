from __future__ import annotations
import argparse,json
from pathlib import Path
from src.law_compiled_embodied_selection import compile_law_embodied_selection
def main():
 p=argparse.ArgumentParser(description="Compile action-conditioned physical-law rollouts and robust embodied selection")
 for n in ("gate7-evidence","gate1-evidence","base-gate2-evidence","gate3-policy","policy","law","request","output"):p.add_argument(f"--{n}",type=Path,required=True)
 a=p.parse_args();r=compile_law_embodied_selection(a.gate7_evidence,a.gate1_evidence,a.base_gate2_evidence,a.gate3_policy,a.policy,a.law,a.request);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["law_compiled_selection_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
