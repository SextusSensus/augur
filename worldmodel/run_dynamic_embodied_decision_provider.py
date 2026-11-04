from __future__ import annotations
import argparse,json
from pathlib import Path
from src.dynamic_embodied_decision_provider import compile_dynamic_embodied_decision
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate8",type=Path,required=True);p.add_argument("--request",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_dynamic_embodied_decision(a.gate8,a.request);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["dynamic_embodied_decision_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
