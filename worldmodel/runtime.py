"""Prepare model-neutral requests, validate responses, and emit action proposals."""
import argparse,json,sys
from pathlib import Path
from src.contracts import ContractValidationError
from src.runtime_abi import decide,inspect,prepare
def main():
 p=argparse.ArgumentParser();c=p.add_subparsers(dest="command",required=True);r=c.add_parser("prepare");r.add_argument("--observation",required=True,type=Path);r.add_argument("--goal",required=True,type=Path);r.add_argument("--embodiment",required=True,type=Path);r.add_argument("--actions",required=True,type=Path);r.add_argument("--output",required=True,type=Path);d=c.add_parser("decide");d.add_argument("--request",required=True,type=Path);d.add_argument("--response",required=True,type=Path);d.add_argument("--output",required=True,type=Path);i=c.add_parser("inspect");i.add_argument("--package",required=True,type=Path);a=p.parse_args()
 try:r=prepare(a.observation,a.goal,a.embodiment,a.actions,a.output)if a.command=="prepare"else decide(a.request,a.response,a.output)if a.command=="decide"else inspect(a.package)
 except(ContractValidationError,OSError,ValueError,KeyError,TypeError,json.JSONDecodeError)as exc:print(json.dumps({"ok":False,"command":a.command,"error":str(exc)},sort_keys=True),file=sys.stderr);return 2
 print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
