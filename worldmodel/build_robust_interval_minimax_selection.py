from __future__ import annotations
import argparse,json
from pathlib import Path
from src.robust_interval_minimax_selection import compile_robust_interval_minimax_selection
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate6",type=Path,required=True);p.add_argument("--objectives",type=Path,required=True);p.add_argument("--constraints",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_robust_interval_minimax_selection(a.gate6,a.objectives,a.constraints,a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["robust_interval_minimax_selection_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
