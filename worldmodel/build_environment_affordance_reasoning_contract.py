from __future__ import annotations
import argparse,json
from pathlib import Path
from src.environment_affordance_reasoning_contract import compile_environment_affordance_reasoning_contract
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--round654-seal",type=Path,required=True);p.add_argument("--round634-seal",type=Path,required=True);p.add_argument("--contract",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_environment_affordance_reasoning_contract(a.round654_seal,a.round634_seal,a.contract);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["environment_affordance_reasoning_contract_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
