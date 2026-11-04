"""Scaffold, audit, and inspect physical authority onboarding submissions."""
import argparse,json,sys
from pathlib import Path
from src.contracts import ContractValidationError
from src.physical_onboarding import audit,inspect,scaffold
def main():
 p=argparse.ArgumentParser();c=p.add_subparsers(dest="command",required=True);s=c.add_parser("scaffold");s.add_argument("--authority",required=True,type=Path);s.add_argument("--output",required=True,type=Path);a=c.add_parser("audit");a.add_argument("--authority",required=True,type=Path);a.add_argument("--submission",required=True,type=Path);a.add_argument("--output",required=True,type=Path);i=c.add_parser("inspect");i.add_argument("--package",required=True,type=Path);x=p.parse_args()
 try:r=scaffold(x.authority,x.output)if x.command=="scaffold"else audit(x.authority,x.submission,x.output)if x.command=="audit"else inspect(x.package)
 except(ContractValidationError,OSError,ValueError,KeyError,TypeError,json.JSONDecodeError)as exc:print(json.dumps({"ok":False,"command":x.command,"error":str(exc)},sort_keys=True),file=sys.stderr);return 2
 print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
