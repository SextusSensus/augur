"""Validate and analyze dimensioned multi-horizon future branches."""
import argparse,json,sys
from pathlib import Path
from src.contracts import ContractValidationError
from src.multi_horizon_causal_abstraction import run
def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    try:r=run(a.input,a.output)
    except (OSError,json.JSONDecodeError,ValueError,TypeError,KeyError,ContractValidationError) as exc:print(json.dumps({"ok":False,"error":str(exc)},sort_keys=True),file=sys.stderr);return 2
    print(json.dumps({"ok":True,"report_id":r["report_id"],"equivalence_classes":len(r["abstraction"]["equivalence_classes"]),"authority":r["authority"]},indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
