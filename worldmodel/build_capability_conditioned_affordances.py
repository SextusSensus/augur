from __future__ import annotations
import argparse,json
from pathlib import Path
from src.capability_conditioned_affordances import compile_capability_conditioned_affordances
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate3",type=Path,required=True);p.add_argument("--relations",type=Path,required=True);p.add_argument("--scene",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_capability_conditioned_affordances(a.gate3,a.relations,a.scene,a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["capability_conditioned_affordance_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
