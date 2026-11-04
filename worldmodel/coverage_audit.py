"""Run a deterministic repeated-population bootstrap coverage audit."""
import argparse,json,sys
from pathlib import Path
from src.bootstrap_coverage import write_audit
from src.contracts import ContractValidationError
def main():
 p=argparse.ArgumentParser();p.add_argument("--protocol",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
 try:r=write_audit(a.protocol,a.output)
 except(ContractValidationError,OSError,ValueError,KeyError,TypeError,json.JSONDecodeError)as exc:print(json.dumps({"ok":False,"error":str(exc)},sort_keys=True),file=sys.stderr);return 2
 print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
