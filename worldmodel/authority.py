"""Compose and inspect fail-closed physical evaluation authority certificates."""
import argparse,json,sys
from pathlib import Path
from src.authority_certificate import compose,inspect
from src.contracts import ContractValidationError
def main():
 p=argparse.ArgumentParser();c=p.add_subparsers(dest="command",required=True);x=c.add_parser("compose");x.add_argument("--reservation",required=True,type=Path);x.add_argument("--opening",required=True,type=Path);x.add_argument("--bounded-evaluation",required=True,type=Path);x.add_argument("--attestation",required=True,type=Path);x.add_argument("--output",required=True,type=Path);i=c.add_parser("inspect");i.add_argument("--package",required=True,type=Path);a=p.parse_args()
 try:r=compose(a.reservation,a.opening,a.bounded_evaluation,a.attestation,a.output)if a.command=="compose"else inspect(a.package)
 except(ContractValidationError,OSError,ValueError,KeyError,TypeError,json.JSONDecodeError)as exc:print(json.dumps({"ok":False,"command":a.command,"error":str(exc)},sort_keys=True),file=sys.stderr);return 2
 print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
